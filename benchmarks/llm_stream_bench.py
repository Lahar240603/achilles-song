"""Streaming latency benchmark for an OpenAI-compatible chat endpoint (llama-server).

Measures, from the client's point of view:
  * TTFT          time from sending the request to the first generated token
                  (content OR reasoning). This is mostly prefill time.
  * TTFC          time to first *content* token, i.e. the first token a user
                  would hear. With Qwen3 thinking on, this includes the whole
                  hidden reasoning phase.
  * decode tok/s  tokens after the first one / time between first and last token.
  * peak RSS      of the server process, sampled every 50 ms.

It also reads the server's own `timings` block from the final chunk so the
client-side numbers can be compared against what llama.cpp measured internally
(the gap is HTTP + JSON + SSE overhead).

Standard library only, so the SSE wire format stays visible. Usage:

    python3.12 benchmarks/llm_stream_bench.py --runs 5
"""

from __future__ import annotations

import argparse
import http.client
import itertools
import json
import platform
import statistics
import subprocess
import threading
import time
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path

# ~10 tokens per sentence; repeated to build prompts of a target size.
FILLER = "The quick brown fox jumps over the lazy dog near the river bank at dawn. "


@dataclass
class RunResult:
    scenario: str
    thinking: bool
    cache_prompt: bool
    prompt_tokens: int = 0
    completion_tokens: int = 0
    ttft_ms: float = 0.0  # first token of any kind
    ttfc_ms: float = 0.0  # first visible content token
    role_chunk_ms: float = 0.0  # the empty {"role":"assistant"} chunk
    total_ms: float = 0.0
    decode_tok_s: float = 0.0
    server_prompt_ms: float = 0.0
    server_prefill_tok_s: float = 0.0
    server_decode_tok_s: float = 0.0
    server_cached_tokens: int = 0
    token_gaps_ms: list[float] = field(default_factory=list, repr=False)


def server_pid(port: int) -> int | None:
    out = subprocess.run(
        ["lsof", "-t", f"-iTCP:{port}", "-sTCP:LISTEN"], capture_output=True, text=True
    ).stdout.split()
    return int(out[0]) if out else None


class RssSampler(threading.Thread):
    """Samples a process's resident set size. Note: RSS counts mmapped model
    weights once they are touched, so it is weights + KV cache + compute buffers."""

    def __init__(self, pid: int | None, period_s: float = 0.05):
        super().__init__(daemon=True)
        self.pid, self.period_s, self.peak_kb = pid, period_s, 0
        self._halt = threading.Event()

    def run(self) -> None:
        while self.pid and not self._halt.is_set():
            out = subprocess.run(
                ["ps", "-o", "rss=", "-p", str(self.pid)], capture_output=True, text=True
            ).stdout.strip()
            if out:
                self.peak_kb = max(self.peak_kb, int(out))
            self._halt.wait(self.period_s)

    def stop(self) -> float:
        self._halt.set()
        self.join()
        return self.peak_kb / 1024 / 1024  # GiB


def build_messages(n_filler: int, question: str) -> list[dict]:
    # A random nonce at the START of the prompt defeats prefix caching across
    # runs even if cache_prompt is on: the cached prefix diverges at token ~1.
    nonce = uuid.uuid4().hex[:8]
    context = FILLER * n_filler
    content = f"[{nonce}] {context}\n\n{question}" if n_filler else f"[{nonce}] {question}"
    return [{"role": "user", "content": content}]


def stream_once(
    host: str,
    port: int,
    messages: list[dict],
    *,
    thinking: bool,
    cache_prompt: bool,
    max_tokens: int,
    scenario: str,
) -> RunResult:
    body = json.dumps(
        {
            "messages": messages,
            "stream": True,
            "max_tokens": max_tokens,
            "temperature": 0.7,
            "cache_prompt": cache_prompt,  # llama-server extension
            "chat_template_kwargs": {"enable_thinking": thinking},
            "stream_options": {"include_usage": True},
        }
    )
    r = RunResult(scenario=scenario, thinking=thinking, cache_prompt=cache_prompt)
    conn = http.client.HTTPConnection(host, port, timeout=300)

    t0 = time.perf_counter()
    conn.request("POST", "/v1/chat/completions", body, {"Content-Type": "application/json"})
    resp = conn.getresponse()
    if resp.status != 200:
        raise RuntimeError(f"HTTP {resp.status}: {resp.read()[:500]!r}")

    token_times: list[float] = []
    t_first_content = None
    # SSE: lines of "data: <json>", events separated by a blank line, ends with "data: [DONE]".
    while True:
        line = resp.readline()
        if not line:
            break
        line = line.strip()
        if not line.startswith(b"data: "):
            continue
        payload = line[6:]
        if payload == b"[DONE]":
            break
        now = time.perf_counter()
        chunk = json.loads(payload)

        if chunk.get("usage"):
            r.prompt_tokens = chunk["usage"]["prompt_tokens"]
            r.completion_tokens = chunk["usage"]["completion_tokens"]
        if t := chunk.get("timings"):
            r.server_prompt_ms = t["prompt_ms"]
            r.server_prefill_tok_s = t["prompt_per_second"]
            r.server_decode_tok_s = t["predicted_per_second"]
            r.server_cached_tokens = t.get("cache_n", 0)

        for choice in chunk.get("choices", []):
            delta = choice.get("delta", {})
            if "role" in delta and not r.role_chunk_ms:
                r.role_chunk_ms = (now - t0) * 1000
            # Hidden thinking: "reasoning_content" (llama-server) or "reasoning" (mlx_lm.server).
            text = delta.get("content") or delta.get("reasoning_content") or delta.get("reasoning")
            if text:
                token_times.append(now)
                if delta.get("content") and t_first_content is None:
                    t_first_content = now
    t_end = time.perf_counter()
    conn.close()

    r.total_ms = (t_end - t0) * 1000
    if token_times:
        r.ttft_ms = (token_times[0] - t0) * 1000
        r.ttfc_ms = ((t_first_content or t_end) - t0) * 1000
        r.token_gaps_ms = [(b - a) * 1000 for a, b in itertools.pairwise(token_times)]
        span = token_times[-1] - token_times[0]
        if span > 0:
            r.decode_tok_s = (len(token_times) - 1) / span
    return r


