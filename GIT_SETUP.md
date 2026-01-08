# Git Setup and GitHub Push Guide

## Prerequisites

**Check if Git is installed:**
```bash
git --version
```

If not installed, download from: https://git-scm.com/download/win

---

## Step 1: Initialize Git Repository

Open **PowerShell** or **Command Prompt** in your project directory:

```bash
cd C:\Users\gallu\geoinvert-pro
```

### Initialize Git
```bash
git init
```
✅ Expected output: `Initialized empty Git repository in C:/Users/gallu/geoinvert-pro/.git/`

### Configure Git (if first time)
```bash
git config --global user.name "Your Name"
git config --global user.email "your.email@example.com"
```

---

## Step 2: Stage and Commit Files

### Add all files
```bash
git add .
```

### Check what will be committed
```bash
git status
```
You should see all your files listed in green.

### Commit the files
```bash
git commit -m "Initial commit - GeoInvert Pro v1.0"
```
✅ Expected output: Shows number of files changed

### Verify commit
```bash
git log --oneline
```
You should see your commit message.

---

## Step 3: Create GitHub Repository

### 3.1 Go to GitHub
1. Open https://github.com in your browser
2. Sign in (or create account if needed)

### 3.2 Create New Repository
1. Click the **"+"** button (top right) → **"New repository"**
2. Fill in:
   - **Repository name**: `geoinvert-pro`
   - **Description**: "3D Magnetic Inversion Software - Web Prototype"
   - **Visibility**: Public (or Private if you prefer)
   - ❌ **DO NOT** check "Add a README file" (we already have one)
   - ❌ **DO NOT** add .gitignore (we already have one)
   - ❌ **DO NOT** choose a license (we already have one)
3. Click **"Create repository"**

### 3.3 Copy Repository URL
GitHub will show you commands. Copy your repository URL:
```
https://github.com/YOUR_USERNAME/geoinvert-pro.git
```

---

## Step 4: Push to GitHub

### Set up remote
```bash
git remote add origin https://github.com/YOUR_USERNAME/geoinvert-pro.git
```
Replace `YOUR_USERNAME` with your actual GitHub username.

### Verify remote
```bash
git remote -v
```
Should show your GitHub URL.

### Rename branch to main (if needed)
```bash
git branch -M main
```

### Push to GitHub
```bash
git push -u origin main
```

**First time?** You'll be prompted to authenticate:
- Enter your GitHub username
- For password, use a **Personal Access Token** (not your account password)

### Get Personal Access Token (if needed)
1. GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic)
2. Generate new token
3. Select scopes: `repo` (full control)
4. Copy the token and use it as password

---

## Step 5: Verify on GitHub

1. Go to your repository: `https://github.com/YOUR_USERNAME/geoinvert-pro`
2. You should see all your files:
   - ✅ README.md
   - ✅ frontend/ folder
   - ✅ backend/ folder
   - ✅ All documentation files

---

## 🎉 Success! Your code is on GitHub!

### Next Steps:

1. **Test locally before deploying:**
   ```bash
   # Terminal 1 - Backend
   cd backend
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   python app.py
   
   # Terminal 2 - Frontend
   cd frontend
   npm install
   npm run dev
   ```

2. **Ready to deploy?**
   - Follow `DEPLOY_CHECKLIST.md` to deploy to Netlify + Render

---

## Troubleshooting

### Problem: "git: command not found"
**Solution:** Install Git from https://git-scm.com/download/win

### Problem: "Permission denied (publickey)"
**Solution:** Use HTTPS URL instead of SSH, or set up SSH keys

### Problem: "failed to push some refs"
**Solution:** 
```bash
git pull origin main --rebase
git push -u origin main
```

### Problem: GitHub asks for password but rejects it
**Solution:** Use Personal Access Token instead of account password

---

## Quick Reference

```bash
# See status
git status

# See commit history
git log --oneline

# See remote URL
git remote -v

# Update remote URL (if needed)
git remote set-url origin NEW_URL

# Create new branch
git checkout -b feature-name

# Switch branches
git checkout main

# Pull latest changes
git pull origin main

# Push changes
git add .
git commit -m "Description of changes"
git push origin main
```

---

## Need Help?

If you encounter any issues:
1. Copy the error message
2. Let me know and I can help troubleshoot
3. Check GitHub's help docs: https://docs.github.com

---

**Once pushed to GitHub, you're ready for deployment!** 🚀
