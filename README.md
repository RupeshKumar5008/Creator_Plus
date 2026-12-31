# CreatorPulse (needs Python 3.10+ and Node.js 20+)

Terminal 1:

    cd backend
    python3 -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    ADMIN_EMAIL=you@example.com ADMIN_PASSWORD='choose-8-or-more' uvicorn main:app --port 8000

Terminal 2:

    cd frontend
    npm install
    npm run dev

Open http://localhost:3000. The database is a local SQLite file.
For PostgreSQL, set DATABASE_URL=postgresql+psycopg://user:password@host/dbname
When online with HTTPS, set COOKIE_SECURE=1 (backend) and API_URL (frontend).

YouTube numbers: create a YouTube Data API v3 key in Google Cloud and add
YOUTUBE_API_KEY=your-key before the uvicorn command.
Uploaded files are saved in backend/uploads (set UPLOAD_DIR to a persistent disk when online).

AI drafts: add ANTHROPIC_API_KEY=your-key before the uvicorn command (paid API).

## Creator workspace

The Media library accepts MP4, MOV and WebM uploads up to 100 MB. Files are stored in CreatorPulse for preview. Social publishing is not connected.

Performance reports accepts CSV or PDF files up to 10 MB. Download the CSV template in the dashboard. Required columns are date, title and views. Optional columns are impressions, ctr (percentage) and avg_seconds. CSV uploads show totals, comparisons, charts and the original data. PDF uploads are available as attachments.

Administrators can open Admin workspace to review creator videos and reports. The existing creator management, growth plan and request sections remain available.
