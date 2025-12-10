# YouTube Shorts Generator 🎬

A full-stack AI-powered web application that automatically generates viral YouTube Shorts from any YouTube video URL. Similar to Opus Clip, this app uses advanced AI to identify engaging segments, add viral-style captions, and create ready-to-upload vertical videos.

## ✨ Features

### Core Functionality
- 🎥 **Smart Video Processing**: Paste any YouTube URL and get multiple viral-worthy shorts
- 🤖 **AI-Powered Analysis**: Uses Gemini AI and ML models to identify the most engaging segments
- 📝 **Auto-Captions**: Generates viral-style subtitles with dynamic highlighting and emojis
- 🎯 **Smart Cropping**: Automatically converts to 9:16 format with face tracking
- 📊 **Real-time Progress**: Live updates for download, analysis, clipping, and rendering stages
- 💾 **Easy Downloads**: Download individual clips or all shorts as a zip file

### AI Features
- **Audio Analysis**: Detects speech energy, pauses, and engagement patterns
- **Scene Detection**: Identifies scene changes and visual transitions
- **Face Tracking**: Smart cropping that follows faces in the frame
- **Semantic Scoring**: Analyzes transcript for viral potential and keyword density
- **Sentiment Analysis**: Adds contextual emojis based on content sentiment

### User System
- 🔐 **Firebase Authentication**: Secure login/signup
- 🎟️ **Token System**: 60 free tokens per month
- 💳 **Subscription Plans**: Basic, Pro, and Enterprise tiers
- 📊 **Dashboard**: Track usage and processing history

## 🛠️ Tech Stack

### Frontend
- **Framework**: Next.js 14 with TypeScript
- **Styling**: Tailwind CSS with custom design system
- **UI/UX**: Framer Motion for animations, modern glassmorphism design
- **State Management**: React Context API
- **Authentication**: Firebase Auth
- **Real-time**: Socket.IO for progress updates

### Backend
- **Framework**: Python FastAPI
- **Video Download**: yt-dlp with cookie authentication
- **Speech-to-Text**: Faster Whisper
- **AI Analysis**: Google Gemini AI
- **Video Processing**: FFmpeg + MoviePy + OpenCV
- **Face Detection**: OpenCV DNN module
- **Task Queue**: Celery + Redis
- **Database**: Firebase Firestore
- **Storage**: Local filesystem with automatic cleanup

### Infrastructure
- **Frontend Hosting**: Vercel
- **Backend Hosting**: Google Cloud Run
- **Authentication**: Firebase
- **Database**: Firestore
- **File Storage**: Cloud Storage (optional)

---

## 📋 Prerequisites Installation

### 1. Install Node.js (v18 or higher)

