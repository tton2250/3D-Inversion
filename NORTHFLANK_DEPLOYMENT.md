# GeoInvert Pro - Northflank Deployment Guide

Complete step-by-step guide to deploy GeoInvert Pro using **Northflank** (backend) + **Netlify** (frontend).

---

## 🎯 Overview

- **Backend** → Northflank (Docker container)
- **Frontend** → Netlify (static site)
- **Total time:** 20-30 minutes
- **Cost:** FREE (both platforms have free tiers)

---

## 📦 Part 1: Deploy Backend to Northflank

### Step 1: Create Northflank Account

1. Go to: **https://northflank.com/signup**
2. Click **"Sign up with GitHub"** (recommended)
3. Authorize Northflank to access your repositories
4. Complete account setup

### Step 2: Create a New Project

1. In Northflank dashboard, you'll see **"Create your first project"**
2. Click **"Create project"**
3. **Project name:** `GeoInvert Pro`
4. **Project region:** Choose closest to you:
   - 🇺🇸 US East (Virginia)
   - 🇪🇺 Europe (Frankfurt)
   - 🇬🇧 Europe (London)
5. Click **"Create project"**

### Step 3: Create a Service (Backend)

1. Click **"Add service"** → **"Combined service"**
2. **Service type:** Select **"Deploy from GitHub repository"**

### Step 4: Configure Git Repository

1. **Repository:** Select `tton2250/3D-Inversion`
2. **Branch:** `main`
3. **Dockerfile path:** `backend/Dockerfile` (Northflank will auto-detect)
4. **Build context:** `backend/` (important!)
5. Click **"Next"**

### Step 5: Service Configuration

**Basic Settings:**
- **Service name:** `geoinvert-backend`
- **Service type:** `Combined service` (already selected)

**Build Settings:**
- **Dockerfile:** `backend/Dockerfile` ✅
- **Docker context:** `backend/` ✅
- **Build arguments:** Leave empty

**Port Configuration:**
- **Internal port:** `8000`
- ✅ Check **"Enable external access"**
- **External port:** `443` (HTTPS)

**Resources (Free Tier):**
- **CPU:** 0.2 vCPU
- **Memory:** 512 MB
- **Storage:** 1 GB

Click **"Create service"**

### Step 6: Add Environment Variables (Optional)

After service is created:
1. Go to service → **"Environment"** tab
2. Add variable:
   - **Key:** `PYTHON_VERSION`
   - **Value:** `3.11.0`
3. Click **"Save changes"**

### Step 7: Wait for Build

- **Build time:** 15-20 minutes (SimPEG is heavy)
- Watch the **"Builds"** tab for progress
- You'll see logs showing pip installing packages

**Build stages:**
```
→ Pulling base image
→ Installing system dependencies
→ Installing Python packages (this is slow)
→ Copying application code
→ Build complete ✓
```

### Step 8: Get Your Backend URL

Once deployed:
1. Go to service → **"Networking"** tab
2. Copy your **public URL**, looks like:
   ```
   https://geoinvert-backend-xyz.northflank.app
   ```
3. **Save this URL** - you'll need it for frontend!

### Step 9: Test Backend Health

Open your backend URL + `/api/health`:
```
https://your-backend.northflank.app/api/health
```

Should return:
```json
{"status": "healthy"}
```

✅ **Backend deployed!**

---

## 🌐 Part 2: Deploy Frontend to Netlify

### Step 1: Create Netlify Account

1. Go to: **https://app.netlify.com/signup**
2. Click **"Sign up with GitHub"**
3. Authorize Netlify

### Step 2: Create New Site

1. Click **"Add new site"** → **"Import an existing project"**
2. Choose **"Deploy with GitHub"**
3. Select repository: **`tton2250/3D-Inversion`**
4. Click on the repository

### Step 3: Configure Build Settings

**Site settings:**
- **Branch to deploy:** `main`
- **Base directory:** `frontend`
- **Build command:** `npm run build`
- **Publish directory:** `frontend/dist`

**Environment variables:**
Click **"Show advanced"** → **"New variable"**
- **Key:** `VITE_API_URL`
- **Value:** `https://your-backend.northflank.app` (from Part 1, Step 8)

Click **"Deploy site"**

### Step 4: Wait for Deployment

- **Deploy time:** 2-3 minutes
- Watch the deploy log
- Once complete, you'll get a URL like: `https://random-name-123.netlify.app`

### Step 5: Customize Site Name (Optional)

1. Go to **"Site settings"** → **"Change site name"**
2. Enter: `geoinvert-pro` (or your preferred name)
3. Your URL becomes: `https://geoinvert-pro.netlify.app`

---

## 🔐 Part 3: Update Backend CORS

Your frontend needs permission to access your backend.

### Step 1: Update CORS in Code

On your local machine:

1. Open `C:\Users\gallu\geoinvert-pro\backend\app.py`
2. Find the `allowed_origins` list (around line 25)
3. Add your Netlify URL:

