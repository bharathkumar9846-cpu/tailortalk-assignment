from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import os
from agent import DriveAgent

app = FastAPI(title="TailorTalk Drive Agent API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

agent = DriveAgent()


class Message(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str
    history: Optional[List[Message]] = []


class ChatResponse(BaseModel):
    response: str
    files: Optional[list] = []


@app.get("/")
def root():
    return {"status": "TailorTalk Drive Agent is running"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    try:
        history = [{"role": m.role, "content": m.content} for m in request.history]
        result = await agent.chat(request.message, history)
        return ChatResponse(response=result["response"], files=result.get("files", []))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/files")
async def list_files(query: Optional[str] = None):
    """Direct endpoint to list/search files."""
    try:
        files = await agent.search_files(query or "")
        return {"files": files}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
