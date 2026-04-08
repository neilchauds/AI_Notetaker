from __future__ import annotations

import os
import re
from typing import List

try:
    from openai import OpenAI
except Exception:  # pragma: no cover
    OpenAI = None  # type: ignore


class Summarizer:
    def __init__(self) -> None:
        self._api_key = os.getenv("OPENAI_API_KEY")
        self._model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self._client = OpenAI(api_key=self._api_key) if (self._api_key and OpenAI) else None

    def summarize(self, transcript: str, context: List[dict]) -> tuple[str, List[str]]:
        if self._client:
            summary, points = self._summarize_with_llm(transcript, context)
            if summary:
                return summary, points

        return self._fallback_summary(transcript)

    def _summarize_with_llm(self, transcript: str, context: List[dict]) -> tuple[str, List[str]]:
        context_blob = "\n\n".join(
            f"[{idx + 1}] {c['source']} (score={c['score']}): {c['excerpt']}"
            for idx, c in enumerate(context)
        )
        prompt = (
            "You are an academic notetaker. Return concise lecture notes grounded in provided context. "
            "If context is missing, rely only on transcript and say so.\n\n"
            f"Transcript:\n{transcript}\n\n"
            f"Retrieved Textbook Context:\n{context_blob or 'None'}\n\n"
            "Respond in JSON with keys: summary (string), key_points (array of 3-6 strings)."
        )

        try:
            resp = self._client.responses.create(
                model=self._model,
                input=prompt,
                temperature=0.2,
                max_output_tokens=350,
            )
            text = resp.output_text
            summary = self._extract_json_field(text, "summary")
            points = self._extract_json_array(text, "key_points")
            return summary, points
        except Exception:
            return "", []

    def _fallback_summary(self, transcript: str) -> tuple[str, List[str]]:
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", transcript) if s.strip()]
        if not sentences:
            return "No lecture content received yet.", []

        top = sentences[-4:]
        summary = " ".join(top)
        points = [f"{idx + 1}. {s}" for idx, s in enumerate(top[:5])]
        return summary, points

    def _extract_json_field(self, text: str, key: str) -> str:
        match = re.search(rf'"{re.escape(key)}"\s*:\s*"(.*?)"', text, re.S)
        if not match:
            return ""
        value = match.group(1)
        return value.replace('\\n', ' ').replace('\\"', '"').strip()

    def _extract_json_array(self, text: str, key: str) -> List[str]:
        arr_match = re.search(rf'"{re.escape(key)}"\s*:\s*\[(.*?)\]', text, re.S)
        if not arr_match:
            return []
        raw = arr_match.group(1)
        items = re.findall(r'"(.*?)"', raw, re.S)
        return [i.replace('\\n', ' ').replace('\\"', '"').strip() for i in items if i.strip()]
