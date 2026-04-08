from __future__ import annotations

import tempfile
from collections import deque
from pathlib import Path
from typing import Deque

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.models import LectureChunk, SummaryResponse, TextbookStatus
from app.services.summarizer import Summarizer
from app.services.textbook_index import TextbookIndex

app = FastAPI(title="Academic AI Notetaker MVP")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

textbook_index = TextbookIndex()
summarizer = Summarizer()
transcript_history: Deque[str] = deque(maxlen=200)

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def root() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
def health() -> dict:
    return {"ok": True}


@app.post("/api/textbook/upload", response_model=TextbookStatus)
async def upload_textbook(file: UploadFile = File(...)) -> TextbookStatus:
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = Path(tmp.name)

    try:
        textbook_index.ingest_pdf(tmp_path)
    finally:
        tmp_path.unlink(missing_ok=True)

    return TextbookStatus(
        indexed=textbook_index.indexed,
        chunk_count=textbook_index.chunk_count,
        title=textbook_index.title,
    )


@app.get("/api/textbook/status", response_model=TextbookStatus)
def textbook_status() -> TextbookStatus:
    return TextbookStatus(
        indexed=textbook_index.indexed,
        chunk_count=textbook_index.chunk_count,
        title=textbook_index.title,
    )


@app.post("/api/lecture/chunk")
def push_lecture_chunk(chunk: LectureChunk) -> dict:
    transcript_history.append(chunk.text.strip())
    return {"ok": True, "segments": len(transcript_history)}


@app.post("/api/lecture/reset")
def reset_lecture() -> dict:
    transcript_history.clear()
    return {"ok": True}


@app.get("/api/lecture/summary", response_model=SummaryResponse)
def lecture_summary() -> SummaryResponse:
    if not transcript_history:
        return SummaryResponse(
            summary="No lecture transcript yet.",
            key_points=[],
            recent_transcript="",
            context=[],
        )

    recent = " ".join(list(transcript_history)[-20:])
    ctx = textbook_index.retrieve(recent, top_k=3)
    summary, key_points = summarizer.summarize(recent, ctx)

    return SummaryResponse(
        summary=summary,
        key_points=key_points,
        recent_transcript=recent,
        context=ctx,
    )


@app.get("/api/review")
def review_notes() -> dict:
    full_transcript = " ".join(transcript_history)
    ctx = textbook_index.retrieve(full_transcript, top_k=5) if full_transcript else []
    summary, key_points = summarizer.summarize(full_transcript or "No transcript captured.", ctx)

    return {
        "summary": summary,
        "key_points": key_points,
        "full_transcript": full_transcript,
        "context": ctx,
        "textbook": textbook_index.title,
    }
