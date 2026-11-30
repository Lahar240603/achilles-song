# Achilles Song — Roadmap

A local-first, real-time voice AI assistant inspired by [Athena](https://github.com/igorbarshteyn/athena), rebuilt for Apple Silicon.
Flagship portfolio project for a move into GenAI Engineering.

**Source of truth for scope.** Progress lives in `progress.md`.

---

## 1. Parameters

| | |
|---|---|
| Hardware | MacBook, Apple Silicon, **16 GB unified memory** |
| Time | **~15 hrs/week** (about 4–5 sessions of 3 hrs) |
| Duration | **22 weeks of work + 2 buffer weeks = ~6 months** |
| Primary goal | Get hired as a GenAI Engineer |
| Differentiator | C++ / concurrency / performance depth |
| Cloud | AWS only |

### What the project has to show
1. **GenAI application skills:** RAG, agents, memory, prompt design.
2. **Inference understanding:** quantization, KV cache, TTFT, tokens/s, MLX vs llama.cpp.
3. **Systems engineering:** streaming pipelines, bounded queues, cancellation, latency numbers.

---

## 2. Memory budget (16 GB)

Rough planning numbers. Measure your own and update.

| Component | Approx. RAM |
|---|---|
| macOS + browser + IDE | 5–6 GB |
| LLM: Qwen 3B–4B @ Q4 (weights + modest KV cache) | 2.5–3.5 GB |
| Whisper.cpp (base/small) | 0.3–1 GB |
| Kokoro / Piper TTS | 0.3–0.8 GB |
| PostgreSQL + pgvector | 0.3–0.5 GB |
| Python services | 0.5–1 GB |
| **Headroom** | **~3 GB** |

Rules:
- **Default LLM is Qwen 3B–4B instruct at Q4.** 7B Q4 (~4.5–5 GB) is only for benchmarks, not for the full pipeline.
- Keep context windows modest (4k–8k). The KV cache grows with context.
- Run Postgres **natively (Homebrew)** during development. Docker Desktop's VM takes several GB, so use Docker only in Phase 8.
- Close Chrome tabs during benchmarks. Record `memory_pressure` with every result.

---

## 3. Stack (decided)

| Layer | Choice | Notes |
|---|---|---|
| LLM runtime | llama.cpp **and** MLX | Build both for comparison |
| LLM | Qwen 3B/4B instruct (Q4) | 7B only for benchmarks |
| STT | Whisper.cpp | base.en first, then small.en |
| VAD | Silero VAD | |
| TTS | Kokoro (or Piper) | Orpheus is a stretch goal; likely too heavy at 16 GB |
| Audio I/O | sounddevice | |
| Systems code | C++17/20 + pybind11 | Ring buffer, bounded queue, benchmarks |
| Backend | FastAPI, async | REST + WebSockets + SSE |
| Database | PostgreSQL + pgvector | |
| RAG | LlamaIndex | |
| Agents | LangChain (plus one hand-written loop) | |
| Containers | Docker Compose | Phase 8 |
| Cloud | AWS: EC2, S3, IAM, CloudWatch | Backend in the cloud; inference stays local |
| Observability | Prometheus + Grafana | |
| CI | GitHub Actions | From Phase 4 on |

---

## 4. Phases

Each phase ends with a **working deliverable** and a **definition of done**. Hour figures are estimates at 15 hrs/week.

### Phase 0 — Environment (Week 1, first ~4 hrs)
- Xcode CLT, Homebrew, Python 3.12, CMake, Git, `brew install llama.cpp whisper-cpp postgresql@17`
- Repo `achilles-song/` with the structure in §6, `.venv`, pre-commit (ruff, clang-format)
- **Done when:** `llama-cli` and `whisper-cli` run, and the repo is pushed to GitHub.

### Phase 1 — Local LLM engine (Weeks 1–3, ~40 hrs)
**Learn:** tokenization, attention, KV cache, prefill vs decode, quantization (Q4_K_M vs Q8_0), sampling, why decode is limited by memory bandwidth.
**Build:**
- Run Qwen 3B/4B with `llama-server` (OpenAI-compatible API)
- Same model family with `mlx-lm`
- A Python `LLMClient` interface with two backends (llama.cpp, MLX) and token streaming
- A benchmark script: TTFT, tokens/s, peak memory across model size × quantization × context length
**Done when:** you can explain what happens between sending a prompt and getting the first token, and `benchmarks/llm_baseline.md` has real numbers.

### Phase 2 — Speech pipeline (Weeks 4–5, ~30 hrs)
**Build:**
- Mic capture at 16 kHz mono → Silero VAD → end-of-utterance detection
- Whisper.cpp transcription (start with the CLI, then bindings or server)
- Kokoro TTS → playback
- An end-to-end loop that isn't streamed yet: speak → transcribe → LLM → speak
**Measure:** STT latency, TTS time-to-first-audio, total turn latency.
**Done when:** you can hold a (slow) spoken conversation with it.

### Phase 3 — Streaming & concurrency ★ (Weeks 6–9, ~60 hrs)
*The differentiator, so it gets the most time.*
**C++ (exposed to Python with pybind11):**
- Lock-free SPSC ring buffer for audio frames
- Bounded MPMC blocking queue with `close()` and cancellation
- Stress tests: multiple producers and consumers, shutdown during load, ThreadSanitizer clean
- Micro-benchmarks against Python `queue.Queue` / `asyncio.Queue`
**Pipeline:**
- LLM tokens stream to a sentence/clause chunker, then to TTS, then to a continuous playback buffer
- Backpressure: a slow TTS slows the LLM down; it never drops audio or grows memory without limit
- **Barge-in:** user speech during playback → stop playback, cancel TTS and LLM, record what was actually spoken, handle the new turn
**Done when:** time to first audio is well under the Phase 2 baseline (target < 1.5 s on your Mac), interruption works reliably, and there are no audio underruns in a 10-minute session.

> **Milestone A (end of Week 9): MVP voice assistant.** Record a 60-second demo. Polish the README. This alone is resume-worthy. **Start applying around here.**

### Phase 4 — Backend & API (Weeks 10–11, ~30 hrs)
- FastAPI: `POST /sessions`, `POST /chat`, `GET /chat/stream` (SSE), `WS /voice`, `GET /history/{id}`, `DELETE /sessions/{id}`
- Pydantic validation, structured errors, API-key auth, basic rate limiting
- WebSocket lifecycle: reconnects, client disconnect mid-stream, cancellation
- A minimal web UI (mic button + transcript)
- GitHub Actions: lint + tests
**Done when:** the voice loop works through the browser via `WS /voice`, and the API tests pass in CI.

### Phase 5 — Memory & SQL (Weeks 12–13, ~30 hrs)
- Tables: `users, sessions, messages, memories, documents, tool_executions` (Alembic migrations)
- Short-term memory (rolling window plus summarization), long-term memory (extracted facts), episodic memory (important past turns)
- A **context manager** that builds each prompt within a token budget. Never dump the full history.
**Done when:** after a restart it remembers a preference you stated in an earlier session, and prompt size stays bounded.

### Phase 6 — RAG with LlamaIndex (Weeks 14–15, ~30 hrs)
- Ingestion: PDF/markdown/code → chunking → embeddings (small local model, e.g. bge-small) → pgvector
- Retrieval: top-k, metadata filters, then hybrid search (BM25 + vector), optional reranker
- Grounded answers with source citations, spoken back
- **Evaluation:** a 30–50 question set with retrieval hit-rate and answer faithfulness, comparing chunk sizes
**Done when:** "summarize the doc I uploaded yesterday" works by voice, and `benchmarks/rag_eval.md` exists.

### Phase 7 — Agents & tools (Weeks 16–17, ~30 hrs)
- Tools: calculator, weather API, web search, document search, read-only SQL tool (whitelisted queries)
- **First, write one simple agent loop by hand** (function calling + JSON schema), then rebuild it in LangChain and compare
- Guardrails: validated inputs, no arbitrary SQL or shell, a confirmation step for sensitive actions, timeouts, error recovery
- Note: small 3–4B models are weak at tool calling, so measure tool-selection accuracy and document it
**Done when:** "what's the weather in Bengaluru tomorrow?" works by voice, and the tool-call accuracy numbers are recorded.

> **Milestone B (end of Week 17): full-featured assistant.** Update the demo video and resume bullets.

### Phase 8 — Docker & AWS (Weeks 18–19, ~30 hrs)
- Dockerfiles + Compose: backend, Postgres+pgvector, Prometheus, Grafana; health checks, volumes, `.env`
- AWS: a small EC2 instance for backend + DB, S3 for documents/audio, IAM least privilege, security groups, CloudWatch logs, secrets in SSM Parameter Store
- **Inference stays on your Mac** (or a hosted API behind the same `LLMClient` interface). Don't run GPU instances unless you have budgeted for them.
- Set an AWS **billing alarm** on day one. Stop instances when you aren't using them.
**Done when:** `docker compose up` brings up the whole stack on a clean machine, and the backend is reachable on AWS.

### Phase 9 — Performance & observability ★ (Weeks 20–21, ~30 hrs)
- Prometheus metrics: TTFT, tokens/s, STT latency, TTS first-audio, end-to-end latency, queue depth, underruns, peak memory
- Grafana dashboard
- Experiments: Q4 vs Q8 · MLX vs llama.cpp · 3B vs 4B vs 7B · sentence- vs clause-level TTS chunking · context length vs latency · C++ queue vs Python queue
- Write it up: `benchmarks/REPORT.md` with method, charts, conclusions, limits
**Done when:** every performance claim in your README links to a measurement.

### Phase 10 — Polish & release (Week 22, ~15 hrs)
- Tests: unit, integration, WebSocket disconnects, concurrent sessions, cancellation, memory persistence
- README (architecture diagram, setup, demo GIF), `DESIGN.md` (trade-offs, limitations), final demo video (2–3 min)
- Resume bullets, only for things you actually built and measured
- Optional: a blog post on the streaming/barge-in design (strong interview talking point)

### Buffer (Weeks 23–24)
For slips, illness, interview prep. If you aren't behind, spend it on stretch goals.

---

## 5. Timeline at a glance

| Weeks | Phase | Milestone |
|---|---|---|
| 1 | 0 + start 1 | Tooling runs |
| 1–3 | 1 LLM engine | LLM baseline benchmarks |
| 4–5 | 2 Speech | Slow spoken loop |
| 6–9 | 3 Streaming & concurrency ★ | **A: MVP demo, start applying** |
| 10–11 | 4 Backend & API | Browser voice client |
| 12–13 | 5 Memory & SQL | Remembers across restarts |
| 14–15 | 6 RAG | RAG eval report |
| 16–17 | 7 Agents | **B: Full assistant** |
| 18–19 | 8 Docker & AWS | Deployed backend |
| 20–21 | 9 Performance ★ | Benchmark report |
| 22 | 10 Polish | Public release |
| 23–24 | Buffer | |

---

## 6. Repository structure

```
achilles-song/
├── frontend/web/
├── backend/
│   ├── api/            # routes, websocket, auth
│   ├── audio/          # capture, vad, stt, tts, playback
│   ├── llm/            # client interface, llamacpp + mlx backends, prompts
│   ├── pipeline/       # orchestrator, chunker, barge-in, cancellation
│   ├── memory/         # context manager, summarizer, extractors
│   ├── rag/            # ingestion, retrieval, eval
│   ├── agents/         # tools, hand-rolled loop, langchain agent
│   ├── db/             # models, alembic migrations
│   └── observability/  # metrics
├── cpp/
│   ├── ring_buffer/
│   ├── bounded_queue/
│   ├── bindings/       # pybind11
│   └── tests/          # gtest + TSan
├── benchmarks/         # scripts + *.md results
├── docker/
├── tests/
├── docs/               # DESIGN.md, diagrams
└── README.md
```

---

## 7. Cut lines (if you fall behind)

Cut in this order. Never cut Phase 3 or Phase 9.
1. Orpheus / advanced TTS
2. Grafana (keep Prometheus + a script that plots results)
3. Reranker and hybrid search in RAG
4. Calendar / web-search tools (keep calculator + doc search + weather)
5. AWS deployment → keep Docker Compose and document a deployment plan

---

## 8. Interview topics this project should prepare you for

| Area | Question |
|---|---|
| Transformers | How does self-attention work? What's the cost in sequence length? |
| Inference | Why is decoding memory-bandwidth-bound? Prefill vs decode? |
| Quantization | What does Q4_K_M trade away compared with Q8? |
| KV cache | Why does it help, and how does it scale with context? |
| RAG | How do you choose chunk size? How do you evaluate retrieval? |
| Agents | How does tool calling work? How do you make it safe? |
| Speech | What does VAD do? How do you stream TTS? |
| Concurrency | How do you keep a producer from overwhelming a consumer? How do you cancel cleanly? |
| Networking | WebSockets vs SSE: when do you pick each? |
| Systems | How would you serve many concurrent conversations? |
| Cloud | How do you scale inference separately from the API? |