**Windows:**
1. Download Node.js from [https://nodejs.org/](https://nodejs.org/)
2. Download the **LTS version** (18.x or higher)
3. Run the installer and follow the setup wizard
4. Verify installation:
```powershell
node --version
npm --version
```

### 2. Install Python (v3.10 or higher)

**Windows:**
1. Download Python from [https://www.python.org/downloads/](https://www.python.org/downloads/)
2. Download **Python 3.10** or higher
3. **IMPORTANT**: Check "Add Python to PATH" during installation
4. Verify installation:
```powershell
python --version
pip --version
```

### 3. Install FFmpeg

**Windows:**

**Option A: Using Chocolatey (Recommended)**
```powershell
# Install Chocolatey first (if not installed)
Set-ExecutionPolicy Bypass -Scope Process -Force; [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072; iex ((New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1'))

# Install FFmpeg
choco install ffmpeg
```

**Option B: Manual Installation**
1. Download FFmpeg from [https://www.gyan.dev/ffmpeg/builds/](https://www.gyan.dev/ffmpeg/builds/)
2. Download the **ffmpeg-release-essentials.zip**
3. Extract to `C:\ffmpeg`
4. Add to PATH:
   - Open System Properties → Environment Variables
   - Edit "Path" under System Variables
   - Add `C:\ffmpeg\bin`
5. Verify installation:
```powershell
ffmpeg -version
```

### 4. Install Git

**Windows:**
1. Download Git from [https://git-scm.com/download/win](https://git-scm.com/download/win)
2. Run the installer with default settings
3. Verify installation:
```powershell
git --version
```

### 5. Install Redis

**Windows:**

**Option A: Using Docker (Recommended)**
```powershell
# Install Docker Desktop from https://www.docker.com/products/docker-desktop/
# Then run Redis:
docker run -d -p 6379:6379 --name redis redis:7-alpine
```

**Option B: Using WSL2**
```powershell
# Install WSL2 first
wsl --install

# In WSL2 terminal:
sudo apt update
sudo apt install redis-server
sudo service redis-server start
```

**Option C: Memurai (Windows Native)**
1. Download from [https://www.memurai.com/](https://www.memurai.com/)
2. Install and start the service

### 6. Install Visual Studio Build Tools (for Python packages)

**Windows:**
1. Download from [https://visualstudio.microsoft.com/downloads/](https://visualstudio.microsoft.com/downloads/)
2. Install "Build Tools for Visual Studio 2022"
3. Select "Desktop development with C++" workload
4. This is required for packages like `dlib` and `face-recognition`

---

## 🚀 Project Setup

### Step 1: Clone the Repository

```powershell
git clone <repository-url>
cd "video cut app"
```

### Step 2: Firebase Setup

1. **Create Firebase Project**
   - Go to [https://console.firebase.google.com](https://console.firebase.google.com)
   - Click "Add project" and follow the wizard
   - Enable Google Analytics (optional)

2. **Enable Authentication**
   - In Firebase Console, go to **Authentication** → **Sign-in method**
   - Enable **Email/Password** provider
   - Click "Save"

3. **Create Firestore Database**
   - Go to **Firestore Database** → **Create database**
   - Start in **production mode**
   - Choose a location close to your users

4. **Get Firebase Credentials**

   **For Backend (Service Account):**
   - Go to **Project Settings** → **Service accounts**
   - Click "Generate new private key"
   - Save the JSON file as `backend/firebase-credentials.json`

   **For Frontend (Web App Config):**
   - Go to **Project Settings** → **General**
   - Scroll to "Your apps" → Click **Web** icon (</>) to add a web app
   - Register app with a nickname
   - Copy the Firebase configuration (you'll need this later)

5. **Get Gemini API Key**
   - Go to [https://makersuite.google.com/app/apikey](https://makersuite.google.com/app/apikey)
   - Click "Create API Key"
   - Copy the API key (you'll need this for backend `.env`)

### Step 3: Backend Setup

```powershell
# Navigate to backend directory
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
.\venv\Scripts\activate

# Upgrade pip
python -m pip install --upgrade pip

# Install dependencies (this may take 10-15 minutes)
pip install -r requirements.txt

# Create .env file from example
copy .env.example .env
```

**Edit `backend/.env` file:**
```env
# Firebase
FIREBASE_CREDENTIALS_PATH=./firebase-credentials.json

# Google Gemini (paste your API key)
GEMINI_API_KEY=your_actual_gemini_api_key_here

# Redis
REDIS_URL=redis://localhost:6379

# File paths
UPLOAD_DIR=./uploads
DOWNLOAD_DIR=./downloads
TEMP_DIR=./temp

# YouTube
YOUTUBE_COOKIES_PATH=./youtube_cookies.txt

# CORS Origins
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000

# Environment
ENVIRONMENT=development

# Processing settings
MAX_VIDEO_DURATION=7200
MIN_CLIP_DURATION=20
MAX_CLIP_DURATION=60
DEFAULT_NUM_CLIPS=5

# Token costs
BASE_TOKEN_COST=20
TOKEN_COST_PER_MINUTE=2

# File retention
FILE_RETENTION_DAYS=1

# Model settings
WHISPER_MODEL=base
FACE_DETECTION_CONFIDENCE=0.5

# Video processing
OUTPUT_WIDTH=1080
OUTPUT_HEIGHT=1920
OUTPUT_FPS=30
OUTPUT_BITRATE=5M

# Subtitle settings
SUBTITLE_FONT_SIZE=48
SUBTITLE_FONT_COLOR=white
SUBTITLE_OUTLINE_COLOR=black
SUBTITLE_OUTLINE_WIDTH=3
```

**Make sure `firebase-credentials.json` is in the backend folder!**

### Step 4: Frontend Setup

```powershell
# Navigate to frontend directory (from project root)
cd ..\frontend

# Install dependencies
npm install

# Create .env.local file from example
copy .env.example .env.local
```

**Edit `frontend/.env.local` file with your Firebase config:**
```env
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_FIREBASE_API_KEY=your_firebase_api_key
NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN=your-project.firebaseapp.com
NEXT_PUBLIC_FIREBASE_PROJECT_ID=your-project-id
NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET=your-project.appspot.com
NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID=your_sender_id
NEXT_PUBLIC_FIREBASE_APP_ID=your_app_id
```

### Step 5: YouTube Cookie Setup (Optional but Recommended)

To avoid "Sign in to confirm you're not a bot" errors:

1. Install browser extension: **"Get cookies.txt LOCALLY"** 
   - [Chrome Extension](https://chrome.google.com/webstore/detail/get-cookiestxt-locally/cclelndahbckbenkjhflpdbgdldlbecc)
   - [Firefox Extension](https://addons.mozilla.org/en-US/firefox/addon/cookies-txt/)

2. Go to [youtube.com](https://youtube.com) and log in to your account

3. Click the extension icon and export cookies

4. Save the file as `backend/youtube_cookies.txt`

---

## 🎯 Running the Application

### ⚡ Quick Start (Recommended)

**Start all services with ONE command:**

```cmd
start-app.bat
```

This will automatically open 4 terminal windows and start:
- 📦 Redis Server
- 🔧 Backend API (http://localhost:8000)
- ⚙️ Celery Worker
- 🎨 Frontend (http://localhost:3000)

**To stop all services:**
```cmd
stop-app.bat
```

> 📖 See [STARTUP-GUIDE.md](STARTUP-GUIDE.md) for detailed instructions and troubleshooting

---

### Option 1: Run Manually

You'll need **4 terminal windows**:

**Terminal 1 - Redis:**
```powershell
# If using Docker:
docker start redis

# If using WSL2:
wsl
sudo service redis-server start
```

**Terminal 2 - Backend API:**
```powershell
cd backend
.\venv\Scripts\activate
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**Terminal 3 - Celery Worker:**
```powershell
cd backend
.\venv\Scripts\activate
celery -A tasks.celery_app worker --loglevel=info --pool=solo
```
> **Note**: Use `--pool=solo` on Windows to avoid multiprocessing issues

**Terminal 4 - Frontend:**
```powershell
cd frontend
npm run dev
```

**Access the application:**
- Frontend: [http://localhost:3000](http://localhost:3000)
- Backend API: [http://localhost:8000](http://localhost:8000)
- API Docs: [http://localhost:8000/docs](http://localhost:8000/docs)

### Option 2: Using Docker Compose

```powershell
# Build and start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down

# Rebuild after code changes
docker-compose up -d --build
```

---

## 🔧 Troubleshooting

### "Cannot find module 'react'" Error
```powershell
cd frontend
rm -rf node_modules package-lock.json
npm install
```

### Python Package Installation Fails
```powershell
# Upgrade pip
python -m pip install --upgrade pip

# Install packages one by one to identify issues
pip install fastapi
pip install uvicorn
# ... etc
```

### FFmpeg Not Found
```powershell
# Verify FFmpeg is in PATH
ffmpeg -version

# If not found, add to PATH manually or reinstall
```

### Redis Connection Error
```powershell
# Check if Redis is running
docker ps  # If using Docker

# Start Redis
docker start redis
```

### Celery Worker Won't Start on Windows
```powershell
# Use solo pool mode
celery -A tasks.celery_app worker --loglevel=info --pool=solo
```

### Port Already in Use
```powershell
# Find process using port 8000
netstat -ano | findstr :8000

# Kill the process (replace PID with actual process ID)
taskkill /PID <PID> /F
```

### Firebase Authentication Error
- Verify `firebase-credentials.json` is in the `backend/` folder
- Check that the file path in `.env` is correct
- Ensure Firebase project has Authentication enabled

---

## 📚 API Documentation

Once the backend is running, visit:
- **Swagger UI**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc**: [http://localhost:8000/redoc](http://localhost:8000/redoc)

### Main Endpoints

#### POST `/api/process`
Process a YouTube video and generate shorts.

**Request:**
```json
{
  "url": "https://www.youtube.com/watch?v=VIDEO_ID",
  "num_clips": 5,
  "clip_duration": [20, 60]
}
```

**Response:**
```json
{
  "job_id": "uuid",
  "status": "processing",
  "clips": []
}
```

#### GET `/api/status/{job_id}`
Get processing status and results.

#### GET `/api/download/{clip_id}`
Download a specific clip.

#### GET `/api/download/zip/{job_id}`
Download all clips as a zip file.

#### GET `/api/tokens/balance`
Get user's token balance (requires authentication).

---

## 💰 Pricing Plans

- **Free Tier**: 60 tokens/month (~2-3 videos)
- **Basic Plan**: $9.99/month - 300 tokens (~10-15 videos)
- **Pro Plan**: $24.99/month - 1000 tokens (~40-50 videos)
- **Enterprise Plan**: $49.99/month - Unlimited tokens

Token cost: ~20-30 tokens per video (varies by length)

---

## 🚢 Deployment

### Frontend (Vercel)

```powershell
# Install Vercel CLI
npm install -g vercel

# Deploy
cd frontend
vercel --prod
```

### Backend (Google Cloud Run)

```powershell
# Install Google Cloud SDK
# Download from: https://cloud.google.com/sdk/docs/install

# Login and set project
gcloud auth login
gcloud config set project YOUR_PROJECT_ID

# Deploy
cd backend
gcloud run deploy shorts-generator \
  --source . \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --memory 4Gi \
  --timeout 3600
```

---

## 📖 How It Works

1. **Input**: User pastes YouTube URL
2. **Download**: Video is downloaded using yt-dlp with cookie authentication
3. **Transcription**: Faster Whisper generates accurate timestamps
4. **Analysis**: 
   - Audio energy detection finds engaging speech patterns
   - Scene detection identifies visual transitions
   - Face detection tracks speakers
   - Gemini AI scores transcript for viral potential
5. **Segment Extraction**: AI combines all signals to select best 20-60s clips
6. **Processing**:
   - Convert to 9:16 vertical format
   - Smart crop with face tracking
   - Add viral-style subtitles with emojis
   - Normalize audio
7. **Rendering**: FFmpeg renders final clips
8. **Output**: User downloads clips or zip file

---

## 🧪 Testing

```powershell
# Backend tests
cd backend
pytest tests/ -v

# Frontend tests
cd frontend
npm run test

# E2E tests
npm run test:e2e
```

---

## 🤝 Contributing

Contributions are welcome! Please read our contributing guidelines first.

---

## 📄 License

MIT License - see LICENSE file for details

---

## 🆘 Support

For issues and questions:
- **GitHub Issues**: Create an issue in this repository
- **Documentation**: Check the `/docs` folder for detailed guides

---

## 🙏 Acknowledgments

- Faster Whisper for accurate transcription
- Google Gemini for AI analysis
- FFmpeg for video processing
- Firebase for authentication and database
- OpenCV for computer vision
- yt-dlp for reliable YouTube downloads

---

**Built with ❤️ for content creators**
