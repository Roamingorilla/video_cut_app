from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, UploadFile, File, Form
from fastapi.responses import JSONResponse
from typing import Optional
from auth_middleware import get_current_user
from models import ProcessRequest, ProcessResponse, JobStatus
from services.rendering_service import RenderingService
from services.token_service import TokenService
from services.upload_handler import UploadHandler
from firebase_config import get_firestore_client
import uuid
from datetime import datetime
import asyncio

router = APIRouter()

# In-memory job storage (in production, use Redis or database)
jobs = {}

# Services
rendering_service = RenderingService()
token_service = TokenService()
upload_handler = UploadHandler()
db = get_firestore_client()


@router.post("/process", response_model=ProcessResponse)
async def process_video(
    request: ProcessRequest,
    background_tasks: BackgroundTasks,
    user: dict = Depends(get_current_user)
):
    """
    Process a YouTube video and generate shorts
    
    Requires authentication. Deducts tokens from user's balance.
    """
    user_id = user['uid']
    
    try:
        # Get video info to estimate cost
        video_info = rendering_service.downloader.get_video_info(request.url)
        video_duration = video_info['duration']
        
        # Calculate token cost
        token_cost = token_service.calculate_token_cost(video_duration)
        
        # Check if user has enough tokens
        balance = token_service.get_user_balance(user_id)
        if balance['balance'] < token_cost:
            raise HTTPException(
                status_code=402,
                detail={
                    "error": "Insufficient tokens",
                    "required": token_cost,
                    "available": balance['balance'],
                    "message": f"You need {token_cost} tokens but only have {balance['balance']}. Please upgrade your plan."
                }
            )
        
        # Create job
        job_id = str(uuid.uuid4())
        
        jobs[job_id] = {
            'job_id': job_id,
            'user_id': user_id,
            'status': 'pending',
            'progress': 0,
            'current_stage': 'queued',
            'message': 'Job queued for processing',
            'clips': [],
            'error': None,
            'created_at': datetime.utcnow(),
            'updated_at': datetime.utcnow(),
            'url': request.url,
            'token_cost': token_cost
        }
        
        # Deduct tokens
        if not token_service.deduct_tokens(user_id, token_cost, job_id, f"Process video: {request.url}"):
            raise HTTPException(
                status_code=402,
                detail="Failed to deduct tokens"
            )
        
        # Start processing in background
        # Convert subtitle_config to dict for serialization
        subtitle_config_dict = request.subtitle_config.model_dump() if request.subtitle_config else None
        
        background_tasks.add_task(
            process_video_task,
            job_id,
            request.url,
            request.num_clips,
            request.clip_duration,
            subtitle_config_dict
        )
        
        return ProcessResponse(
            job_id=job_id,
            status='processing',
            message='Video processing started',
            estimated_tokens=token_cost
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to start processing: {str(e)}"
        )


