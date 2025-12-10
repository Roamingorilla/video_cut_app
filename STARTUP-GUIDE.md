# 🚀 Quick Start Scripts

This directory contains scripts to easily start and stop all services for the YouTube Shorts Generator with a single command.

## ✨ Available Scripts

### Start Scripts

#### **Option 1: `start-app.bat` (Recommended)**
Double-click this file or run from command prompt:
```cmd
start-app.bat
```

**Advantages:**
- ✅ No execution policy issues
- ✅ Works immediately on any Windows system
- ✅ Simple double-click to run

#### **Option 2: `start-app.ps1`**
Run from PowerShell:
```powershell
.\start-app.ps1
```

**If you get an execution policy error:**
```powershell
# Run this once to allow scripts
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# Then run the script
.\start-app.ps1
```

### Stop Scripts

#### **Option 1: `stop-app.bat` (Recommended)**
```cmd
stop-app.bat
```

#### **Option 2: `stop-app.ps1`**
```powershell
.\stop-app.ps1
```

---

## 📦 What Gets Started

When you run the start script, it launches **4 separate terminal windows**:

1. **📦 Redis Server** (Port 6379)
   - Task queue and caching
   - Runs in Docker container

2. **🔧 Backend API** (Port 8000)
   - FastAPI server
   - Handles video processing requests
   - Access: http://localhost:8000

3. **⚙️ Celery Worker**
   - Background task processor
   - Handles video downloads, transcription, and rendering

4. **🎨 Frontend** (Port 3000)
   - Next.js development server
   - User interface
   - Access: http://localhost:3000

---

## 🎯 Usage

### Starting the App

1. **Make sure prerequisites are installed:**
   - Docker Desktop (for Redis)
   - Node.js (for frontend)
   - Python virtual environment set up (for backend)

2. **Run the start script:**
   ```cmd
   start-app.bat
   ```

3. **Wait 10-30 seconds** for all services to initialize

4. **Open your browser:**
   - Frontend: http://localhost:3000
   - Backend API Docs: http://localhost:8000/docs

### Stopping the App

1. **Run the stop script:**
   ```cmd
   stop-app.bat
   ```

2. **Or manually close** the 4 terminal windows

---

## ⚠️ Troubleshooting

### "Docker is not running"
- Start Docker Desktop
- Wait for it to fully start
- Run the start script again

### "Port already in use"
- Run the stop script first: `stop-app.bat`
- Or manually kill processes:
  ```cmd
  # Find and kill process on port 8000
  netstat -ano | findstr :8000
  taskkill /PID <PID> /F
  ```

### "Virtual environment not found"
- Make sure you've set up the backend:
  ```cmd
  cd backend
  python -m venv venv
  .\venv\Scripts\activate
  pip install -r requirements.txt
  ```

### "npm not found"
- Install Node.js from https://nodejs.org/
- Run `npm install` in the frontend directory

### Scripts won't run (PowerShell)
- Use the `.bat` files instead, or
- Allow script execution:
  ```powershell
  Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
  ```

---

## 🔄 Alternative: Manual Start

If you prefer to start services manually or the scripts don't work:

**Terminal 1 - Redis:**
```cmd
docker start redis
```

**Terminal 2 - Backend:**
```cmd
cd backend
.\venv\Scripts\activate
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**Terminal 3 - Celery:**
```cmd
cd backend
.\venv\Scripts\activate
celery -A tasks.celery_app worker --loglevel=info --pool=solo
```

**Terminal 4 - Frontend:**
```cmd
cd frontend
npm run dev
```

---

## 📝 Notes

- **First time setup**: Make sure to follow the main README.md for initial setup
- **Environment variables**: Ensure `.env` files are configured in both `backend/` and `frontend/`
- **Redis**: The script will automatically create a Redis container if one doesn't exist
- **Logs**: Each service runs in its own terminal window so you can see logs
- **Development mode**: All services run in development/watch mode with auto-reload

---

## 🎉 That's It!

You can now start your entire YouTube Shorts Generator app with just one command!

```cmd
start-app.bat
```

Happy coding! 🚀
