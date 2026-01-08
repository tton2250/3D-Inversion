# GeoInvert Pro - Deployment Guide

## Overview

This guide covers deploying GeoInvert Pro to the web:
- **Frontend** → Netlify (static hosting)
- **Backend** → Render.com (Python hosting)

Both services offer **free tiers** suitable for prototyping.

---

## 🚀 Part 1: Deploy Backend to Render.com

### Step 1: Create Render Account

1. Go to https://render.com
2. Click **"Get Started"**
3. Sign up with GitHub (recommended) or email

### Step 2: Push Code to GitHub

If you haven't already:

```bash
cd C:\Users\gallu\geoinvert-pro
git init
git add .
git commit -m "Initial commit - GeoInvert Pro"

# Create a new repository on GitHub, then:
git remote add origin https://github.com/YOUR_USERNAME/geoinvert-pro.git
git branch -M main
git push -u origin main
```

### Step 3: Create New Web Service on Render

1. In Render dashboard, click **"New +"** → **"Web Service"**
2. Connect your GitHub repository
3. Configure the service:

| Setting | Value |
|---------|-------|
| **Name** | `geoinvert-pro-backend` |
| **Region** | Choose closest to you |
| **Branch** | `main` |
| **Root Directory** | `backend` |
| **Runtime** | `Python 3` |
| **Build Command** | `pip install -r requirements.txt` |
| **Start Command** | `uvicorn app:app --host 0.0.0.0 --port $PORT` |
| **Instance Type** | `Free` |

4. Add environment variable:
   - Key: `PYTHON_VERSION`
   - Value: `3.11.0`

5. Click **"Create Web Service"**

### Step 4: Wait for Build

- Build will take **10-15 minutes** (SimPEG has many dependencies)
- Watch the logs for any errors
- Once deployed, you'll get a URL like: `https://geoinvert-pro-backend.onrender.com`

### Step 5: Test Backend

```bash
curl https://YOUR-BACKEND-URL.onrender.com/api/health
```

Should return: `{"status":"healthy"}`

---

## 🌐 Part 2: Deploy Frontend to Netlify

### Step 1: Create Netlify Account

1. Go to https://netlify.com
2. Click **"Sign up"**
3. Sign up with GitHub (recommended)

### Step 2: Update Frontend with Backend URL

Create a `.env.production` file in the `frontend` directory:

```bash
cd C:\Users\gallu\geoinvert-pro\frontend
echo VITE_API_URL=https://YOUR-BACKEND-URL.onrender.com > .env.production
```

Replace `YOUR-BACKEND-URL` with your actual Render.com URL.

### Step 3: Build Frontend Locally (Test)

```bash
cd frontend
npm run build
```

This creates a `dist` folder with production files.

### Step 4: Deploy to Netlify

**Option A: Drag & Drop (Easiest)**

1. In Netlify dashboard, go to **"Sites"**
2. Drag the `frontend/dist` folder onto the page
3. Netlify will deploy it instantly
4. You'll get a URL like: `https://random-name-123456.netlify.app`

**Option B: Connect GitHub (Automatic Deploys)**

1. In Netlify dashboard, click **"Add new site"** → **"Import an existing project"**
2. Choose **"GitHub"** and authorize
3. Select your `geoinvert-pro` repository
4. Configure build settings:

| Setting | Value |
|---------|-------|
| **Base directory** | `frontend` |
| **Build command** | `npm run build` |
| **Publish directory** | `frontend/dist` |

5. Add environment variable:
   - Key: `VITE_API_URL`
   - Value: `https://YOUR-BACKEND-URL.onrender.com`

6. Click **"Deploy site"**

### Step 5: Update Backend CORS

Edit `backend/app.py` and add your Netlify URL to `allowed_origins`:

```python
allowed_origins = [
    "http://localhost:5173",
    "https://your-actual-netlify-url.netlify.app"  # Add this line
]
```

Commit and push to trigger backend redeploy on Render.

---

## 🎯 Part 3: Test the Deployed App

1. **Open your Netlify URL** in a browser
2. **Open browser DevTools** (F12) → Console
3. **Check for errors** - look for CORS or network errors
4. **Click "Workflow Wizard"** to test UI
5. **Try importing data** (if implemented)

---

## 🐛 Troubleshooting

### Issue: Backend not responding

**Check:**
1. Backend is deployed and running on Render
2. Health check passes: `curl https://YOUR-BACKEND.onrender.com/api/health`
3. CORS is configured with your Netlify URL

### Issue: CORS errors in browser console

**Solution:**
- Add your Netlify URL to `allowed_origins` in `backend/app.py`
- Redeploy backend on Render

### Issue: "Failed to fetch" errors

**Check:**
1. Frontend environment variable is set correctly
2. Backend URL doesn't have trailing slash
3. Backend is actually running (check Render logs)

### Issue: Render build fails

**Common causes:**
- Python version mismatch
- Missing dependencies
- SimPEG installation timeout (increase build timeout in settings)

---

## 🔄 Making Updates

### Update Frontend

**If using drag & drop:**
```bash
cd frontend
npm run build
# Drag new dist folder to Netlify
```

**If using GitHub:**
```bash
git add .
git commit -m "Update frontend"
git push
# Netlify auto-deploys
```

### Update Backend

```bash
git add .
git commit -m "Update backend"
git push
# Render auto-deploys
```

---

## 💰 Cost Breakdown

### Free Tier Limits

**Render.com Free Tier:**
- ✅ 750 hours/month (enough for 1 service running 24/7)
- ✅ Automatic HTTPS
- ❌ Sleeps after 15 min of inactivity (wakes on request, ~30s delay)
- ❌ Build time limited

**Netlify Free Tier:**
- ✅ Unlimited sites
- ✅ 100 GB bandwidth/month
- ✅ Automatic HTTPS
- ✅ Instant global CDN
- ✅ 300 build minutes/month

### If You Exceed Free Tier

**Render.com Paid:**
- Starter: $7/month (no sleep, faster builds)
- Standard: $25/month (dedicated resources)

**Netlify Paid:**
- Pro: $19/month (more bandwidth, priority builds)

---

## 🔐 Security Recommendations

### For Production Use

1. **Add authentication** to backend API
2. **Use environment variables** for secrets
3. **Enable rate limiting** on API endpoints
4. **Set up monitoring** (Render provides basic monitoring)
5. **Add HTTPS enforcement**
6. **Restrict CORS** to specific domains only

---

## 🎉 Success!

Once deployed, share your app:
- Frontend: `https://your-app.netlify.app`
- Backend API: `https://your-backend.onrender.com`

---

## Alternative Deployment Options

If Render.com doesn't work for you:

**Backend Alternatives:**
- Railway.app (has free tier)
- Fly.io (pay-as-you-go)
- Google Cloud Run (pay-as-you-go, generous free tier)
- AWS Lambda + API Gateway (serverless, complex setup)

**Frontend Alternatives:**
- Vercel (similar to Netlify)
- GitHub Pages (free, but limited)
- Cloudflare Pages (fast, free tier)

---

Need help? Check the main `README.md` or open an issue!