@router.post("/upload", response_model=ProcessResponse)
async def process_uploaded_video(
    file: UploadFile = File(...),
    num_clips: int = Form(5),
    clip_duration_min: int = Form(20),
    clip_duration_max: int = Form(60),
    subtitle_config: Optional[str] = Form(None),
    background_tasks: BackgroundTasks = None,
    user: dict = Depends(get_current_user)
):
    """
    Process an uploaded video file and generate shorts
    
    Requires authentication. Deducts tokens from user's balance.
    """
    user_id = user['uid']
    
    try:
        # Parse subtitle config if provided
        import json
        from models import SubtitleConfig
        
        parsed_subtitle_config = None
        if subtitle_config:
            try:
                parsed_subtitle_config = SubtitleConfig(**json.loads(subtitle_config))
            except Exception as e:
                print(f"⚠️ Failed to parse subtitle config: {e}")
        
        # Save and validate uploaded file
        upload_result = await upload_handler.save_uploaded_file(file, user_id)
        
        if not upload_result['success']:
            raise HTTPException(
                status_code=400,
                detail="Failed to upload file"
            )
        
        file_path = upload_result['file_path']
        video_duration = upload_result['duration']
        
        # Calculate token cost
        token_cost = token_service.calculate_token_cost(video_duration)
        
        # Check if user has enough tokens
        balance = token_service.get_user_balance(user_id)
        if balance['balance'] < token_cost:
            # Clean up uploaded file
            upload_handler.cleanup_file(file_path)
            
            raise HTTPException(
                status_code=402,
                detail={
                    "error": "Insufficient tokens",
                    "required": token_cost,
                    "available": balance['balance'],
                    "message": f"You need {token_cost} tokens but only have {balance['balance']}. Please upgrade your plan."
                }
            )
        
        # Create job
        job_id = str(uuid.uuid4())
        
        jobs[job_id] = {
            'job_id': job_id,
            'user_id': user_id,
            'status': 'pending',
            'progress': 0,
            'current_stage': 'queued',
            'message': 'Job queued for processing',
            'clips': [],
            'error': None,
            'created_at': datetime.utcnow(),
            'updated_at': datetime.utcnow(),
            'file_path': file_path,
            'original_filename': upload_result['original_filename'],
            'is_upload': True,
            'token_cost': token_cost
        }
        
        # Deduct tokens
        if not token_service.deduct_tokens(user_id, token_cost, job_id, f"Process uploaded video: {upload_result['original_filename']}"):
            # Clean up uploaded file
            upload_handler.cleanup_file(file_path)
            
            raise HTTPException(
                status_code=402,
                detail="Failed to deduct tokens"
            )
        
        # Start processing in background
        # Convert subtitle_config to dict for serialization
        subtitle_config_dict = parsed_subtitle_config.model_dump() if parsed_subtitle_config else None
        
        background_tasks.add_task(
            process_uploaded_video_task,
            job_id,
            file_path,
            num_clips,
            (clip_duration_min, clip_duration_max),
            subtitle_config_dict
        )
        
        return ProcessResponse(
            job_id=job_id,
            status='processing',
            message='Video processing started',
            estimated_tokens=token_cost
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to start processing: {str(e)}"
        )


async def process_uploaded_video_task(
    job_id: str,
    file_path: str,
    num_clips: int,
    clip_duration: tuple,
    subtitle_config_dict = None
):
    """Background task for uploaded video processing"""
    
    async def progress_callback(data: dict):
        """Update job progress"""
        if job_id in jobs:
            jobs[job_id].update({
                'status': 'processing',
                'progress': data.get('percent', 0),
                'current_stage': data.get('stage', ''),
                'message': data.get('message', ''),
                'updated_at': datetime.utcnow()
            })
    
    try:
        # Recreate SubtitleConfig from dict if provided
        from models import SubtitleConfig
        subtitle_config = SubtitleConfig(**subtitle_config_dict) if subtitle_config_dict else None
        
        print(f"🎬 Starting uploaded video processing for job {job_id}")
        print(f"   Subtitle config: {subtitle_config.model_dump() if subtitle_config else 'None'}")
        
        # Process video from file path
        result = await rendering_service.process_video_from_file(
            file_path,
            num_clips,
            clip_duration,
            progress_callback,
            subtitle_config
        )
        
        # Check for failure in result
        if result.get('status') == 'failed':
            raise Exception(result.get('error', 'Unknown error during processing'))
        
        print(f"✅ Processing complete for job {job_id}")
        print(f"   Generated {len(result.get('clips', []))} clips")
        
        # Update job with results
        if job_id in jobs:
            jobs[job_id].update({
                'status': 'completed',
                'progress': 100,
                'current_stage': 'completed',
                'message': 'Processing complete',
                'clips': result.get('clips', []),
                'video_title': result.get('video_title', 'Uploaded Video'),
                'ai_analysis': result.get('ai_analysis', {}),
                'updated_at': datetime.utcnow()
            })
        
        # Save to Firestore
        db.collection('jobs').document(job_id).set({
            **jobs[job_id],
            'created_at': jobs[job_id]['created_at'],
            'updated_at': datetime.utcnow()
        })
        
        # Clean up uploaded file
        upload_handler.cleanup_file(file_path)
        
    except Exception as e:
        print(f"❌ ERROR in process_uploaded_video_task for job {job_id}:")
        print(f"   Error type: {type(e).__name__}")
        print(f"   Error message: {str(e)}")
        import traceback
        traceback.print_exc()
        
        # Update job with error
        if job_id in jobs:
            jobs[job_id].update({
                'status': 'failed',
                'progress': 0,
                'current_stage': 'failed',
                'message': str(e),
                'error': str(e),
                'updated_at': datetime.utcnow()
            })
        
        # Clean up uploaded file
        if 'file_path' in jobs.get(job_id, {}):
            upload_handler.cleanup_file(jobs[job_id]['file_path'])


