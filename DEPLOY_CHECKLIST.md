# 🚀 Deployment Checklist

Follow this checklist to deploy GeoInvert Pro to Netlify + Render.com

---

## ✅ Pre-Deployment

- [ ] Test app locally (both frontend and backend running)
- [ ] Commit all changes to Git
- [ ] Create GitHub repository (if not done)
- [ ] Push code to GitHub

```bash
git init
git add .
git commit -m "Ready for deployment"
git remote add origin https://github.com/YOUR_USERNAME/geoinvert-pro.git
git push -u origin main
```

---

## ✅ Backend Deployment (Render.com)

- [ ] Create Render.com account (https://render.com)
- [ ] Click "New +" → "Web Service"
- [ ] Connect GitHub repository
- [ ] Configure settings:
  - Name: `geoinvert-pro-backend`
  - Root Directory: `backend`
  - Build Command: `pip install -r requirements.txt`
  - Start Command: `uvicorn app:app --host 0.0.0.0 --port $PORT`
  - Instance Type: Free
- [ ] Add environment variable: `PYTHON_VERSION = 3.11.0`
- [ ] Click "Create Web Service"
- [ ] **WAIT 10-15 minutes for build** ☕
- [ ] Copy your backend URL: `https://your-backend.onrender.com`
- [ ] Test health endpoint:
  ```bash
  curl https://YOUR-BACKEND-URL.onrender.com/api/health
  ```
  Should return: `{"status":"healthy"}` ✅

---

## ✅ Frontend Deployment (Netlify)

- [ ] Create Netlify account (https://netlify.com)
- [ ] Create `.env.production` file in `frontend/`:
  ```
  VITE_API_URL=https://YOUR-BACKEND-URL.onrender.com
  ```
- [ ] Build frontend locally to test:
  ```bash
  cd frontend
  npm run build
  ```
- [ ] Deploy to Netlify:

### Option A: Drag & Drop (Fastest)
- [ ] Go to Netlify dashboard
- [ ] Drag `frontend/dist` folder onto the page
- [ ] Wait 30 seconds
- [ ] Copy your Netlify URL: `https://random-name.netlify.app`

### Option B: GitHub Auto-Deploy (Recommended)
- [ ] Click "Add new site" → "Import from Git"
- [ ] Select your repository
- [ ] Configure:
  - Base directory: `frontend`
  - Build command: `npm run build`
  - Publish directory: `frontend/dist`
- [ ] Add environment variable:
  - Key: `VITE_API_URL`
  - Value: `https://YOUR-BACKEND-URL.onrender.com`
- [ ] Click "Deploy site"
- [ ] Copy your Netlify URL

---

## ✅ Post-Deployment Configuration

- [ ] Update backend CORS in `backend/app.py`:
  ```python
  allowed_origins = [
      "http://localhost:5173",
      "https://YOUR-NETLIFY-URL.netlify.app"  # Add this
  ]
  ```
- [ ] Commit and push changes:
  ```bash
  git add backend/app.py
  git commit -m "Add production CORS"
  git push
  ```
- [ ] Wait for Render to auto-deploy (2-3 minutes)

---

## ✅ Testing

- [ ] Open your Netlify URL in browser
- [ ] Open DevTools (F12) → Console tab
- [ ] Check for errors (should be none)
- [ ] Click "Workflow Wizard" button
- [ ] Test UI interactions:
  - [ ] 3D viewport rotates
  - [ ] Parameter inputs work
  - [ ] Console shows messages
  - [ ] Navigator panel expands/collapses

---

## ✅ Final Steps

- [ ] Test on mobile device
- [ ] Share app URL with team
- [ ] Monitor Render logs for any backend errors
- [ ] Update `README.md` with production URLs

---

## 🎉 Deployed URLs

**Frontend (Netlify):**  
`https://________________________.netlify.app`

**Backend (Render.com):**  
`https://________________________.onrender.com`

---

## 🐛 Common Issues

**Problem:** Frontend shows "Failed to fetch"  
**Solution:** Check VITE_API_URL in Netlify environment variables

**Problem:** CORS error in browser console  
**Solution:** Add Netlify URL to allowed_origins in backend/app.py

**Problem:** Backend not responding  
**Solution:** Check Render logs, backend might be sleeping (wakes in 30s)

**Problem:** Build fails on Render  
**Solution:** Check Python version, increase build timeout

---

## 📝 Notes

- Render free tier sleeps after 15 min inactivity (first request takes ~30s)
- Netlify builds are instant for subsequent deployments
- Both services auto-deploy on git push (if GitHub connected)

---

✅ **All done? Congratulations!** 🎊

Your app is now live and accessible worldwide!