def p(values: list[float], q: float) -> float:
    if not values:
        return float("nan")
    s = sorted(values)
    return s[min(len(s) - 1, int(round(q * (len(s) - 1))))]


def fmt(v: float, nd: int) -> str:
    """Servers without a `timings` block (e.g. mlx_lm.server) report 0: show n/a."""
    return f"{v:.{nd}f}" if v else "n/a"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--max-tokens", type=int, default=128)
    ap.add_argument("--out", default="benchmarks/results")
    ap.add_argument("--tag", default="llamacpp", help="runtime name used in the output filename")
    args = ap.parse_args()

    question = "In two sentences, explain why the sky is blue."
    # (name, filler repeats, thinking, cache_prompt)
    scenarios = [
        ("short", 0, False, False),
        ("~500 tok", 34, False, False),
        ("~2000 tok", 140, False, False),
        ("short, thinking", 0, True, False),
    ]

    pid = server_pid(args.port)
    sampler = RssSampler(pid)
    sampler.start()

    # Warm-up: first request after load pays for Metal shader compilation etc.
    stream_once(
        args.host,
        args.port,
        build_messages(0, "Hi"),
        thinking=False,
        cache_prompt=False,
        max_tokens=8,
        scenario="warmup",
    )

    results: list[RunResult] = []
    for name, n_filler, thinking, cache in scenarios:
        for _ in range(args.runs):
            max_tokens = 1024 if thinking else args.max_tokens
            results.append(
                stream_once(
                    args.host,
                    args.port,
                    build_messages(n_filler, question),
                    thinking=thinking,
                    cache_prompt=cache,
                    max_tokens=max_tokens,
                    scenario=name,
                )
            )

    # Prefix caching demo: same long prompt twice, cache on. Second run should
    # only prefill the tokens after the shared prefix.
    msgs = build_messages(140, question)
    for label in ("~2000 tok, cache cold", "~2000 tok, cache warm"):
        results.append(
            stream_once(
                args.host,
                args.port,
                msgs,
                thinking=False,
                cache_prompt=True,
                max_tokens=args.max_tokens,
                scenario=label,
            )
        )

    peak_gib = sampler.stop()

    # Report
    print(f"\nserver pid {pid}, peak RSS {peak_gib:.2f} GiB, runs/scenario {args.runs}\n")
    hdr = (
        "| Scenario | Prompt tok | TTFT p50 (ms) | TTFT p90 | TTFC p50 (ms) | Decode tok/s "
        "(client) | Server prefill tok/s | Server decode tok/s | Gap p99 (ms) | Cached |"
    )
    print(hdr)
    print("|---" * (hdr.count("|") - 1) + "|")
    seen: list[str] = []
    for r in results:
        if r.scenario not in seen:
            seen.append(r.scenario)
    for name in seen:
        rs = [r for r in results if r.scenario == name]
        gaps = [g for r in rs for g in r.token_gaps_ms]
        print(
            f"| {name} | {rs[0].prompt_tokens} "
            f"| {statistics.median(r.ttft_ms for r in rs):.0f} "
            f"| {p([r.ttft_ms for r in rs], 0.9):.0f} "
            f"| {statistics.median(r.ttfc_ms for r in rs):.0f} "
            f"| {statistics.median(r.decode_tok_s for r in rs):.1f} "
            f"| {fmt(statistics.median(r.server_prefill_tok_s for r in rs), 0)} "
            f"| {fmt(statistics.median(r.server_decode_tok_s for r in rs), 1)} "
            f"| {p(gaps, 0.99):.1f} | {rs[-1].server_cached_tokens} |"
        )

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    path = out / f"llm_stream_{args.tag}_{stamp}.json"
    path.write_text(
        json.dumps(
            {
                "machine": platform.platform(),
                "runtime": args.tag,
                "peak_rss_gib": peak_gib,
                "runs": args.runs,
                "results": [asdict(r) for r in results],
            },
            indent=1,
        )
    )
    print(f"\nraw results: {path}")


if __name__ == "__main__":
    main()