async def process_video_task(
    job_id: str,
    url: str,
    num_clips: int,
    clip_duration: tuple,
    subtitle_config_dict = None
):
    """Background task for video processing"""
    
    async def progress_callback(data: dict):
        """Update job progress"""
        if job_id in jobs:
            jobs[job_id].update({
                'status': 'processing',
                'progress': data.get('percent', 0),
                'current_stage': data.get('stage', ''),
                'message': data.get('message', ''),
                'updated_at': datetime.utcnow()
            })
    
    try:
        # Recreate SubtitleConfig from dict if provided
        from models import SubtitleConfig
        subtitle_config = SubtitleConfig(**subtitle_config_dict) if subtitle_config_dict else None
        
        print(f"🎬 Starting video processing for job {job_id}")
        print(f"   URL: {url}")
        print(f"   Subtitle config: {subtitle_config.model_dump() if subtitle_config else 'None'}")
        
        # Process video
        result = await rendering_service.process_video(
            url,
            num_clips,
            clip_duration,
            progress_callback,
            subtitle_config
        )
        
        # Check for failure in result
        if result.get('status') == 'failed':
            raise Exception(result.get('error', 'Unknown error during processing'))
        
        print(f"✅ Processing complete for job {job_id}")
        print(f"   Generated {len(result.get('clips', []))} clips")
        
        # Update job with results
        if job_id in jobs:
            jobs[job_id].update({
                'status': 'completed',
                'progress': 100,
                'current_stage': 'completed',
                'message': 'Processing complete',
                'clips': result.get('clips', []),
                'video_title': result.get('video_title', 'Video'),
                'ai_analysis': result.get('ai_analysis', {}),
                'updated_at': datetime.utcnow()
            })
        
        # Save to Firestore
        db.collection('jobs').document(job_id).set({
            **jobs[job_id],
            'created_at': jobs[job_id]['created_at'],
            'updated_at': datetime.utcnow()
        })
        
    except Exception as e:
        print(f"❌ ERROR in process_video_task for job {job_id}:")
        print(f"   Error type: {type(e).__name__}")
        print(f"   Error message: {str(e)}")
        import traceback
        traceback.print_exc()
        
        # Update job with error
        if job_id in jobs:
            jobs[job_id].update({
                'status': 'failed',
                'progress': 0,
                'current_stage': 'failed',
                'message': str(e),
                'error': str(e),
                'updated_at': datetime.utcnow()
            })


@router.get("/status/{job_id}", response_model=JobStatus)
async def get_job_status(
    job_id: str,
    user: dict = Depends(get_current_user)
):
    """
    Get the status of a processing job
    """
    # Check in-memory storage first
    if job_id in jobs:
        job = jobs[job_id]
        
        # Verify user owns this job
        if job['user_id'] != user['uid']:
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Debug logging
        if job['status'] == 'completed':
            print(f"🔍 Returning completed job {job_id} with {len(job.get('clips', []))} clips")
            print(f"📦 Clips data structure:")
            for i, clip in enumerate(job.get('clips', [])):
                print(f"   Clip {i}: {clip.get('title', 'No title')} - {clip.get('clip_id', 'No ID')}")
        
        return JobStatus(**job)
    
    # Check Firestore
    job_doc = db.collection('jobs').document(job_id).get()
    
    if not job_doc.exists:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job_data = job_doc.to_dict()
    
    # Verify user owns this job
    if job_data['user_id'] != user['uid']:
        raise HTTPException(status_code=403, detail="Access denied")
    
    return JobStatus(**job_data)


@router.get("/jobs")
async def get_user_jobs(
    user: dict = Depends(get_current_user),
    limit: int = 20
):
    """
    Get all jobs for the current user
    """
    user_id = user['uid']
    
    # Get from Firestore
    jobs_ref = db.collection('jobs')
    query = jobs_ref.where('user_id', '==', user_id)\
                    .order_by('created_at', direction='DESCENDING')\
                    .limit(limit)
    
    user_jobs = []
    for doc in query.stream():
        job_data = doc.to_dict()
        user_jobs.append(job_data)
    
    return {'jobs': user_jobs}
