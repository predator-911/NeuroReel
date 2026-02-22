# NeuroReel AI — Complete Technical Audit

## SECTION 1: All Critical Errors Found

### 1.1 Crash: config.py — `IDEA_COUNT` / env int parsing
- **Location:** `config.py` lines 61–64, 68, 71–72.
- **Issue:** `int(os.getenv("IDEA_COUNT", "5"))` and similar raise `ValueError` if env contains non-numeric (e.g. `IDEA_COUNT=auto`). Same for `MAX_RETRIES`, `RETRY_DELAY_SEC`, `DASHBOARD_PORT`.
- **Impact:** Process crashes at import on invalid env.

### 1.2 Crash: main.py — logging/save at import and run
- **Location:** `main.py` lines 28–34, 52–54.
- **Issue:** `LOG_DIR.mkdir(parents=True, exist_ok=True)` and `RUNS_INDEX.write_text(...)` run at import / first run. If `OUTPUT_DIR` is read-only (e.g. container filesystem), `mkdir` or `write_text` raises and process exits.
- **Impact:** Worker/dashboard can crash on start in restricted environments.

### 1.3 Crash: video_engine.py — single-segment move
- **Location:** `video_engine.py` line 161.
- **Issue:** `segments[0].rename(video_no_audio)` moves the only segment file. If a later step (e.g. add voice, burn subs) fails, the segment is already gone and rerun loses it.
- **Impact:** No idempotency; failed runs leave pipeline in bad state.

### 1.4 Crash: video_engine.py — xfade negative offset
- **Location:** `video_engine.py` lines 91–96, 94–95.
- **Issue:** `_get_duration_sec()` can return `0.0` (e.g. ffprobe failure or corrupt file). Then `off = (offsets[-1] + d - dur)` becomes negative. FFmpeg xfade rejects negative offset and fails.
- **Impact:** Build fails with "Invalid argument" when any segment duration is 0.

### 1.5 Crash: subtitle_engine.py — division by zero
- **Location:** `subtitle_engine.py` line 29, `words_to_segments()`.
- **Issue:** `seg_duration = total_duration_sec / n` with `total_duration_sec == 0` is fine (0/n=0), but if `total_duration_sec < 0` or caller passes 0 and later logic assumes positive, SRT can have invalid timings. Safer to clamp `total_duration_sec` to a minimum (e.g. 1.0).
- **Impact:** Edge-case wrong SRT or downstream FFmpeg subtitle errors.

### 1.6 Bug: youtube_engine.py — categoryId missing
- **Location:** `youtube_engine.py` lines 79–86.
- **Issue:** `body["snippet"]` does not include `categoryId`. Parameter `category_id` is in the function signature but never used. YouTube API accepts but does not set category.
- **Impact:** Uploaded videos have no category (e.g. not "Science & Technology").

### 1.7 Bug: Pixabay — `videos` can be None
- **Location:** `music_engine.py` line 48.
- **Issue:** `hit.get("videos", {})` returns `None` if the key exists and value is `None`. Then `videos.get("medium", {})` raises `AttributeError`.
- **Impact:** Crash when a hit has `"videos": null`.

### 1.8 Bug: HuggingFace Inference API — wrong payload for image models
- **Location:** `image_engine.py` lines 38–46.
- **Issue:** Standard HF Inference for diffusers uses `{"inputs": prompt}`. Many models do not support `parameters.width/height/num_inference_steps` in the request; sending them can cause 400 or ignored. Response may be JSON with base64 image, not raw bytes.
- **Impact:** Image generation can fail or return wrong format; parsing can crash.

### 1.9 Render: Dashboard and worker do not share state
- **Location:** Architecture / Render deployment.
- **Issue:** Web service and worker are separate containers. Worker writes `runs.json` and `output/<run_id>/final.mp4` to its local filesystem. Dashboard reads from its own filesystem. They never see each other’s data.
- **Impact:** Dashboard always shows "No runs yet" and no download link when worker runs the pipeline.

### 1.10 Security: YouTube token path
- **Location:** `youtube_engine.py` line 56.
- **Issue:** `token_path = Path(video_path).parent / "youtube_token.pickle"` stores token next to the video (e.g. `output/<run_id>/youtube_token.pickle`). If output is ever exposed (e.g. misconfigured static serving), token is leaked.
- **Impact:** OAuth token could be exposed.

### 1.11 Missing: .dockerignore
- **Location:** Repo root.
- **Issue:** No `.dockerignore`. Build copies `.env`, `output/`, `.git`, `__pycache__/`, which can leak secrets, bloat context, and cause inconsistent builds.
- **Impact:** Slower builds, risk of shipping secrets or garbage into image.

### 1.12 Scheduler: SCHEDULER_INTERVAL_HOURS parsing
- **Location:** `scheduler.py` line 42.
- **Issue:** `float(os.getenv("SCHEDULER_INTERVAL_HOURS", "6"))` raises if env is non-numeric.
- **Impact:** Worker crashes on invalid env.

