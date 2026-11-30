# Achilles Song

A local-first, real-time voice AI assistant for Apple Silicon (speech in → local LLM → speech out),
inspired by [Athena](https://github.com/igorbarshteyn/athena).

**Status:** Phase 0 (environment). See `roadmap.md` for the plan and `progress.md` for status.

## Setup (macOS, Apple Silicon)

```bash
brew install python@3.12 cmake llama.cpp whisper-cpp postgresql@17
python3.12 -m venv .venv && source .venv/bin/activate
pip install pre-commit && pre-commit install
```

Model files (GGUF, Whisper `.bin`) go in `models/`, which is git-ignored.
