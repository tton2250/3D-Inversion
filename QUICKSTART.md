# GeoInvert Pro - Quick Start Guide

## Prerequisites

- **Python 3.9+** installed
- **Node.js 18+** and npm installed
- **Git** (optional, for version control)

---

## Step 1: Backend Setup

### 1.1 Navigate to backend directory

```bash
cd C:\Users\gallu\geoinvert-pro\backend
```

### 1.2 Create Python virtual environment

```bash
python -m venv venv
```

### 1.3 Activate virtual environment

**Windows:**
```bash
venv\Scripts\activate
```

**Linux/Mac:**
```bash
source venv/bin/activate
```

### 1.4 Install Python dependencies

```bash
pip install -r requirements.txt
```

⚠️ **Note**: SimPEG installation may take 5-10 minutes due to dependencies.

### 1.5 Run the backend server

```bash
python app.py
```

✅ Backend will start at: **http://localhost:8000**

---

## Step 2: Frontend Setup

### 2.1 Open a NEW terminal window

Keep the backend running in the first terminal.

### 2.2 Navigate to frontend directory

```bash
cd C:\Users\gallu\geoinvert-pro\frontend
```

### 2.3 Install Node dependencies

```bash
npm install
```

⚠️ **Note**: This may take 2-5 minutes for first-time install.

### 2.4 Run the frontend development server

```bash
npm run dev
```

✅ Frontend will start at: **http://localhost:5173**

---

## Step 3: Access the Application

1. Open your web browser
2. Navigate to: **http://localhost:5173**
3. You should see the GeoInvert Pro interface with:
   - Project Navigator (left sidebar)
   - Data Canvas (top center)
   - 3D Viewport (bottom center)
   - Parameter Dock (right sidebar)
   - Console Output (bottom)

---

## Testing the Application

### Test 1: Check API Connection

1. Open browser DevTools (F12)
2. Go to Console tab
3. Type: `fetch('http://localhost:8000/api/health').then(r => r.json()).then(console.log)`
4. You should see: `{status: "healthy"}`

### Test 2: Open Workflow Wizard

1. Click the blue **"Workflow Wizard"** button in the header
2. You should see a 6-step workflow modal
3. Navigate through the steps to see the full workflow

### Test 3: View 3D Viewport

1. The 3D viewport (bottom center) should show a rotating cube
2. Try interacting:
   - **Left click + drag**: Rotate camera
   - **Right click + drag**: Pan camera
   - **Scroll**: Zoom in/out

---

## Troubleshooting

### Backend Issues

**Problem**: `ModuleNotFoundError: No module named 'fastapi'`
**Solution**: Make sure virtual environment is activated and dependencies are installed

**Problem**: `Port 8000 already in use`
**Solution**: 
```bash
# Windows
netstat -ano | findstr :8000
taskkill /PID <PID> /F

# Linux/Mac
lsof -ti:8000 | xargs kill -9
```

### Frontend Issues

**Problem**: `Error: Cannot find module 'react'`
**Solution**: Run `npm install` again in the frontend directory

**Problem**: `Port 5173 already in use`
**Solution**: Vite will automatically try port 5174. Check the terminal output for the actual port.

**Problem**: Blank screen or errors
**Solution**: 
1. Check browser console for errors (F12)
2. Ensure backend is running
3. Clear browser cache and reload (Ctrl+Shift+R)

---

## Next Steps

1. **Import Data**: Click "Workflow Wizard" and follow Step 1 to import magnetic survey data
2. **Explore UI**: Familiarize yourself with each panel and their functions
3. **Read Docs**: Check `README.md` for detailed feature documentation
4. **Customize**: Modify parameters in the Parameter Dock to see how they affect outputs

---

## Development Commands

### Frontend
```bash
npm run dev      # Start development server
npm run build    # Build for production
npm run preview  # Preview production build
```

### Backend
```bash
python app.py                    # Start server
uvicorn app:app --reload         # Alternative with auto-reload
python -m pytest tests/          # Run tests (when available)
```

---

## Need Help?

- Check the main `README.md` for detailed documentation
- Review the design document for technical specifications
- Open an issue if you encounter bugs

---

## Architecture Overview

```
┌─────────────────────────────────────────┐
│         Browser (localhost:5173)        │
│  React + Three.js + Tailwind Frontend   │
└─────────────────┬───────────────────────┘
                  │ HTTP/REST API
                  │ (localhost:8000/api)
┌─────────────────▼───────────────────────┐
│      Python FastAPI Backend Server      │
│   ┌─────────────────────────────────┐   │
│   │  SimPEG (Inversion Engine)      │   │
│   │  discretize (Mesh Generation)   │   │
│   │  PyVista (3D Export)            │   │
│   └─────────────────────────────────┘   │
└─────────────────────────────────────────┘
```

Happy modeling! 🎉
