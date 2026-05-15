# 🗂️ TailorTalk — Google Drive AI Assistant

A conversational AI agent that helps users search, filter, and discover files within a Google Drive folder using natural language.

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python + FastAPI |
| Agent | LangGraph + LangChain |
| LLM | Groq (LLaMA 3.3 70B) |
| Frontend | Streamlit |
| Drive API | Google Service Account |

---

## Project Structure

```
tailortalk/
├── backend/
│   ├── main.py            # FastAPI app & endpoints
│   ├── agent.py           # LangGraph agent + DriveSearchTool
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/
│   ├── app.py             # Streamlit chat UI
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── docker-compose.yml     # Local dev setup
└── render.yaml            # Render.com deployment
```

---

## Setup Guide

### 1. Google Drive & Service Account

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (or use existing)
3. Enable **Google Drive API**
4. Go to **IAM & Admin → Service Accounts** → Create Service Account
5. Give it a name like `tailortalk-agent`
6. Click on the account → **Keys** → **Add Key** → **JSON** → Download
7. Save the JSON as `backend/service_account.json`
8. Copy the service account **email** (looks like `tailortalk-agent@your-project.iam.gserviceaccount.com`)

### 2. Share Drive Folder

1. Open the sample folder: [TailorTalk Sample Folder](https://drive.google.com/drive/folders/1qkx58doSeYrcLjHPDysJyVJ36PsSqqlt)
2. Make a copy to your Drive: **Right-click → Make a copy**
3. Share the copied folder with your **service account email** (Viewer permission is enough)
4. Copy the **Folder ID** from the URL: `https://drive.google.com/drive/folders/YOUR_FOLDER_ID`

### 3. Get Groq API Key

1. Sign up at [console.groq.com](https://console.groq.com)
2. Create an API key (it's free!)

### 4. Configure Environment

```bash
cd backend
cp .env.example .env
# Edit .env and fill in:
# GROQ_API_KEY=your_groq_key
# GOOGLE_DRIVE_FOLDER_ID=your_folder_id
# GOOGLE_SERVICE_ACCOUNT_PATH=service_account.json
```

---

## Running Locally

### Option A: Direct (recommended for development)

```bash
# Terminal 1 — Backend
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# Terminal 2 — Frontend
cd frontend
pip install -r requirements.txt
BACKEND_URL=http://localhost:8000 streamlit run app.py
```

### Option B: Docker Compose

```bash
# Copy and fill your .env at the root level
cp backend/.env.example .env

docker-compose up --build
```

Then open:
- **Frontend**: http://localhost:8501
- **Backend docs**: http://localhost:8000/docs

---

## Deploying to Render.com

1. Push this repo to GitHub
2. Go to [render.com](https://render.com) → New → Blueprint
3. Connect your GitHub repo
4. Render detects `render.yaml` and creates both services
5. Set environment variables in the Render dashboard:
   - `GROQ_API_KEY`
   - `GOOGLE_DRIVE_FOLDER_ID`
   - `GOOGLE_SERVICE_ACCOUNT_JSON` — paste the **entire content** of your service account JSON as a single-line string
6. Deploy!
7. Update `BACKEND_URL` in the frontend service to point to your backend's Render URL

---

## How It Works

### Architecture

```
User (Streamlit UI)
        │
        ▼
FastAPI Backend (/chat endpoint)
        │
        ▼
LangGraph Agent
  ├── LLM (Groq LLaMA 3.3 70B)  ← understands user intent
  └── DriveSearchTool             ← executes Drive API queries
              │
              ▼
      Google Drive API
      (files.list with q= parameter)
```

### Query Translation Examples

| User Message | Generated Drive Query |
|---|---|
| "Find all PDFs" | `mimeType = 'application/pdf'` |
| "Files named budget" | `name contains 'budget'` |
| "Show Google Sheets" | `mimeType = 'application/vnd.google-apps.spreadsheet'` |
| "Files about revenue" | `fullText contains 'revenue'` |
| "Recent files this week" | `modifiedTime > '2024-01-15T00:00:00'` |
| "Invoice PDF from last month" | `name contains 'invoice' and mimeType = 'application/pdf' and modifiedTime > '2024-01-01T00:00:00'` |

### Drive API q Parameter Syntax

The agent leverages the full power of the Drive API query language:

- **Exact name**: `name = 'filename'`
- **Partial name**: `name contains 'keyword'`
- **File type**: `mimeType = 'application/pdf'`
- **Full text search**: `fullText contains 'keyword'`
- **Date filter**: `modifiedTime > '2024-01-01T00:00:00'`
- **Combined**: `name contains 'report' and mimeType = 'application/pdf'`

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Health check |
| GET | `/health` | Status |
| POST | `/chat` | Main chat endpoint |
| GET | `/files?query=...` | Direct file search |
| GET | `/docs` | Swagger UI |

### POST /chat

```json
{
  "message": "Find all PDF files",
  "history": [
    {"role": "user", "content": "Hi"},
    {"role": "assistant", "content": "Hello! How can I help?"}
  ]
}
```

Response:
```json
{
  "response": "I found 3 PDF files in your Drive...",
  "files": [
    {
      "id": "abc123",
      "name": "Q3 Report.pdf",
      "type": "PDF",
      "mimeType": "application/pdf",
      "modifiedTime": "2024-01-15T10:30:00.000Z",
      "link": "https://drive.google.com/file/d/abc123/view"
    }
  ]
}
```

---

## Sample Queries to Test

- "Show me all files"
- "Find all PDFs"  
- "Are there any spreadsheets?"
- "Find files containing 'budget'"
- "Show me images"
- "Find the most recently modified files"
- "Are there any Google Docs?"
- "Find files with 'report' in the name"
