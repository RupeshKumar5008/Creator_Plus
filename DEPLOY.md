# Deploy: backend on Render, website on Vercel

## 1. GitHub
In this folder: git init, git add ., git status (no .env, database or uploads),
git commit -m "CreatorPulse", git branch -M main,
git remote add origin YOUR_REPO_URL, git push -u origin main

## 2. Render
Create a PostgreSQL database, then a Web Service from the repo:
- Root directory: backend
- Build command: pip install -r requirements.txt
- Start command: uvicorn main:app --host 0.0.0.0 --port $PORT
- Add a persistent disk mounted at /var/data
- Environment: DATABASE_URL (the database's internal URL), UPLOAD_DIR=/var/data/uploads,
  COOKIE_SECURE=1, ADMIN_EMAIL, ADMIN_PASSWORD
- Optional: YOUTUBE_API_KEY, ANTHROPIC_API_KEY

## 3. Vercel
Import the same repo:
- Root directory: frontend
- Environment: API_URL=https://your-backend.onrender.com (no slash at the end)
Redeploy if you change API_URL.