```python
allowed_origins = [
    "http://localhost:5173",
    "http://localhost:5174",
    "https://geoinvert-pro.netlify.app",  # Add YOUR actual Netlify URL
]
```

### Step 2: Commit and Push

```bash
cd C:\Users\gallu\geoinvert-pro
git add backend/app.py backend/Dockerfile backend/.dockerignore
git commit -m "Add Dockerfile and production CORS"
git push origin main
```

### Step 3: Northflank Auto-Deploy

Northflank will automatically:
1. Detect the push
2. Rebuild the Docker image
3. Redeploy (takes 3-5 minutes)

Watch the **"Builds"** tab in Northflank.

---

## ✅ Part 4: Test Your Deployed App

### 1. Open Frontend

Go to: `https://your-app.netlify.app`

You should see the GeoInvert Pro interface!

### 2. Test Workflow Wizard

1. Click **"Workflow Wizard"** button (top right)
2. Navigate through all 6 steps
3. Verify no errors in browser console (F12)

### 3. Test 3D Viewport

1. Check the bottom-center panel
2. You should see a rotating cube
3. Test interactions:
   - Left-click drag: Rotate
   - Right-click drag: Pan
   - Scroll: Zoom

### 4. Check API Connection

Open browser console (F12), run:
```javascript
fetch('https://your-backend.northflank.app/api/health')
  .then(r => r.json())
  .then(console.log)
```

Should show: `{status: "healthy"}` ✅

---

## 🎉 Success! Your App is Live!

**Frontend:** https://your-app.netlify.app  
**Backend:** https://your-backend.northflank.app

---

## 🔄 Making Updates

### Update Frontend
```bash
cd C:\Users\gallu\geoinvert-pro
# Make changes to frontend files
git add .
git commit -m "Update frontend"
git push origin main
# Netlify auto-deploys in 2-3 minutes
```

### Update Backend
```bash
# Make changes to backend files
git add .
git commit -m "Update backend"
git push origin main
# Northflank rebuilds and redeploys in 5-10 minutes
```

---

## 🐛 Troubleshooting

### Backend Build Fails

**Check:**
1. Northflank build logs for error messages
2. Dockerfile syntax is correct
3. Requirements.txt has all dependencies

**Common fix:**
- Increase build timeout in service settings
- Check resource limits (free tier has limits)

### Frontend Shows "Failed to fetch"

**Check:**
1. Backend is running (visit health endpoint)
2. VITE_API_URL is set correctly in Netlify
3. CORS is configured with Netlify URL
4. No trailing slash in API URL

### CORS Errors

**Solution:**
1. Verify Netlify URL is in `allowed_origins`
2. Push changes to GitHub
3. Wait for Northflank to redeploy

### Northflank Service Won't Start

**Check:**
1. Port 8000 is exposed in Dockerfile
2. CMD uses correct uvicorn command
3. Check service logs in Northflank dashboard

---

## 💰 Cost & Limits

### Northflank Free Tier
- ✅ 2 services
- ✅ 0.2 vCPU, 512 MB RAM per service
- ✅ Automatic SSL/HTTPS
- ✅ No credit card required
- ⏱️ No sleep/cold starts (unlike Render)

### Netlify Free Tier
- ✅ Unlimited sites
- ✅ 100 GB bandwidth/month
- ✅ 300 build minutes/month
- ✅ Automatic SSL/HTTPS

**Upgrade if needed:**
- Northflank Pro: $20/month (more resources)
- Netlify Pro: $19/month (more bandwidth)

---

## 🔒 Security Checklist

Before sharing publicly:
- [ ] Update `user.name` in git config (not "Your Name")
- [ ] Add authentication to API endpoints
- [ ] Restrict CORS to specific domains only
- [ ] Add rate limiting
- [ ] Enable Northflank firewall rules
- [ ] Set up monitoring/alerts

---

## 📊 Monitoring

### Northflank Dashboard
- **Metrics:** CPU, Memory, Network usage
- **Logs:** Real-time application logs
- **Health checks:** Automatic monitoring

### Netlify Dashboard
- **Build status:** Success/failure logs
- **Deploy history:** Rollback to previous versions
- **Analytics:** Visitor stats (paid)

---

## 🆘 Need Help?

- **Northflank Docs:** https://northflank.com/docs
- **Netlify Docs:** https://docs.netlify.com
- **GeoInvert Issues:** https://github.com/tton2250/3D-Inversion/issues

---

## 🎯 Next Steps

1. ✅ **Test thoroughly** - Try all UI features
2. ✅ **Implement actual data processing** - Backend currently has mock endpoints
3. ✅ **Add authentication** - Protect your API
4. ✅ **Set up custom domain** (optional) - Both platforms support custom domains
5. ✅ **Share with users!**

---

**Congratulations! Your app is deployed and accessible worldwide!** 🌍🎉
