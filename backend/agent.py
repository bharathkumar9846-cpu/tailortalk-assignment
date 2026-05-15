from dotenv import load_dotenv
load_dotenv()

import os
import json
import asyncio
from typing import Any, Dict, List
from datetime import datetime

from google.oauth2 import service_account
from googleapiclient.discovery import build
from groq import Groq

SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]
FOLDER_ID = os.getenv("GOOGLE_DRIVE_FOLDER_ID", "")


def get_drive_service():
    creds_json = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON")
    if creds_json:
        info = json.loads(creds_json)
        credentials = service_account.Credentials.from_service_account_info(info, scopes=SCOPES)
    else:
        creds_path = os.getenv("GOOGLE_SERVICE_ACCOUNT_PATH", "service_account.json")
        credentials = service_account.Credentials.from_service_account_file(creds_path, scopes=SCOPES)
    return build("drive", "v3", credentials=credentials)


def search_drive(query_string: str) -> List[Dict]:
    service = get_drive_service()
    base_query = f"'{FOLDER_ID}' in parents and trashed = false"
    if query_string and query_string.strip():
        full_query = f"({base_query}) and ({query_string})"
    else:
        full_query = base_query

    results = service.files().list(
        q=full_query,
        pageSize=20,
        fields="files(id, name, mimeType, modifiedTime, size, webViewLink)",
        orderBy="modifiedTime desc",
    ).execute()

    files = results.get("files", [])
    formatted = []
    for f in files:
        mime = f.get("mimeType", "")
        formatted.append({
            "id": f["id"],
            "name": f["name"],
            "type": _friendly_mime(mime),
            "mimeType": mime,
            "modifiedTime": f.get("modifiedTime", ""),
            "size": f.get("size", "N/A"),
            "link": f.get("webViewLink", f"https://drive.google.com/file/d/{f['id']}/view"),
        })
    return formatted


def _friendly_mime(mime: str) -> str:
    mappings = {
        "application/pdf": "PDF",
        "application/vnd.google-apps.document": "Google Doc",
        "application/vnd.google-apps.spreadsheet": "Google Sheet",
        "application/vnd.google-apps.presentation": "Google Slides",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "Excel",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "Word Doc",
        "text/plain": "Text File",
        "text/csv": "CSV",
        "image/png": "PNG Image",
        "image/jpeg": "JPEG Image",
    }
    return mappings.get(mime, mime.split("/")[-1].upper())


SYSTEM_PROMPT = """You are TailorTalk, a Google Drive assistant. Help users find files.

When a user asks to find files, generate a Google Drive API query string, then call the search tool.

Today's date: {today}

## Query examples:
- All files: (empty string)
- PDFs: mimeType = 'application/pdf'
- Google Docs: mimeType = 'application/vnd.google-apps.document'  
- Google Sheets: mimeType = 'application/vnd.google-apps.spreadsheet'
- Name search: name contains 'report'
- Exact name: name = 'budget'
- Full text: fullText contains 'invoice'
- Recent: modifiedTime > '2024-01-01T00:00:00'
- Combined: name contains 'report' and mimeType = 'application/pdf'
- Images: mimeType contains 'image'

You must respond with a JSON object in this exact format:
{{
  "query": "the drive api query string here (empty string for all files)",
  "message": "A friendly message to show the user before results"
}}

Only respond with the JSON, nothing else."""

FOLLOW_UP_PROMPT = """You are TailorTalk, a Google Drive assistant. 

The user asked: {user_message}
You searched Drive with query: {query}
Files found: {files_summary}

Now write a friendly, conversational response presenting these results.
Mention how many files were found and list them with their names and types.
If no files found, suggest alternative searches.
Keep it concise and helpful."""


class DriveAgent:
    def __init__(self):
        self.client = Groq(api_key=os.getenv("GROQ_API_KEY"))

    async def chat(self, user_message: str, history: List[Dict]) -> Dict:
        today = datetime.now().strftime("%Y-%m-%d")

        system = SYSTEM_PROMPT.format(today=today)
        messages = [{"role": "system", "content": system}]
        for msg in history[-6:]:
            messages.append({"role": msg["role"], "content": msg["content"]})
        messages.append({"role": "user", "content": user_message})

        response = await asyncio.to_thread(
            self.client.chat.completions.create,
            model="llama-3.3-70b-versatile",
            messages=messages,
            temperature=0.1,
            max_tokens=200,
        )

        raw = response.choices[0].message.content.strip()

        try:
            if "```" in raw:
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]
            parsed = json.loads(raw)
            drive_query = parsed.get("query", "")
        except Exception:
            drive_query = ""

        try:
            files = await asyncio.to_thread(search_drive, drive_query)
        except Exception as e:
            return {
                "response": f"Error searching Drive: {str(e)}",
                "files": []
            }

        files_summary = json.dumps([{"name": f["name"], "type": f["type"]} for f in files[:10]])
        follow_up_messages = [
            {"role": "system", "content": FOLLOW_UP_PROMPT.format(
                user_message=user_message,
                query=drive_query or "(all files)",
                files_summary=files_summary if files else "No files found"
            )},
            {"role": "user", "content": "Present the results."}
        ]

        follow_up = await asyncio.to_thread(
            self.client.chat.completions.create,
            model="llama-3.3-70b-versatile",
            messages=follow_up_messages,
            temperature=0.3,
            max_tokens=500,
        )

        final_response = follow_up.choices[0].message.content.strip()
        return {"response": final_response, "files": files}

    async def search_files(self, query: str) -> List[Dict]:
        return await asyncio.to_thread(search_drive, query)
