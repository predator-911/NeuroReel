# NeuroReel AI

**Autonomous 3D short video generation agent.** Fully automated pipeline: from viral science idea to published YouTube Short — no manual steps.

---

## Why this is agentic AI

- **Decides** which idea to produce (scores and selects the best).
- **Plans** script and scenes without human input.
- **Retries** failed API calls and continues when steps are recoverable.
- **Runs on a schedule** (cron / worker) with zero manual trigger.
- **Logs and persists** run metadata for observability.

No human in the loop: idea → script → scenes → images → voice → music → video → subtitles → export → upload.

---

## Architecture (high level)

```
                    ┌─────────────────────────────────────────────────────────────┐
                    │                    NeuroReel AI Pipeline                     │
                    └─────────────────────────────────────────────────────────────┘
                                              │
     ┌───────────────────────────────────────┼───────────────────────────────────────┐
     │                                       ▼                                       │
     │  ┌─────────────┐   ┌─────────────┐   ┌─────────────┐   ┌─────────────────┐   │
     │  │ Idea Engine │──▶│   Scoring   │──▶│Script Engine│──▶│  Scene Engine    │   │
     │  │ (LLM free)  │   │   Engine    │   │  (LLM free) │   │  (LLM free)      │   │
     │  └─────────────┘   └─────────────┘   └─────────────┘   └────────┬────────┘   │
     │         │                  │                 │                        │      │
     │         ▼                  ▼                 ▼                        ▼      │
     │  ┌─────────────┐   ┌─────────────┐   ┌─────────────┐   ┌─────────────────┐   │
     │  │ Image Eng.  │   │ Voice Eng.  │   │ Music Eng.  │   │ Subtitle Eng.   │   │
     │  │ (HF / free) │   │ (gTTS/Coqui)│   │ (Pixabay)   │   │ (SRT)           │   │
     │  └──────┬──────┘   └──────┬──────┘   └──────┬──────┘   └────────┬────────┘   │
     │         │                │                │                        │      │
     │         └────────────────┴────────────────┴────────────────────────┘      │
     │                                      │                                      │
     │                                      ▼                                      │
     │                         ┌─────────────────────────┐                         │
     │                         │     Video Engine        │                         │
     │                         │ (FFmpeg: Ken Burns,     │                         │
     │                         │  crossfade, voice,      │                         │
     │                         │  music, burn subs)      │                         │
     │                         └────────────┬────────────┘                         │
     │                                      │                                      │
     │                                      ▼                                      │
     │                         ┌─────────────────────────┐                         │
     │                         │   YouTube Engine        │                         │
     │                         │   (Data API v3)         │                         │
     │                         └─────────────────────────┘                         │
     └─────────────────────────────────────────────────────────────────────────────┘
```

---

## Flow

1. **Idea engine** — Generates N viral 3D science short ideas (OpenRouter free LLM).
2. **Scoring engine** — Picks the best idea automatically (LLM).
3. **Script engine** — Writes a 30–60s cinematic voiceover script.
4. **Scene engine** — Splits script into scenes with image prompts and durations.
5. **Image engine** — Generates one image per scene (HuggingFace free inference or placeholder).
6. **Voice engine** — Synthesizes voiceover (gTTS or Coqui TTS).
7. **Music engine** — Fetches background music (Pixabay).
8. **Video engine** — Builds 1080×1920 vertical MP4 with FFmpeg (Ken Burns, crossfade, voice, music, SRT).
9. **Subtitle engine** — Generates SRT and burns into video.
10. **YouTube engine** — Uploads final MP4 (optional; needs OAuth).

All steps use **free APIs or open-source tools only** (no Runway, Pika, paid ElevenLabs, etc.).

---

## Repository layout

```
neuroreel/
  main.py                 # CLI entrypoint (one-shot pipeline)
  config.py               # Config facade (backward compat)
  scheduler.py            # Scheduled runs (cron/worker)
  exceptions.py           # NeuroReelError, PipelineError, RecoverableError
  idea_engine.py          # Idea generation
  scoring_engine.py       # Idea selection
  script_engine.py        # Script writing
  scene_engine.py         # Scene breakdown
  image_engine.py         # Image generation
  voice_engine.py         # Voiceover (TTS)
  music_engine.py         # Background music
  video_engine.py         # FFmpeg assembly
  subtitle_engine.py     # SRT generation
  youtube_engine.py      # Upload
  core/                   # Config, logging, retry
    config.py             # Validated Settings (single source of truth)
    logging.py            # Structured logging + run_id context
    retry.py              # Retry with exponential backoff
  domain/
    models.py             # VideoIdea, Script, Scene, RunRecord
  services/
    pipeline.py           # Pipeline orchestration
    run_store.py          # Run persistence (runs.json)
  api/                    # HTTP API
    app.py                # FastAPI factory
    routes.py             # /api/runs, /api/logs, /api/video/{id}
    schemas.py            # Response shapes
  dashboard/              # Web UI
    app.py                # create_app() entrypoint
    templates/index.html  # Dashboard (Tailwind)
  utils/
    logger.py             # Delegates to core.logging
    helpers.py            # retry_sync (core), retry_async, paths
  requirements.txt
  Dockerfile
README.md
render.yaml
.env.example
```

