# Achilles Song — Progress

> Claude: read this first. Update **Current status** and add a **Log** entry at the end of each session.

## Current status
- **Date started:** 2026-11-30
- **Week:** 1 of 24
- **Phase:** 1 (Local LLM engine). Phase 0 done 2026-11-30
- **Repo:** https://github.com/Lahar240603/achilles-song (public)
- **Next session goal:** Lahar: study the forward pass (basics page + llama2.c `run.c`). Then design the `LLMClient` interface together (Lahar drives). Claude may prep Q4 vs Q8 and the sweep script in parallel
- **Blockers:** none
- **Hours this week:** ~4 / 15

---

## Phase checklist

### Phase 0 — Environment
- [x] Xcode CLT, Homebrew, Python 3.12, CMake, Git
- [x] `brew install llama.cpp whisper-cpp postgresql@17`
- [x] Repo created with the roadmap structure, `.venv`, pre-commit
- [x] Pushed to GitHub

### Phase 1 — Local LLM engine (Weeks 1–3)
- [x] Qwen 3B/4B Q4 running in `llama-server`
- [x] Same model running in `mlx-lm`
- [ ] `LLMClient` interface with llama.cpp + MLX backends
- [ ] Token streaming
- [ ] Benchmark script (TTFT, tok/s, peak memory) — llama-server streaming version done; sweep over model/quant/ctx still to do
- [ ] `benchmarks/llm_baseline.md` written — started (llama-server section)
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
| 2026-11-30 | llama.cpp b12774 (llama-bench) | Qwen3-4B | Q4_K_M | 512 | — | pp512: 1283, tg128: 45.8 | — | Metal, 3 reps; free mem 49% → 38% |
| 2026-11-30 | llama.cpp b12774 (llama-completion) | Qwen3-4B | Q4_K_M | 4096 | 205 (15-tok prompt, excl. 279 ms load) | 45.8 decode | 3.27 RSS | RSS includes mmapped weights; no chat template, so output rambles |
| 2026-12-01 | llama-server b12774, streaming, thinking off | Qwen3-4B | Q4_K_M | 4096 | 86 (33 tok) · 533 (577 tok) · 2197 (2273 tok) | 43.4 → 38.6 as ctx grows | 3.47 RSS | Prefill ~1.1k tok/s; see benchmarks/llm_baseline.md |
| 2026-12-01 | llama-server, prefix cache warm | Qwen3-4B | Q4_K_M | 4096 | 28 (2273 tok, 2272 cached) | 40.2 | — | vs 2158 ms cold |
| 2026-12-01 | llama-server, thinking ON | Qwen3-4B | Q4_K_M | 4096 | first visible token 7022 | 42.5 | — | 250–420 hidden reasoning tokens first |
| 2026-12-03 | mlx_lm.server 0.32.2, streaming, thinking off | Qwen3-4B | MLX 4-bit (g64) | — | 108 (30 tok) · 404 (577 tok) · 1633 (2272 tok) | 45.7 → 38.8 | 3.18 MLX peak; 5.9 phys_footprint | Prefill ~30% faster than llama.cpp, decode tied; warm prefix cache 87–194 ms vs 28 |

