from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import List

from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


@dataclass
class TextChunk:
    source: str
    text: str


class TextbookIndex:
    def __init__(self) -> None:
        self._chunks: List[TextChunk] = []
        self._vectorizer: TfidfVectorizer | None = None
        self._matrix = None
        self._title: str | None = None

    @property
    def chunk_count(self) -> int:
        return len(self._chunks)

    @property
    def title(self) -> str | None:
        return self._title

    @property
    def indexed(self) -> bool:
        return bool(self._chunks and self._matrix is not None)

    def ingest_pdf(self, path: Path) -> None:
        reader = PdfReader(str(path))
        self._title = path.name

        raw_text_by_page: List[tuple[str, str]] = []
        for idx, page in enumerate(reader.pages, start=1):
            page_text = (page.extract_text() or "").strip()
            if page_text:
                raw_text_by_page.append((f"Page {idx}", page_text))

        chunks: List[TextChunk] = []
        for source, text in raw_text_by_page:
            chunks.extend(self._chunk_text(source, text))

        self._chunks = chunks
        if not self._chunks:
            self._vectorizer = None
            self._matrix = None
            return

        self._vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), min_df=1)
        self._matrix = self._vectorizer.fit_transform([c.text for c in self._chunks])

    def retrieve(self, query: str, top_k: int = 3) -> List[dict]:
        if not self.indexed or self._vectorizer is None:
            return []

        query_vec = self._vectorizer.transform([query])
        sims = cosine_similarity(query_vec, self._matrix).ravel()
        ranked = sims.argsort()[::-1][:top_k]

        results = []
        for idx in ranked:
            score = float(sims[idx])
            if score <= 0:
                continue
            c = self._chunks[idx]
            results.append(
                {
                    "source": c.source,
                    "excerpt": c.text[:500],
                    "score": round(score, 4),
                }
            )
        return results

    def _chunk_text(self, source: str, text: str) -> List[TextChunk]:
        cleaned = re.sub(r"\s+", " ", text).strip()
        if not cleaned:
            return []

        pieces = re.split(r"(?<=[.!?])\s+", cleaned)
        chunks: List[TextChunk] = []
        current: List[str] = []
        cur_len = 0
        target_len = 700

        for sentence in pieces:
            sentence = sentence.strip()
            if not sentence:
                continue
            if cur_len + len(sentence) + 1 > target_len and current:
                chunks.append(TextChunk(source=source, text=" ".join(current)))
                current = [sentence]
                cur_len = len(sentence)
            else:
                current.append(sentence)
                cur_len += len(sentence) + 1

        if current:
            chunks.append(TextChunk(source=source, text=" ".join(current)))

        return chunks