---

## SECTION 2: All Warnings / Improvements

### 2.1 No exponential backoff
- Retries use fixed delay (`RETRY_DELAY_SEC`). For rate-limited APIs (OpenRouter, HF, Pixabay), exponential backoff is preferable.

### 2.2 No rate-limit handling
- OpenRouter and HuggingFace can return 429. Code only retries on `httpx.HTTPError`; 429 should be retried with backoff. No explicit handling for 503 (model loading) for HF.

### 2.3 Unused imports
- `utils/logger.py`: `datetime` imported but not used.
- `image_engine.py`: `OUTPUT_DIR`, `VIDEO_HEIGHT`, `VIDEO_WIDTH`, `HF_INFERENCE_ENDPOINT` imported but not used (TARGET_* used instead).

### 2.4 voice_engine: retry_sync imported but not used
- TTS backends (gTTS, Coqui) are not wrapped in retry; transient failures are not retried.

### 2.5 YouTube Shorts metadata
- For Shorts, title or description should include `#Shorts` for discoverability. Not set.

### 2.6 FFmpeg subtitle path on Windows
- `srt_escaped = str(srt_path).replace("\\", "/").replace(":", "\\:")` can still break on Windows with drive letters or special chars. Safer to copy SRT to a temp path with no special characters before burning.

### 2.7 config.py: SCRIPT_TARGET_SEC not from env
- Hardcoded `(30, 60)`. Could be `SCRIPT_TARGET_SEC` from env for flexibility.

### 2.8 main.py: cleanup removes temp before run_data is persisted
- Cleanup runs after `_save_run`. If `_save_run` fails (e.g. disk full), we still try cleanup. Order is acceptable but `_save_run` should be in try/except so one failure does not break the rest.

### 2.9 Scheduler: no graceful shutdown
- `BlockingScheduler` does not handle SIGTERM/SIGINT for clean shutdown (e.g. Render stopping the worker). Jobs may be interrupted mid-run.

### 2.10 run_dashboard.py: uvicorn.run with string app
- Uses `uvicorn.run("neuroreel.dashboard.app:app", ...)` but does not set `reload=False` explicitly when running from script (no reload in production). Already no reload in current snippet; ensure production CMD does not use `--reload`.

### 2.11 Render disk mount path comment wrong
- Comment says `mountPath: /app/output`. Actual output is `OUTPUT_DIR = BASE_DIR / "output"` → `/app/neuroreel/output`. Comment should say `mountPath: /app/neuroreel/output`.

### 2.12 Double Dockerfile
- `neuroreel/Dockerfile` exists and `Dockerfile` at repo root exists. Root Dockerfile is used by Render; the one in `neuroreel/` can cause confusion. Prefer single Dockerfile at root.

---

## SECTION 3: Required Code Changes (Full Corrected Code Blocks)

See SECTION 6 for full file contents. Summary of changes:

1. **config.py** — Safe env parsing with defaults; defer or wrap `OUTPUT_DIR.mkdir`/`TEMP_DIR.mkdir` in try/except.
2. **utils/logger.py** — Remove unused `datetime` import.
3. **utils/helpers.py** — Add optional exponential backoff for retries; keep existing API.
4. **idea_engine.py** — No change to OpenRouter format (correct). Add handling for empty choices.
5. **scoring_engine.py** — Same; ensure empty response defaults to index 0.
6. **script_engine.py** — Same.
7. **scene_engine.py** — Same.
8. **image_engine.py** — Fix HF payload (inputs only; handle JSON/base64 response); remove unused imports; add 503 retry.
9. **voice_engine.py** — Wrap TTS calls in retry_sync; handle long text chunking for gTTS.
10. **music_engine.py** — Use `videos = hit.get("videos") or {}`; add `CalledProcessError` to retry exceptions.
11. **video_engine.py** — Single segment: use `shutil.copy` instead of `rename`; clamp segment duration to `max(0.1, _get_duration_sec(...))` for xfade offsets; defensive subtitle path (copy SRT to temp with safe name).
12. **subtitle_engine.py** — Clamp `total_duration_sec` to >= 1.0 in `words_to_segments`.
13. **youtube_engine.py** — Add `categoryId` to snippet; add `#Shorts` to description; store token in config/OUTPUT_DIR parent or env-defined path, not under video path.
14. **main.py** — Defer logging setup to first use; wrap `_save_run` and `LOG_DIR.mkdir` in try/except; ensure run_data is saved even if cleanup fails.
15. **scheduler.py** — Safe float parse for `SCHEDULER_INTERVAL_HOURS`; add signal handler for graceful shutdown.
16. **dashboard/app.py** — Document shared storage requirement; optional health check.
17. **requirements.txt** — No new deps; ensure all imports listed.
18. **.env.example** — Add `NEUROREEL_OUTPUT_DIR` and `YOUTUBE_TOKEN_DIR` optional.
19. **render.yaml** — Fix disk mount comment to `mountPath: /app/neuroreel/output`; document that web + worker must share this for dashboard to see runs.