| Date | Pipeline version | STT (ms) | First audio (ms) | End-to-end (ms) | Underruns | Notes |
|---|---|---|---|---|---|---|
| | 2026-11-30 | whisper-cli base.en only | 152 total (3.2 s clip) | — | — | — | Metal; transcript exact; RSS 0.42 GB |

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
| 2026-12-01 | Qwen3 thinking mode OFF on the voice path (`enable_thinking: false`) | Thinking pushed first visible token from 86 ms to ~7 s |
| 2026-12-01 | Keep prompt prefix stable across turns (Phase 5 design constraint) | Prefix cache cut a 2.3k-token TTFT from 2158 ms to 28 ms |
| 2026-12-03 | llama.cpp stays the default backend; MLX kept as second backend | Decode tied; llama.cpp's prefix cache is far better for multi-turn; MLX memory grows unless capped |
| 2026-12-03 | Measure MLX memory with `phys_footprint`, llama.cpp with RSS | llama.cpp mmaps weights (in RSS, not footprint); MLX uses GPU buffers (in footprint, not RSS) |
| 2026-12-03 | Learning split: Claude preps setup/measurement work at most one step ahead; Lahar drives LLMClient design and all C++ | Repo must be defensible in interviews |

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
**Then (same day, after Lahar logged in to gh):** First commit, pushed public repo `achilles-song`. Downloaded Qwen3-4B Q4_K_M (2.3 GB, official Qwen/Qwen3-4B-GGUF; there's no official 2507-Instruct GGUF) and Whisper ggml-base.en (141 MB). llama-bench: prefill 1283 tok/s, decode 45.8 tok/s. whisper-cli transcribed a 3.2 s `say` clip exactly in 152 ms. Phase 0 done.
**Learned:** Decode 45.8 tok/s × 2.32 GiB weights ≈ 114 GB/s effective, near the M5's memory bandwidth: decode streams every weight once per token. Prefill is ~28× faster per token because it batches tokens into matrix-matrix work (compute-bound).
**Next:** `llama-server` with chat template; Phase 1 reading.

### 2026-12-01 — Week 1 — ~2 hrs
**Did:** Started Phase 1. Ran `llama-server` (Qwen3-4B Q4_K_M, `-c 4096 -np 1 --jinja -fa on --metrics`) and checked a non-streamed chat request. Wrote `benchmarks/llm_stream_bench.py` (stdlib-only SSE client: TTFT, first visible token, decode tok/s, inter-token gaps, server `timings`, peak RSS). Results in `benchmarks/llm_baseline.md`: TTFT 86 / 533 / 2197 ms for 33 / 577 / 2273-token prompts; decode 43.4 → 38.6 tok/s; thinking on → ~7 s to first visible token; warm prefix cache → 28 ms; peak RSS 3.47 GiB.
**Learned:** TTFT ≈ prefill, linear in uncached prompt tokens (~1.1k tok/s). Decode slowdown with context matches the KV-cache bandwidth math (144 KiB/token → +13.5% bytes per step at 2.3k tokens → predicted 38.2, measured 38.6). Default Qwen3 chat template thinks first; the server splits it into `reasoning_content`. Bug of the day: naming a field `_stop` on a `threading.Thread` subclass shadows `Thread._stop()` and crashes `join()`.
**Next:** `mlx-lm` on Qwen3-4B (4-bit) with the same benchmark; then `LLMClient`.

### 2026-12-02 → 12-03 — Week 1 — ~3 hrs (study)
**Did:** Concept sessions in the project thread: prefill vs decode, attention and KV cache (visual walkthrough), IEEE-754 floats, hex. Basics page for the forward pass: https://claude.ai/artifact/KdfU4J1X4qa6pVBJ3miUVe
**Next:** llama2.c `run.c` `forward()`.

### 2026-12-03 — Week 1 — MLX benchmark (Claude, in parallel with study)
**Did:** Installed mlx-lm 0.32.2, downloaded `mlx-community/Qwen3-4B-4bit` to `models/mlx/`. Ran the same streaming benchmark against `mlx_lm.server` (script now reads MLX's `reasoning` field and takes `--tag`). Compared memory with `ps` RSS, `footprint`, and `mx.get_peak_memory`.
**Learned:** Decode tied (memory-bound). MLX prefill ~30% faster (compute-bound, better kernels). llama.cpp prefix cache 28 ms vs MLX 87–194 ms. RSS vs phys_footprint disagree because of mmap vs GPU buffers. Write-up in `benchmarks/llm_baseline.md`.
**Next:** `LLMClient` design (Lahar), Q4 vs Q8.
