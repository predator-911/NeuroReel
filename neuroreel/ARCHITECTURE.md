# NeuroReel AI — Architecture

## Overview

Layered structure for robustness and clear separation of concerns:

```
  ┌─────────────────────────────────────────────────────────────────┐
  │  Entrypoints: main.py, scheduler.py, dashboard/app.py             │
  └─────────────────────────────────────────────────────────────────┘
                                    │
  ┌─────────────────────────────────────────────────────────────────┐
  │  Services: pipeline (orchestration), run_store (persistence)     │
  └─────────────────────────────────────────────────────────────────┘
                                    │
  ┌─────────────────────────────────────────────────────────────────┐
  │  Engines: idea, scoring, script, scene, image, voice, music,     │
  │           video, subtitle, youtube (adapters to external APIs)   │
  └─────────────────────────────────────────────────────────────────┘
                                    │
  ┌─────────────────────────────────────────────────────────────────┐
  │  Core: config (Settings), logging (run context), retry           │
  │  Domain: models (VideoIdea, Script, Scene, RunRecord)            │
  │  Exceptions: NeuroReelError, PipelineError, RecoverableError      │
  └─────────────────────────────────────────────────────────────────┘
```

## Directory layout

| Path | Responsibility |
|------|----------------|
| `core/` | Config (validated Settings), logging (with run_id context), retry with backoff |
| `domain/` | Data models only; no I/O |
| `exceptions.py` | Exception hierarchy for error handling and monitoring |
| `services/` | Pipeline orchestration; run persistence (RunStore) |
| `api/` | FastAPI app, routes, schemas; health and version |
| `dashboard/` | UI entrypoint; templates and static (thin wrapper over api) |
| `*_engine.py` | Adapters: LLM, TTS, image, music, video, YouTube |
| `config.py` | Facade over `core.config` for backward compatibility |
| `utils/` | Facade over core logging/retry; path and filename helpers |

## Data flow

1. **Pipeline** (`services/pipeline.py`): Sets run_id in logging context, runs steps in order, persists `RunRecord` via `RunStore`, cleans temp dirs. Raises `PipelineError` on failure.
2. **RunStore** (`services/run_store.py`): Single read/write for `runs.json`; defensive against read-only or full disk.
3. **Config**: Loaded once (`get_settings()`); no side effects at import except optional `ensure_output_dirs()` in facade.
4. **Logging**: All loggers under `neuroreel`; optional run_id in every line when set by pipeline.

## Error handling

- **PipelineError**: Step failed; run marked Failed; re-raised after persist and cleanup.
- **RecoverableError**: Transient; callers may retry (e.g. adapters).
- **ConfigurationError**: Invalid or missing config.

## Deployment

- **Docker**: Non-root user `app`, HEALTHCHECK on `/health`, single stage.
- **Render**: Web service (dashboard) and worker (scheduler); attach same disk at `mountPath: /app/neuroreel/output` so dashboard sees worker runs.
