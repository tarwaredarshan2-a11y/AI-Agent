# AutoMate: Personal Assistant Prototype

AutoMate is a student-built Python prototype that connects an OpenAI-powered chat loop to a Streamlit dashboard, a Telegram bot, and a small set of external tools. It can search the web, retrieve YouTube captions, download audio from YouTube URLs, and record or schedule calendar events. It is intended for local experimentation, not unattended or public deployment.

---

## 📑 Table of Contents
1. [Key Features](#-key-features)
2. [System Architecture](#-system-architecture)
3. [APIs, SDKs & Connection Bridges](#-apis-sdks--connection-bridges)
4. [Project Structure](#-project-structure)
5. [Prerequisites & Environment Setup](#-prerequisites--environment-setup)
6. [How to Run the Interfaces](#-how-to-run-the-interfaces)
7. [Example Requests](#example-requests)
8. [Database Schema](#-database-schema)

---

## 🌟 Key Features

* **Web search:** Returns a small set of DuckDuckGo text or news results for the model to summarize. Search availability and result quality depend on the upstream service.
* **YouTube tools:** Retrieves available captions or downloads audio with `yt-dlp`; output format depends on whether FFmpeg is available.
* **Calendar:** Uses Google Calendar OAuth when credentials are configured. Without OAuth credentials, it records a local-only event and clearly reports that no calendar event was created.
* **SQLite history:** Stores chat turns, media paths, and calendar-event records locally. Telegram history is keyed by Telegram user ID; the web interface is a single local-user instance.

---

## 🏛️ System Architecture

```mermaid
flowchart TD
    subgraph UI_Interfaces["🖥️ User Interfaces"]
        TG["📱 Telegram Bot (python-telegram-bot)"]
        WEB["🌐 Streamlit Dashboard (web_app.py)"]
    end

    subgraph Memory_Layer["🧠 Persistent Memory (SQLite: agent_memory.db)"]
        DB_CHAT[("💬 chat_history")]
        DB_MEDIA[("🎵 media_files")]
        DB_EVENTS[("📅 events_logged")]
    end

    subgraph Core_Brain["⚡ AI Brain (src/agent/brain.py)"]
        PROMPT["Context Builder (Injects past 10 interactions)"]
        LLM["OpenAI Engine (gpt-4o-mini-2024-07-18)"]
        LOOP["Multi-Turn Function Calling Loop"]
    end

    subgraph Tool_Registry["🛠️ Tool Layer (src/agent/tools.py)"]
        T_SEARCH["search_web (DuckDuckGo DDGS)"]
        T_AUDIO["download_youtube_audio (yt-dlp + FFmpeg)"]
        T_TRANS["get_youtube_transcript (YouTubeTranscriptApi)"]
        T_CAL["schedule_calendar_event (Google Calendar API)"]
    end

    TG -->|"1. User Message"| DB_CHAT
    WEB -->|"1. User Message"| DB_CHAT

    DB_CHAT -->|"2. Retrieve Last 10 Turns"| PROMPT
    PROMPT --> LLM
    LLM --> LOOP

    LOOP -->|"Call: search_web"| T_SEARCH
    LOOP -->|"Call: download_youtube_audio"| T_AUDIO
    LOOP -->|"Call: get_youtube_transcript"| T_TRANS
    LOOP -->|"Call: schedule_calendar_event"| T_CAL

    T_AUDIO -->|"Log MP3 Path"| DB_MEDIA
    T_CAL -->|"Log ISO Timestamps"| DB_EVENTS

    T_SEARCH -->|"Return Snippets JSON"| LOOP
    T_AUDIO -->|"Return MP3 Status JSON"| LOOP
    T_TRANS -->|"Return Transcript JSON"| LOOP
    T_CAL -->|"Return Calendar Link JSON"| LOOP

    LOOP -->|"Final Synthesized Response"| LLM
    LLM -->|"3. Save Assistant Message"| DB_CHAT

    LLM -->|"Deliver Text + MP3 Audio"| TG
    LLM -->|"Deliver Text + Audio Player Widget"| WEB
```

---

## 🔌 APIs, SDKs & Connection Bridges

| Component | Library / SDK | Target Model / API | Function / Bridge Description |
| :--- | :--- | :--- | :--- |
| **Agent Brain** | `openai` | `gpt-4o-mini-2024-07-18` by default | Runs the chat-completion and tool-calling loop. |
| **Telegram Interface** | `python-telegram-bot` (v22.x) | Telegram Bot API | Asynchronous long-polling listener. Receives text commands and pushes native audio player files. |
| **Web Interface** | `streamlit` (v1.6x) | Browser HTML5 UI | Responsive executive dashboard with conversation streams, live audio players, and sidebar task feeds. |
| **Web Search** | `duckduckgo-search` / `ddgs` | DuckDuckGo Text & News API | Real-time live web browsing without API keys. Provides search snippets and source citations. |
| **Audio Download** | `yt-dlp` + optional `imageio-ffmpeg` | YouTube | Downloads audio for a validated YouTube video ID or URL; output conversion depends on FFmpeg availability. |
| **Transcript Engine**| `youtube-transcript-api` | YouTube Timed Text API | Extracts closed captions and timestamps from YouTube videos for executive briefings. |
| **Calendar Engine** | `google-api-python-client` | Google Calendar API v3 | OAuth2 (`InstalledAppFlow`) integration that books meetings and returns direct event links. |
| **Data Memory** | `sqlite3` | Local SQLite file | Indexed storage for chat history, media metadata, and calendar-event records. |

---

## 📁 Project Structure

```text
AI-Agent/
├── .env.example                # Placeholder environment variables
├── .env                        # Local secrets; do not commit
├── .gitattributes              # Git repository settings
├── agent_memory.db             # Local SQLite database; do not commit
├── credentials.json            # Optional, local Google OAuth client file
├── token.json                  # Local Google OAuth token; do not commit
├── pyproject.toml              # Dependencies and uv package metadata
├── README.md                   # Project documentation
│
├── downloads/                  # Local media storage; do not commit downloads
│   └── audio/                  # Extracted MP3 audio files
│
└── src/
    ├── agent/
    │   ├── __init__.py         # Agent exports
    │   ├── brain.py            # OpenAI LLM orchestration & tool calling loop
    │   └── tools.py            # Strictly typed tool implementations & docstrings
    │
    ├── data/
    │   ├── __init__.py         # Database exports
    │   └── database.py         # SQLite memory layer & indexed query helpers
    │
    └── interfaces/
        ├── __init__.py         # Interface exports
        ├── telegram_bot.py     # Asynchronous Telegram bot listener
        └── web_app.py          # Streamlit dashboard interface
```

The repository currently includes tracked local database and media artifacts. This change leaves those files untouched; do not add credentials, private database contents, or generated downloads to new commits.

---

## ⚙️ Prerequisites & Environment Setup

### 1. Clone & Navigate to the repository
```powershell
cd AI-Agent
```

### 2. Configure environment variables
Copy `.env.example` to `.env` and add the credentials you need. Never commit `.env`:
```env
OPENAI_API_KEY=
TELEGRAM_BOT_TOKEN=
OPENAI_MODEL=gpt-4o-mini-2024-07-18
```

`OPENAI_API_KEY` is required for the agent brain. `TELEGRAM_BOT_TOKEN` is required only for the Telegram interface.

### 3. Google Calendar OAuth (`credentials.json`)
To enable live Google Calendar sync:
1. Go to [Google Cloud Console](https://console.cloud.google.com/).
2. Enable the **Google Calendar API**.
3. Create an **OAuth 2.0 Client ID (Desktop Application)** and download it as `credentials.json` in the root folder.
If OAuth files are omitted, a calendar request is recorded locally and is not sent to Google Calendar.

### 4. Install the project
The project requires Python 3.14 or newer and uses the committed `uv.lock`:
```powershell
uv sync --locked
```

---

## 🚀 How to Run the Interfaces

You can run either the **Streamlit Web App**, the **Telegram Bot**, or both concurrently in separate terminal windows:

### Option A: Launch Streamlit Dashboard
```powershell
uv run streamlit run src/interfaces/web_app.py
```
> The dashboard will automatically launch in your browser at `http://localhost:8501`.

### Option B: Start Telegram Bot Listener
```powershell
uv run python src/interfaces/telegram_bot.py
```
> The bot will begin polling Telegram servers. Open your Telegram app, search for your bot, and send `/start`.

---

## Example Requests

Use these prompts to try the supported workflows:

### 1. Live Web Search & News Briefing
> **Prompt:**
> ```text
> Search the web for the latest advancements in quantum computing in 2026.
> ```
* The assistant may call `search_web` and summarize the results; results are not independently verified.

---

### 2. Pure MP3 YouTube Audio Download & Media Routing
> **Prompt:**
> ```text
> Download audio from a YouTube video you are authorized to download.
> ```
* The tool downloads audio with `yt-dlp`; conversion and playback behavior depend on available formats and FFmpeg.

---

### 3. Closed-Caption YouTube Video Summarization
> **Prompt:**
> ```text
> Get the transcript of a YouTube video with available captions and summarize the main points.
> ```
* **Verification:** AutoMate calls `get_youtube_transcript` to extract closed captions and returns an executive breakdown.

---

### 4. Live Google Calendar Event Booking
> **Prompt:**
> ```text
> Schedule an executive sync titled "AutoMate Architecture Review" on 2026-08-25 from 2:00 PM to 3:00 PM.
> ```
* With valid Google OAuth credentials, the tool attempts to create a Calendar event. Without them, it stores a local-only record and does not create an external event.

---

### 5. Multi-Turn Persistent Context Recall
> **Turn 1:**
> ```text
> Remember that my primary development focus is building autonomous agent workflows in Python.
> ```
> *(Close the browser or restart the bot)*
> 
> **Turn 2:**
> ```text
> What is my primary development focus based on our previous discussions?
> ```
* **Verification:** AutoMate queries `agent_memory.db` via `get_chat_history()`, prepends previous turns to the system prompt, and accurately recalls your preferences.

---

## 🗄️ Database Schema (`agent_memory.db`)

```sql
-- 1. Conversational History
CREATE TABLE chat_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    role TEXT NOT NULL,
    message TEXT NOT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_chat_user_time ON chat_history (user_id, timestamp DESC);

-- 2. Downloaded Media Registry
CREATE TABLE media_files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    file_path TEXT NOT NULL,
    file_type TEXT NOT NULL DEFAULT 'audio',
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_media_user_time ON media_files (user_id, timestamp DESC);

-- 3. Scheduled Calendar Events
CREATE TABLE events_logged (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    summary TEXT NOT NULL,
    start_time TEXT NOT NULL,
    end_time TEXT NOT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_events_user ON events_logged (user_id, timestamp DESC);
```

---

## 👨‍💻 Author & Maintenance
* **Developer**: Darshan Tarware
* **Project**: AutoMate Executive Agent
* **Runtime**: Python 3.14 / uv / OpenAI GPT-4o-mini
