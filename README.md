# Academic AI Notetaker MVP

Rudimentary MVP implementation of the attached design document for an academic AI notetaker.

## What this MVP includes

- Real-time lecture capture from the browser microphone (Web Speech API).
- Manual transcript chunk input fallback.
- PDF textbook upload and ingestion.
- RAG-like context retrieval using local TF-IDF vector search.
- Live summary generation from recent transcript + retrieved textbook context.
- Review mode snapshot with full transcript, key points, and supporting context.
- Modular backend service structure so STT/summarizer providers can be swapped.

## Tech Stack

- Backend: FastAPI
- Frontend: Static HTML/CSS/JS dashboard (served by FastAPI)
- PDF parsing: `pypdf`
- Retrieval: `scikit-learn` TF-IDF + cosine similarity
- Optional LLM summarization: OpenAI Responses API (`OPENAI_API_KEY`)

## Run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Then open: `http://127.0.0.1:8000`

## Environment variables (optional)

- `OPENAI_API_KEY` to enable model-based summaries.
- `OPENAI_MODEL` to override model name (default: `gpt-4o-mini`).

If no API key is set, the app uses a local extractive fallback summarizer.

## API Endpoints

- `POST /api/textbook/upload` - Upload textbook PDF.
- `GET /api/textbook/status` - Check textbook index state.
- `POST /api/lecture/chunk` - Push transcript chunk.
- `POST /api/lecture/reset` - Reset lecture session.
- `GET /api/lecture/summary` - Live summary from recent transcript.
- `GET /api/review` - Post-lecture review snapshot.

## Notes on alignment to design doc

- Implemented now: modular architecture, textbook ingestion/retrieval, live summary UI, review dashboard, real-time capture path.
- Simplified for MVP: browser STT (instead of Whisper/Gemini), local TF-IDF index (instead of Pinecone/Chroma), single-user in-memory session.
- Next upgrade path: Whisper/Gemini streaming STT, persistent vector DB, auth/encryption, multi-lecture storage.
