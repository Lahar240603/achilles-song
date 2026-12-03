# LLM baseline — llama.cpp

Phase 1 deliverable. llama-server section written 2026-12-01; MLX comparison added 2026-12-03;
the model × quant × context sweep comes later.

## Setup

| | |
|---|---|
| Machine | Apple M5, 16 GB, macOS 26.4.1, free memory 46% at start (`memory_pressure`) |
| Runtime | llama.cpp b12774 (Homebrew 1.1.0), Metal, flash attention on |
| Model | Qwen3-4B, Q4_K_M (official `Qwen/Qwen3-4B-GGUF`, 2.32 GiB file) |
| Server | `llama-server -m models/Qwen3-4B-Q4_K_M.gguf -c 4096 -np 1 --host 127.0.0.1 --port 8080 --metrics --jinja -fa on` |
| Client | `benchmarks/llm_stream_bench.py` (stdlib only), `POST /v1/chat/completions` with `stream: true` |
| Sampling | temperature 0.7, max_tokens 128 (1024 with thinking) |
| Runs | 1 warm-up, then 5 per scenario; unique nonce at the start of each prompt and `cache_prompt: false` so every run does a full prefill, except the two cache rows |

## Results (2026-12-01)

| Scenario | Prompt tok | TTFT p50 (ms) | TTFT p90 (ms) | First *visible* token p50 (ms) | Decode tok/s (client) | Server prefill tok/s | Server decode tok/s | Inter-token gap p99 (ms) |
|---|---|---|---|---|---|---|---|---|
| Short, thinking off | 33 | 86 | 87 | 86 | 43.4 | 388 | 43.4 | 25.4 |
| ~500 tok, thinking off | 577 | 533 | 541 | 533 | 42.3 | 1107 | 42.3 | 28.9 |
| ~2000 tok, thinking off | 2273 | 2197 | 2216 | 2197 | 38.6 | 1065 | 38.6 | 29.2 |
| Short, **thinking on** | 27 | 140 | 215 | **7022** | 42.5 | 331 | 42.8 | 28.1 |
| ~2000 tok, prefix cache cold | 2273 | 2158 | — | 2158 | 40.0 | 1056 | 40.0 | 26.0 |
| ~2000 tok, prefix cache **warm** | 2273 (2272 cached) | **28** | — | 28 | 40.2 | — | 40.2 | 25.9 |

Peak server RSS during the run: **3.47 GiB**. Raw data: `benchmarks/results/llm_stream_20261201-175652.json`.

## What the numbers say

1. **TTFT is prefill, and prefill is linear in prompt length** at ~1.1k tok/s for this model
   (llama-bench pp512 gave 1283; the server number includes chat-template tokens and longer
   attention). A 2k-token prompt costs 2.2 s before the first word. For a voice assistant with a
   < 1.5 s first-audio target, that means the prompt budget for *uncached* tokens per turn is a few
   hundred tokens.
2. **Short prompts don't saturate the GPU.** 33 tokens prefill at only 388 tok/s: a fixed ~80 ms per
   forward pass (kernel launches, reading all weights once) dominates when the batch is tiny.
3. **Thinking mode is unusable for voice.** Qwen3 emits 250–420 hidden reasoning tokens first, so the
   first token the user would hear arrives after ~7 s instead of 86 ms. Decision: thinking off
   (`chat_template_kwargs: {"enable_thinking": false}`) for the voice path.
4. **The prefix (KV) cache is the biggest lever.** Re-sending the same 2273-token prompt with
   `cache_prompt: true` cut TTFT from 2158 ms to 28 ms: only the 1 new token was prefilled. In a
   conversation, the system prompt + earlier turns are a shared prefix, so each turn only prefills the
   new user message. Consequence for Phase 5: keep the prompt prefix stable (no timestamps or
   per-turn content near the top; summarisation that rewrites history invalidates the cache).
5. **Decode slows as context grows: 43.4 → 38.6 tok/s at 2.3k tokens.** Decode is bandwidth-bound:
   every token reads all weights *plus* the whole KV cache. Qwen3-4B has 36 layers × 8 KV heads ×
   128 dims, so K+V in f16 is 2 × 36 × 8 × 128 × 2 B = 144 KiB per token. At 2273 tokens that is
   ~320 MiB extra per decode step on top of 2.32 GiB of weights (+13.5%), which predicts
   43.4 / 1.135 ≈ 38.2 tok/s. Measured 38.6. (Layer/head counts are from the Qwen3-4B model config,
   not read from this GGUF.)
