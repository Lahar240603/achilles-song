# Achilles Song — Progress

> Claude: read this first. Update **Current status** and add a **Log** entry at the end of each session.

## Current status
- **Date started:** 2026-11-30
- **Week:** 1 of 24
- **Phase:** 0 (Environment), nearly done: only the first commit + GitHub push remain
- **Next session goal:** Push repo; download Qwen 4B Q4_K_M + Whisper base.en; run `llama-cli`, note tok/s; start Phase 1
- **Blockers:** GitHub login (`gh auth login`) and git name/email need to be set by Lahar
- **Hours this week:** ~1 / 15

---

## Phase checklist

### Phase 0 — Environment
- [x] Xcode CLT, Homebrew, Python 3.12, CMake, Git
- [x] `brew install llama.cpp whisper-cpp postgresql@17`
- [x] Repo created with the roadmap structure, `.venv`, pre-commit
- [ ] Pushed to GitHub

### Phase 1 — Local LLM engine (Weeks 1–3)
- [ ] Qwen 3B/4B Q4 running in `llama-server`
- [ ] Same model running in `mlx-lm`
- [ ] `LLMClient` interface with llama.cpp + MLX backends
- [ ] Token streaming
- [ ] Benchmark script (TTFT, tok/s, peak memory)
- [ ] `benchmarks/llm_baseline.md` written
- [ ] Can explain prefill vs decode, KV cache, quantization

### Phase 2 — Speech pipeline (Weeks 4–5)
- [ ] Mic capture + Silero VAD
- [ ] Whisper.cpp STT
- [ ] Kokoro TTS + playback
- [ ] Unstreamed spoken loop working
- [ ] Latency baseline recorded

### Phase 3 — Streaming & concurrency ★ (Weeks 6–9)
- [ ] C++ SPSC ring buffer + tests
- [ ] C++ bounded MPMC queue with close/cancel + tests
- [ ] TSan clean; micro-benchmarks vs Python queues
- [ ] pybind11 bindings
- [ ] LLM → chunker → TTS → playback streaming
- [ ] Backpressure
- [ ] Barge-in / cancellation
- [ ] **Milestone A:** MVP demo video + README

### Phase 4 — Backend & API (Weeks 10–11)
- [ ] REST endpoints + SSE
- [ ] `WS /voice`
- [ ] Auth, validation, rate limiting
- [ ] Minimal web UI
- [ ] CI (lint + tests)

### Phase 5 — Memory & SQL (Weeks 12–13)
- [ ] Schema + Alembic migrations
- [ ] Message persistence + session recovery
- [ ] Summarization + memory extraction
- [ ] Token-budgeted context manager

### Phase 6 — RAG (Weeks 14–15)
- [ ] Ingestion → chunking → embeddings → pgvector
- [ ] Retrieval with metadata filters
- [ ] Hybrid search / reranking (optional)
- [ ] Eval set + `benchmarks/rag_eval.md`

### Phase 7 — Agents (Weeks 16–17)
- [ ] Hand-written function-calling loop
- [ ] LangChain agent
- [ ] Tools: calculator, weather, doc search, read-only SQL
- [ ] Guardrails + tool-accuracy measurement
- [ ] **Milestone B:** updated demo + resume bullets

### Phase 8 — Docker & AWS (Weeks 18–19)
- [ ] Dockerfiles + Compose with health checks
- [ ] AWS billing alarm set
- [ ] EC2 + S3 + IAM + CloudWatch
- [ ] Backend deployed

### Phase 9 — Performance (Weeks 20–21)
- [ ] Prometheus metrics + Grafana
- [ ] All experiments run
- [ ] `benchmarks/REPORT.md`

### Phase 10 — Polish (Week 22)
- [ ] Test suite complete
- [ ] README, DESIGN.md, demo video
- [ ] Resume updated

---

## Benchmarks (fill in as you measure)

| Date | Runtime | Model | Quant | Ctx | TTFT (ms) | Tok/s | Peak mem (GB) | Notes |
|---|---|---|---|---|---|---|---|---|
| | | | | | | | | |

| Date | Pipeline version | STT (ms) | First audio (ms) | End-to-end (ms) | Underruns | Notes |
|---|---|---|---|---|---|---|
| | | | | | | |

---

## Decisions log

| Date | Decision | Why |
|---|---|---|
| 2026-11-29 | Qwen 3B–4B Q4 as default model | 16 GB RAM shared with STT/TTS/DB |
| 2026-11-29 | Postgres native via Homebrew during dev | Docker Desktop VM uses too much memory |
| 2026-11-29 | AWS only; inference stays local | Cost and focus |
| 2026-11-29 | 24-week plan (22 + 2 buffer) | 15 hrs/week |
| 2026-11-30 | Local folder stays `Achilles' Song`; GitHub repo is `achilles-song` | Avoid quoting/URL issues from the space and apostrophe |
| 2026-11-30 | Postgres installed, not running as a service | Not needed until Phase 5; saves RAM |

---

## Open questions
- Python proficiency level? C++ proficiency level? (affects how much is explained vs reviewed)
- ~~Exact Mac chip?~~ **Apple M5**, 16 GB, macOS 26.4.1 (confirmed 2026-11-30)

---

## Log

<!-- Template:
### YYYY-MM-DD — Week N — X hrs
**Did:**
**Learned:**
**Stuck on:**
**Next:**
-->

### 2026-11-30 — Week 1 — ~1 hr
**Did:** Found CLT, Homebrew 5.0, Git 2.52, CMake already installed. Installed python@3.12 (3.12.16), llama.cpp (1.1.0, build 12774), whisper-cpp, postgresql@17 (17.12, not started), gh. Created §6 folder layout, `.venv` (3.12), `.gitignore`, `pyproject.toml` (ruff), `.clang-format`, `.pre-commit-config.yaml` (ruff-check, ruff-format, clang-format, hygiene hooks); `pre-commit run --all-files` passes. Wrote `docs/SETUP.md`. `git init -b main`, all files staged.
**Learned:** System `python3` is Apple's 3.9; always use `python3.12` / the venv. `postgresql@17` is keg-only (psql not on PATH).
**Stuck on:** No git identity or GitHub auth on this Mac yet, so no commit/push.
**Next:** `gh auth login`, set git name/email, first commit, create + push `achilles-song`. Then download Qwen 4B Q4_K_M and run `llama-cli` / `llama-bench`.