---

## Setup (local)

### 1. Clone and enter

```bash
git clone <repo-url>
cd "NeuroReel AI"
```

### 2. Python env

```bash
python -m venv .venv
.venv\Scripts\activate   # Windows
# source .venv/bin/activate  # Linux/macOS
pip install -r neuroreel/requirements.txt
```

### 3. FFmpeg

Install [FFmpeg](https://ffmpeg.org/) and ensure `ffmpeg` and `ffprobe` are on `PATH`.

### 4. Environment

```bash
copy .env.example .env
# Edit .env and set API keys (all free tier).
```

### 5. Run one pipeline (no dashboard)

```bash
set PYTHONPATH=neuroreel
python neuroreel/main.py
```

### 6. Run dashboard

```bash
set PYTHONPATH=neuroreel
python -m uvicorn neuroreel.dashboard.app:app --reload --app-dir neuroreel
# Or from repo root with module path:
python -c "import sys; sys.path.insert(0,'neuroreel'); from neuroreel.dashboard.app import app" && uvicorn neuroreel.dashboard.app:app --host 0.0.0.0 --port 8000
```

From repo root with `PYTHONPATH=.` (if neuroreel is the package name at root, adjust as needed):

```bash
set PYTHONPATH=.
cd neuroreel
uvicorn dashboard.app:app --host 0.0.0.0 --port 8000
```

Or run the dashboard module:

```bash
cd neuroreel
python -m uvicorn neuroreel.dashboard.app:app --host 0.0.0.0 --port 8000
```

Easiest from repo root:

```bash
pip install -r neuroreel/requirements.txt
set PYTHONPATH=neuroreel
python neuroreel/dashboard/app.py
```

(`app.py` runs uvicorn in `if __name__ == "__main__"`.)

### 7. Generate a sample video

```bash
# From repo root (NeuroReel AI)
python run_pipeline.py
```

Or with explicit path:

```bash
set PYTHONPATH=.
python neuroreel/main.py
```

- Set at least `OPENROUTER_API_KEY` in `.env` for ideas/script (optional: `HUGGINGFACE_API_KEY`, `PIXABAY_API_KEY`).
- Output: `neuroreel/output/<run_id>/final.mp4` and run metadata in `neuroreel/output/runs.json`.
- Open dashboard: `python run_dashboard.py` then visit `http://localhost:8000` for latest run, logs, and download.

---

## Environment variables

| Variable | Description | Required |
|----------|-------------|----------|
| `OPENROUTER_API_KEY` | OpenRouter API key (free tier) | Recommended for ideas/script/scenes |
| `OPENROUTER_MODEL` | Model id, e.g. `google/gemma-2-9b-it:free` | No (default in config) |
| `HUGGINGFACE_API_KEY` | HuggingFace token for image inference | Optional (placeholder if missing) |
| `PIXABAY_API_KEY` | Pixabay API key for music | Optional |
| `YOUTUBE_CLIENT_SECRETS_FILE` or `YOUTUBE_CREDENTIALS_JSON` | YouTube OAuth credentials path | Optional (upload skipped if missing) |
| `IDEA_COUNT` | Number of ideas to generate | No (default 5) |
| `MAX_RETRIES` | Retries per API call | No (default 3) |
| `SCHEDULER_INTERVAL_HOURS` | Worker run interval (hours) | No (default 6) |
| `RUN_ONCE` | Set to `1` to run pipeline once and exit | No |
| `DASHBOARD_HOST` / `DASHBOARD_PORT` | Dashboard bind | No (0.0.0.0:8000) |

See `.env.example` for a full template.

---

## Deployment (Render.com)

1. **Connect** the repo to Render.
2. **Apply** `render.yaml` (Blueprint):
   - **Web service** — dashboard (Docker, port 8000).
   - **Background worker** — runs `python -m neuroreel.scheduler` on an interval (e.g. every 6 hours).
3. **Secrets** — Add env vars in Render dashboard (same as `.env`).
4. **FFmpeg** — Included in the Docker image.

Cron alternative: use Render Cron to run `python -m neuroreel.main` on a schedule instead of the long-lived worker.

---

## Video engine (FFmpeg)

- **Ken Burns**: zoompan on each image.
- **Transitions**: xfade between segments.
- **Audio**: voiceover + background music (music at lower volume).
- **Subtitles**: SRT burned with force_style.
- **Output**: H.264, 1080×1920, under 60 seconds.

Commands are built in `video_engine.py`; no manual FFmpeg steps.

---

## Dashboard

- **Tech**: FastAPI + single-page HTML (Tailwind CSS), dark theme.
- **Shows**: Latest run (title, status, render time), recent runs list, pipeline logs, download link for final MP4.
- **Optional** for generation: pipeline runs without the dashboard; dashboard is for monitoring and download.

---

## Example output (placeholder)

<!-- TODO: Add screenshot of dashboard and/or sample video frame -->
*Screenshot: Dashboard with latest run and download button.*

---

## License

MIT.