6. **HTTP + SSE overhead is negligible.** Client-side decode rate equals the server's own timing,
   and client TTFT is within 2–10 ms of the server's `prompt_ms` for short and medium prompts.
   (The ~2000-token row shows ~60 ms extra, likely tokenisation/templating, which `prompt_ms`
   doesn't include; not investigated yet.)
7. **Memory:** 3.47 GiB RSS = 2.32 GiB weights + ~576 MiB KV cache (4096 ctx × 144 KiB) + compute
   buffers. That fits the roadmap budget (2.5–3.5 GB) but sits at the top of it; `-c 8192` would add
   another ~576 MiB.

## MLX vs llama.cpp (2026-12-03)

Same client script, same prompts, same machine (free memory 49% at start), 5 runs per scenario.

| | llama.cpp | MLX |
|---|---|---|
| Runtime | llama-server b12774 | `mlx_lm.server` 0.32.2 (mlx 0.32.5) |
| Weights | `Qwen3-4B-Q4_K_M.gguf`, 2.32 GiB | `mlx-community/Qwen3-4B-4bit`, 2.11 GiB (4-bit, group size 64) |
| Server command | see Setup above | `.venv/bin/mlx_lm.server --model models/mlx/Qwen3-4B-4bit --port 8081 --temp 0.7` |
| Benchmark command | `llm_stream_bench.py --runs 5` | `llm_stream_bench.py --runs 5 --port 8081 --tag mlx` |

| Scenario (thinking off unless noted) | llama.cpp TTFT p50 | MLX TTFT p50 | llama.cpp decode tok/s | MLX decode tok/s |
|---|---|---|---|---|
| Short (~30 tok) | **86 ms** | 108 ms | 43.4 | **45.7** |
| ~577 tok | 533 ms | **404 ms** | 42.3 | **43.8** |
| ~2,270 tok | 2,197 ms | **1,633 ms** | 38.6 | 38.8 |
| Short, thinking on: first *visible* token | 7,022 ms | 5,751 ms | 42.5 | 44.6 |
| ~2,270 tok, same prompt again (prefix cache warm) | **28 ms** | 194 ms (87 ms in a re-run) | 40.2 | 38.6 |

Raw data: `benchmarks/results/llm_stream_mlx_20261203-235224.json`.
Direct (no server) check with `mlx_lm.stream_generate` on the 2,264-token prompt: prefill 1,348 tok/s, decode 40.9 tok/s, MLX peak memory 3.18 GB.

### Memory: the tools disagree, and why

| Measure | llama-server | mlx_lm.server |
|---|---|---|
| RSS (`ps`) | 3.49 GiB | 2.17–2.36 GiB |
| `phys_footprint` (`footprint <pid>`) | 1.18 GB | 5.93 GB after the benchmark; 4.36 GB with `--prompt-cache-size 2` |
| Runtime's own peak | — | 3.18 GB (`mx.get_peak_memory`) |

- **llama.cpp memory-maps the GGUF file.** Those pages count in RSS but not in `phys_footprint`, because they're backed by the file and macOS can drop them and re-read them. So RSS (3.5 GiB) is the honest number for llama.cpp.
- **MLX copies weights into its own GPU buffers** (anonymous memory: counted in footprint, mostly not in RSS). On top of that, the server keeps old KV caches for its prompt cache, and MLX's allocator holds on to freed buffers for reuse. That's why the footprint grows to ~6 GB even though one request peaks at ~3.2 GB.
- **What this means for us:** for the 16 GB budget, measure MLX with `phys_footprint`, not RSS. In our own `LLMClient` we should cap MLX's buffer cache (`mx.set_cache_limit`) and the prompt-cache size, or MLX alone could take 4–6 GB.

### What the numbers mean

1. **Decode is a tie** (within ~5%). Both read about 2.1–2.3 GB of weights per token through the same memory bus, so they hit the same bandwidth limit. That is the cleanest evidence so far that decode is memory-bound: different code, same speed.
2. **MLX prefills ~30% faster on long prompts** (≈1,390 vs ≈1,065 tok/s at 2.3k tokens). Prefill is compute-bound (matrix × matrix), so kernel quality matters, and MLX's Apple-GPU matmul kernels are faster here. On tiny prompts llama.cpp wins by ~20 ms of fixed overhead.
3. **llama.cpp's prefix cache is much stronger** (28 ms vs 90–190 ms). For a multi-turn voice assistant, most turns are "same history + a short new message", so this matters more than raw prefill speed.
4. **The two 4-bit files aren't identical.** Q4_K_M keeps some tensors at 6 bits (≈4.9 bits/weight on average); MLX 4-bit is a flat 4 bits plus per-64-weight scales (≈4.5 bits/weight). MLX's file is ~9% smaller, which may cost some quality. We haven't measured quality yet.

**Takeaway for the voice pipeline:** decode speed is equal, so pick on TTFT and memory. llama.cpp wins on multi-turn latency (prefix cache) and has predictable memory. MLX wins on long cold prompts (e.g. first turn with a big RAG context). Keep both behind `LLMClient` as planned; llama.cpp is the default for now.

## Not measured yet
- Q8_0 vs Q4_K_M, 3B vs 4B vs 7B, context 8k.
- Concurrency (`-np > 1`), and first-run cold start (model load ~0.3 s from Phase 0).