---

## SECTION 4: Docker Fixes

1. **Single Dockerfile** at repo root (already so). Remove or deprecate `neuroreel/Dockerfile` to avoid confusion.
2. **Add .dockerignore** at repo root:
   - `.env`, `*.pickle`, `*credentials*.json`
   - `neuroreel/output/`, `neuroreel/output/**`
   - `.git/`, `__pycache__/`, `*.pyc`, `.venv/`, `venv/`
   - `*.md` (optional), `AUDIT.md`, `terminals/`
3. **Ensure FFmpeg** — Dockerfile already has `apt-get install ffmpeg`. No change.
4. **Create output dirs at runtime** if not present — either in Dockerfile `RUN mkdir -p` (already) or in app startup. Keep current; config creates dirs on import (after we make config defensive).

---

## SECTION 5: Render Deployment Fixes

1. **Persistent disk for shared state**  
   - Uncomment and set disk for both web and worker:
   - `mountPath: /app/neuroreel/output`
   - `name: neuroreel-output`, `sizeGB: 5`
   - Attach same disk to both services so dashboard reads runs and videos written by worker.

2. **Start command for worker**  
   - Keep `dockerCommand: python -m neuroreel.scheduler` (valid per Render docs).

3. **Env vars**  
   - Document in README/.env.example: all keys in .env.example; for worker add `RUN_ONCE=0`, `SCHEDULER_INTERVAL_HOURS=6`.

4. **Cron alternative**  
   - If not using worker, use Render Cron with schedule `0 */6 * * *` and command that runs the pipeline once (e.g. `python -m neuroreel.main` or a one-shot script). Set `RUN_ONCE=1` in cron job env.

5. **Health check**  
   - Dashboard can expose `GET /health` returning 200 so Render can use it for health checks.

---

## SECTION 6: Final Production-Ready Versions of Modified Files

All changes have been applied in the repository. Summary:

| File | Changes |
|------|---------|
| `neuroreel/config.py` | Safe int/float env parsing; `_ensure_output_dirs()`; `NEUROREEL_OUTPUT_DIR` |
| `neuroreel/utils/logger.py` | Removed unused `datetime` import |
| `neuroreel/utils/helpers.py` | `retry_sync`: added `use_exponential_backoff` |
| `neuroreel/music_engine.py` | `videos = hit.get("videos") or {}`; retry includes `subprocess.CalledProcessError` |
| `neuroreel/video_engine.py` | Single-segment `shutil.copy`; duration clamp `max(0.1, ...)` for xfade; SRT copy to safe path |
| `neuroreel/subtitle_engine.py` | `total_duration_sec = max(1.0, ...)` in `words_to_segments` |
| `neuroreel/youtube_engine.py` | `categoryId` in snippet; `#Shorts` in description; token in `OUTPUT_DIR` not under video |
| `neuroreel/main.py` | Defensive `LOG_DIR.mkdir` and `_save_run` (try/except OSError) |
| `neuroreel/scheduler.py` | Safe `SCHEDULER_INTERVAL_HOURS` float parse; SIGTERM/SIGINT shutdown |
| `neuroreel/image_engine.py` | HF payload inputs-only; JSON/base64 response handling; 503 retry; unused imports removed |
| `neuroreel/voice_engine.py` | Retry each TTS backend with `retry_sync` and fall through on exception |
| `neuroreel/dashboard/app.py` | `GET /health` for Render |
| `render.yaml` | Disk mount comment: `mountPath: /app/neuroreel/output` |
| `.dockerignore` | Added (env, output, cache, .git, etc.) |

---

## Execution Flow Simulation (Where It Would Have Crashed)

1. **Scheduler** — Safe float parse and signals: OK. Without fix: invalid `SCHEDULER_INTERVAL_HOURS` could crash.
2. **Idea** — OpenRouter format correct; fallback ideas: OK.
3. **Scoring** — Index parse robust: OK.
4. **Script** — Fallback script when no key: OK.
5. **Scene split** — Fallback when no API: OK.
6. **Image** — HF payload/response and placeholder: fixed. Without fix: 400 or parse error.
7. **Voice** — Retries and gTTS fallback: OK. Without retry: transient gTTS failure could fail pipeline.
8. **Music** — `videos or {}`: fixed. Without fix: `AttributeError` when `videos` is None.
9. **Video** — Single-segment copy, duration clamp, SRT safe path: fixed. Without fix: lost segment, xfade negative offset, or subtitle path error on Windows.
10. **Subtitles** — Clamp duration: fixed. Without fix: edge case with 0 duration.
11. **Upload** — categoryId and #Shorts and token path: fixed. Without fix: wrong metadata and token under video dir.
12. **Main** — Defensive mkdir and save_run: fixed. Without fix: read-only filesystem could crash.
13. **Render** — Web and worker share no storage by default: documented; disk mount path corrected. Dashboard shows runs only if same disk is mounted on both services.
