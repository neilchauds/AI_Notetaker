from __future__ import annotations

from typing import List

from pydantic import BaseModel, Field


class LectureChunk(BaseModel):
    text: str = Field(..., min_length=1)


class RetrievedContext(BaseModel):
    source: str
    excerpt: str
    score: float


class SummaryResponse(BaseModel):
    summary: str
    key_points: List[str]
    recent_transcript: str
    context: List[RetrievedContext]


class TextbookStatus(BaseModel):
    indexed: bool
    chunk_count: int
    title: str | None = None
