# YouTube Chatbot Backend

A FastAPI backend that lets you ask questions about YouTube videos. It fetches a video's transcript, translates it to English when needed, splits it into chunks, embeds those chunks in a FAISS vector store, and uses Groq's `openai/gpt-oss-120b` model to answer questions with retrieval-augmented generation (RAG).

---

## How It Works

1. **Extract Video ID** — Parses the YouTube URL (supports `/watch`, `/shorts/`, and `/embed/` formats) to get the video ID.
2. **Fetch Transcript** — Uses `youtube-transcript-api` to pull the transcript. Prefers English; falls back to any available language.
3. **Translate** — If the transcript or chunks are not in English, they are translated using Groq before indexing.
4. **Chunk & Embed** — Splits the transcript into overlapping chunks and embeds them with `sentence-transformers/all-MiniLM-L6-v2` via HuggingFace.
5. **Vector Store** — Stores embeddings in an in-memory FAISS index. The index is cached by video ID and reused for later questions about that video in the same server process.
6. **Answer** — Retrieves the three most relevant chunks and sends them with the question to Groq's `openai/gpt-oss-120b` model.

---

## Project Structure

```
youtube-chatbot-backend/
├── app/
│   ├── main.py                  # FastAPI app and route definitions
│   ├── api/
│   │   └── chat.py
│   ├── core/
│   │   ├── config.py
│   │   └── exceptions.py
│   ├── schemas/
│   │   ├── request.py           # Request body: video_id, question
│   │   └── response.py          # Response body: answere
│   ├── services/
│   │   ├── rag_service.py       # Core RAG pipeline
│   │   ├── transcription.py     # Transcript fetching + translation
│   │   ├── translation.py       # Chunk-level translation for non-English docs
│   │   └── youtube_service.py   # YouTube URL → video ID parser
│   └── utils/
│       └── helpers.py
├── tests/
│   └── test_chat.py
├── .env
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Prerequisites

- Python 3.10+
- A virtual environment (recommended)
- A **Groq** API key — create one at [console.groq.com](https://console.groq.com)

---

## Setup

**1. Navigate to the backend folder**

```powershell
cd youtube-chatbot-backend
```

If you are cloning the repository first, run `git clone <your-repo-url>`, then change into `<cloned-repository>\youtube-chatbot-backend`.

**2. Create and activate a virtual environment** (recommended)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**3. Install dependencies**

```powershell
python -m pip install fastapi uvicorn python-dotenv youtube-transcript-api langchain-text-splitters langchain-huggingface langchain-community langchain-groq faiss-cpu sentence-transformers langdetect pydantic
```

**4. Configure environment variables**

Create a `.env` file in this backend folder and add your Groq API key:

```env
GROQ_API_KEY=your_groq_api_key_here
```

The application loads this file at startup. Keep your API key private and do not commit it to source control. Restart the server after changing the key; the Groq client is cached for the lifetime of the process.

---

## Running the Server

```powershell
python -m uvicorn app.main:app --reload
```

Server starts at `http://127.0.0.1:8000`.

---

## API Reference

### `GET /`

Health check.

**Response**
```json
{ "message": "Server chalo hogaya hai boss" }
```

---

### `POST /get_id`

Ask a question about a YouTube video.

**Request Body**
```json
{
  "video_id": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
  "question": "What is this video about?"
}
```

| Field      | Type   | Description                          |
|------------|--------|--------------------------------------|
| `video_id` | string | Full YouTube video URL               |
| `question` | string | Question to ask about the video      |

**Response**
```json
{
  "answere": "This video is about..."
}
```

**Supported URL formats**
- `https://www.youtube.com/watch?v=VIDEO_ID`
- `https://www.youtube.com/shorts/VIDEO_ID`
- `https://www.youtube.com/embed/VIDEO_ID`

---

## Interactive Docs

Once the server is running, visit:

- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

---

## Tech Stack

| Layer         | Technology                                      |
|---------------|-------------------------------------------------|
| Framework     | FastAPI                                         |
| LLM           | Groq (`openai/gpt-oss-120b`) via LangChain       |
| Embeddings    | `sentence-transformers/all-MiniLM-L6-v2`        |
| Vector Store  | FAISS (in-memory, cached by video ID)            |
| Transcription | `youtube-transcript-api`                        |
| Translation   | Groq LLM (for non-English transcript text)       |
| Validation    | Pydantic v2                                     |

---

## Notes

- On first run, `sentence-transformers` will download the embedding model (~90MB). This is a one-time download.
- The embedding model and vector stores are cached in memory. A video's transcript and FAISS index are reused for subsequent questions handled by the same server process. Caches are lost when the server restarts, and a new process or worker has its own cache.
- Each question still makes a Groq API request. Translating non-English transcript text may require additional Groq requests, so repeated benchmarks can consume API token quota.
- The FAISS cache is in-memory and is not shared across server processes. For production, consider persistent storage and a shared cache.
- The project has no authentication. Do not expose it publicly without adding auth.

## Benchmark Results

The following local runs are illustrative; response times vary with network conditions, Groq model latency, and whether the video's transcript and index are already cached.

| Cache state | Requests | Average per request | Minimum | Maximum |
|-------------|----------|---------------------|---------|---------|
| Before caching | 5 | ~52.76 s | 125s | ~139 s |
| After caching | 5 | 34.79 s | 7.21 s | 139.37 s |
After cache:
Request 1: 200 | 139367.04 ms
Request 2: 200 | 11122.59 ms
Request 3: 200 | 8103.46 ms
Request 4: 200 | 7214.10 ms
Request 5: 200 | 8118.15 ms

In these reported samples, average response time decreased by about 34% after caching. The pre-cache minimum is omitted because the reported 125-second value conflicts with the reported 52.76-second average. For a fair comparison, benchmark the same video and question under the same conditions, and report whether the first request (which may build the cache) is included.
