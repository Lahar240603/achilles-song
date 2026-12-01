# LLM baseline — llama.cpp

Phase 1 deliverable. First section (llama-server streaming) written 2026-12-01; MLX and the
model × quant × context sweep get added later.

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

## Not measured yet
- MLX (`mlx-lm`) on the same model.
- Q8_0 vs Q4_K_M, 3B vs 4B vs 7B, context 8k.
- Concurrency (`-np > 1`), and first-run cold start (model load ~0.3 s from Phase 0).
