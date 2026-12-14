"""End-to-end TTFA probe: audio in → first audio chunk out.

Drives the running `llama-omni-server`'s streaming protocol directly:
  POST /v1/stream/omni_init        (once per run)
  POST /v1/stream/prefill          (per probe; audio_path_prefix=<wav>)
  POST /v1/stream/decode           (per probe; async, writes WAVs into
                                    <output_dir>/round_NNN/tts_wav/)
We don't wait for decode to finish — we time the window from prefill
start to the first `wav_*.wav` file appearing. That's the user-perceived
time-to-first-audio.

Assumes:
  - llama-omni-server is already running on --endpoint
  - macOS `say` is available to synthesize the input WAV
  - The server's output_dir is readable from this script

Writes a JSON summary with per-iteration TTFA_ms + p50/p90/p99.

Usage:
  python -m harness.ttfa_probe \\
    --endpoint http://127.0.0.1:19060 \\
    --model-dir ~/dev/minicpm-o-gguf \\
    --output-dir ~/dev/llama.cpp-omni/tools/omni/output \\
    --iterations 5 \\
    --prompt "What is the capital of France?" \\
    --output results/raw/ttfa/<run_id>.json
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import threading
import time
import urllib.request
from pathlib import Path
from typing import Optional


REPO_ROOT = Path(__file__).resolve().parent.parent


def post_json(url: str, payload: dict, timeout: float = 180.0) -> dict:
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def synth_wav(text: str, out_path: Path) -> None:
    """macOS `say` → 16 kHz mono LEI16 WAV (matches server expectation)."""
    cmd = [
        "say",
        "-o", str(out_path),
        "--data-format=LEI16@16000",
        text,
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if r.returncode != 0:
        raise RuntimeError(f"say failed: {r.stderr.strip() or r.stdout.strip()}")
    if not out_path.exists() or out_path.stat().st_size < 1000:
        raise RuntimeError(f"say produced no/empty wav at {out_path}")


def first_wav_time(watch_dir: Path, deadline_s: float, poll_s: float = 0.01) -> Optional[float]:
    """Poll watch_dir for the first `wav_*.wav`. Returns elapsed seconds or None."""
    start = time.perf_counter()
    seen = set(watch_dir.glob("wav_*.wav")) if watch_dir.exists() else set()
    while time.perf_counter() - start < deadline_s:
        if watch_dir.exists():
            now = set(watch_dir.glob("wav_*.wav"))
            new = now - seen
            if new:
                return time.perf_counter() - start
        time.sleep(poll_s)
    return None


def one_probe(
    endpoint: str,
    model_dir: str,
    output_dir: Path,
    prompt: str,
    round_idx: int,
    cnt: int,
    timeout_s: float,
) -> dict:
    """One prefill→first-wav timing cycle."""
    wav = Path("/private/tmp/claude-501/s/607355661961/scratchpad") / f"ttfa_in_{round_idx}.wav"
    wav.parent.mkdir(parents=True, exist_ok=True)
    synth_wav(prompt, wav)

    round_dir = output_dir / f"round_{round_idx:03d}" / "tts_wav"
    # Clean the round dir first so we're timing only new WAVs.
    if round_dir.exists():
        shutil.rmtree(round_dir.parent, ignore_errors=True)

    # Prefill
    prefill_payload = {
        "audio_path_prefix": str(wav),
        "img_path_prefix": "",
        "cnt": cnt,
    }
    t0 = time.perf_counter()
    try:
        post_json(f"{endpoint}/v1/stream/prefill", prefill_payload, timeout=30.0)
    except Exception as e:
        return {"round_idx": round_idx, "status": "prefill_failed", "err": str(e)}
    t_prefill = time.perf_counter() - t0

    # Kick off decode on a background thread (it streams for a while).
    decode_payload = {
        "debug_dir": str(output_dir),
        "stream": True,
        "round_idx": round_idx,
    }
    decode_err: dict = {}

    def _decode():
        try:
            post_json(f"{endpoint}/v1/stream/decode", decode_payload, timeout=timeout_s)
        except Exception as e:  # noqa: BLE001 - decode is best-effort for TTFA timing
            decode_err["err"] = f"{type(e).__name__}: {e}"

    t_decode_start = time.perf_counter()
    th = threading.Thread(target=_decode, daemon=True)
    th.start()

    # Watch output_dir/round_NNN/tts_wav/ for the first wav_*.wav.
    first_s = first_wav_time(round_dir, deadline_s=timeout_s - 1.0)
    t_first = time.perf_counter() - t_decode_start  # fallback timing

    # Try to politely stop the decode stream so we don't pile up server load.
    try:
        post_json(f"{endpoint}/v1/stream/break", {"round_idx": round_idx}, timeout=5.0)
    except Exception:
        pass

    return {
        "round_idx": round_idx,
        "status": "ok" if first_s is not None else "no_audio",
        "prefill_ms": t_prefill * 1000,
        "ttfa_ms": (first_s or t_first) * 1000,
        "ttfa_from_decode_start_ms": (first_s * 1000) if first_s is not None else None,
        "decode_err": decode_err.get("err"),
    }


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="TTFA probe (audio-in → first audio out)")
    ap.add_argument("--endpoint", default="http://127.0.0.1:19060")
    ap.add_argument("--model-dir", required=True)
    ap.add_argument("--output-dir", type=Path, required=True)
    ap.add_argument("--prompt", default="What is the capital of France?")
    ap.add_argument("--iterations", type=int, default=5)
    ap.add_argument("--timeout", type=float, default=45.0)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--language", default="en")
    ap.add_argument("--vision-backend", default="metal")
    args = ap.parse_args(argv)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output_dir.mkdir(parents=True, exist_ok=True)

    # One omni_init for the whole probe run.
    init_payload = {
        "media_type": 1,          # 1 = audio only; keep it simple for TTFA
        "use_tts": True,
        "duplex_mode": False,
        "model_dir": args.model_dir,
        "tts_bin_dir": f"{args.model_dir}/tts",
        "tts_gpu_layers": 100,
        "token2wav_device": "gpu:0",
        "output_dir": str(args.output_dir),
        "language": args.language,
        "vision_backend": args.vision_backend,
    }
    t0 = time.perf_counter()
    post_json(f"{args.endpoint}/v1/stream/omni_init", init_payload, timeout=180.0)
    init_s = time.perf_counter() - t0
    print(f"[ttfa_probe] omni_init {init_s*1000:.0f} ms")

    records: list[dict] = []
    for i in range(args.iterations):
        print(f"[ttfa_probe]   iter {i}... ", end="", flush=True)
        # Re-init session between iterations to flush server-side state that
        # otherwise sticks and breaks subsequent prefills.
        if i > 0:
            try:
                post_json(f"{args.endpoint}/v1/stream/omni_init", init_payload, timeout=60.0)
            except Exception as e:
                print(f"re-init failed: {e}")
                records.append({"round_idx": i, "status": "reinit_failed", "err": str(e)})
                continue
        rec = one_probe(
            endpoint=args.endpoint,
            model_dir=args.model_dir,
            output_dir=args.output_dir,
            prompt=args.prompt,
            round_idx=i,
            cnt=i,
            timeout_s=args.timeout,
        )
        records.append(rec)
        print(f"{rec['status']} ttfa={rec.get('ttfa_ms', 0):.0f}ms")
        time.sleep(0.5)

    oks = [r["ttfa_ms"] for r in records if r["status"] == "ok"]
    summary = {
        "endpoint": args.endpoint,
        "prompt": args.prompt,
        "iterations": args.iterations,
        "init_ms": init_s * 1000,
        "ttfa_ms": oks,
        "p50_ms": sorted(oks)[len(oks)//2] if oks else None,
        "p90_ms": sorted(oks)[int(round(len(oks)*0.9))-1] if oks else None,
        "p99_ms": sorted(oks)[int(round(len(oks)*0.99))-1] if oks else None,
        "per_iteration": records,
    }
    args.output.write_text(json.dumps(summary, indent=2))
    print(f"[ttfa_probe] wrote {args.output}  p50={summary['p50_ms']}ms p90={summary['p90_ms']}ms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
