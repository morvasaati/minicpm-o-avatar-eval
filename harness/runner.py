"""Test harness CLI.

Usage:
  python -m harness.runner --manifest clips/manifest.csv \
      --mode offline --backend llamacpp-omni \
      --endpoint http://127.0.0.1:19060 \
      --model-dir ~/dev/minicpm-o-gguf \
      --output-dir ~/dev/llama.cpp-omni/tools/omni/output \
      --run-id mac-simplex-$(date +%s)

Writes results/raw/<run_id>/manifest.json (run metadata) and one JSON file per
clip (<clip_id>.json). The schema is stable; Phase 4 rubric-scoring reads from
these files.

No clip is skipped silently. If a clip can't be exercised (e.g. image file
missing), that's logged as status="missing" so Phase 4 can count it.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import platform
import subprocess
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Optional

from harness.backends import BackendResult, make_backend


REPO_ROOT = Path(__file__).resolve().parent.parent


@dataclass
class ClipRow:
    clip_id: str
    category: str
    description: str
    prompt: str = ""
    image_path: str = ""
    duration_s: float = 0.0
    conditions: str = ""
    user_speech_end_s: float = 0.0
    expected_behavior: str = ""
    notes: str = ""
    requirement: str = ""


def load_manifest(path: Path) -> list[ClipRow]:
    rows: list[ClipRow] = []
    with path.open(newline="") as f:
        reader = csv.DictReader(f)
        fields = {f.name for f in ClipRow.__dataclass_fields__.values()}
        for raw in reader:
            kw = {k: raw.get(k, "") or "" for k in fields}
            # duration_s / user_speech_end_s are numeric; coerce safely.
            for num in ("duration_s", "user_speech_end_s"):
                try:
                    kw[num] = float(kw[num]) if kw[num] not in ("", None) else 0.0
                except ValueError:
                    kw[num] = 0.0
            rows.append(ClipRow(**kw))
    return rows


def hardware_fingerprint() -> dict:
    try:
        model = subprocess.run(
            ["sysctl", "-n", "machdep.cpu.brand_string"], check=False, capture_output=True, text=True
        ).stdout.strip()
    except FileNotFoundError:
        model = ""
    mem_bytes = 0
    try:
        mem_bytes = int(subprocess.run(
            ["sysctl", "-n", "hw.memsize"], check=False, capture_output=True, text=True
        ).stdout.strip() or 0)
    except FileNotFoundError:
        pass
    return {
        "platform": platform.platform(),
        "machine": platform.machine(),
        "python": sys.version.split()[0],
        "cpu": model,
        "ram_bytes": mem_bytes,
    }


def git_rev() -> str:
    try:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, check=False, capture_output=True, text=True
        ).stdout.strip()
    except FileNotFoundError:
        return ""


def pace_until(wall_start: float, offset_s: float) -> None:
    """Sleep so that `offset_s` has elapsed since `wall_start`, for latency-mode pacing."""
    target = wall_start + offset_s
    delta = target - time.perf_counter()
    if delta > 0:
        time.sleep(delta)


def run_clip(backend, clip: ClipRow, mode: str, max_tokens: int, timeout: float) -> dict:
    events: list[dict] = []
    t_wall = time.perf_counter()
    events.append({"t_s": 0.0, "event": "clip_start", "clip_id": clip.clip_id})

    # Latency mode: pace the "user speech end" event in wall-clock time.
    if mode == "latency" and clip.user_speech_end_s > 0:
        pace_until(t_wall, clip.user_speech_end_s)
        events.append({"t_s": time.perf_counter() - t_wall, "event": "user_speech_end"})

    # Missing image is a clip-level failure, not a harness failure.
    image_ok = True
    if clip.image_path:
        p = (REPO_ROOT / clip.image_path).expanduser()
        if not p.exists():
            image_ok = False
            events.append({"t_s": time.perf_counter() - t_wall, "event": "image_missing", "path": str(p)})

    t0 = time.perf_counter()
    result: BackendResult = backend.run_text(
        prompt=clip.prompt,
        image_path=clip.image_path if image_ok else None,
        max_tokens=max_tokens,
        timeout=timeout,
    )
    t_call = time.perf_counter() - t0
    events.append({"t_s": time.perf_counter() - t_wall, "event": "backend_returned", "status": result.status, "http": result.http_status})

    return {
        "clip": asdict(clip),
        "mode": mode,
        "events": events,
        "backend_result": {
            "text": result.text,
            "first_byte_s": result.first_byte_s,
            "total_s": result.total_s,
            "http_status": result.http_status,
            "tokens": result.tokens,
            "status": result.status if image_ok else "image_missing",
            "wall_call_s": t_call,
        },
        "raw": result.raw,
    }


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="MiniCPM-o avatar eval harness")
    ap.add_argument("--manifest", type=Path, required=True)
    ap.add_argument("--mode", choices=["offline", "latency"], required=True)
    ap.add_argument("--backend", choices=["llamacpp-omni", "completion", "omni-cli"], required=True)
    ap.add_argument("--endpoint", default="", help="http endpoint for llamacpp-omni / completion backends")
    ap.add_argument("--model-dir", default="", help="required for llamacpp-omni (sent to omni_init)")
    ap.add_argument("--output-dir", default="", help="llamacpp-omni output_dir for TTS/token2wav")
    ap.add_argument("--model-path", default="", help="omni-cli: path to the LLM gguf")
    ap.add_argument("--vision-mmproj", default="", help="omni-cli: path to the vision mmproj gguf")
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--results-dir", type=Path, default=REPO_ROOT / "results" / "raw")
    ap.add_argument("--max-tokens", type=int, default=64)
    ap.add_argument("--timeout", type=float, default=180.0)
    ap.add_argument("--language", default="en")
    ap.add_argument("--vision-backend", default="metal")
    ap.add_argument(
        "--repeat", type=int, default=1,
        help="run each clip N times. Only the clip_ids matching --repeat-filter get repeated.",
    )
    ap.add_argument(
        "--repeat-filter", default="",
        help="comma-separated clip_ids or categories to repeat; empty means every clip.",
    )
    args = ap.parse_args(argv)

    rows = load_manifest(args.manifest)
    if not rows:
        print(f"no clips in manifest: {args.manifest}", file=sys.stderr)
        return 2

    out_dir = args.results_dir / args.run_id
    out_dir.mkdir(parents=True, exist_ok=True)

    backend = make_backend(args.backend)
    cfg = {
        "endpoint": args.endpoint,
        "model_dir": args.model_dir,
        "output_dir": args.output_dir,
        "language": args.language,
        "vision_backend": args.vision_backend,
        "model_path": args.model_path,
        "vision_mmproj": args.vision_mmproj,
    }
    t_init = time.perf_counter()
    backend.init(cfg)
    init_s = time.perf_counter() - t_init

    meta = {
        "run_id": args.run_id,
        "mode": args.mode,
        "backend": backend.name,
        "endpoint": args.endpoint,
        "init_s": init_s,
        "started_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "git_rev": git_rev(),
        "hardware": hardware_fingerprint(),
        "clip_count": len(rows),
    }
    (out_dir / "manifest.json").write_text(json.dumps(meta, indent=2))

    print(f"[runner] run={args.run_id} mode={args.mode} backend={backend.name} init={init_s*1000:.0f}ms clips={len(rows)}")

    # --repeat support: for each clip that matches the filter, run it N times and
    # save as <clip_id>.json (first run) and <clip_id>__rep<i>.json (i=1..N-1).
    repeat_targets = {t.strip() for t in args.repeat_filter.split(",") if t.strip()}

    def should_repeat(clip) -> bool:
        if args.repeat <= 1:
            return False
        if not repeat_targets:
            return True
        return clip.clip_id in repeat_targets or clip.category in repeat_targets

    ok_count = 0
    for clip in rows:
        n_runs = args.repeat if should_repeat(clip) else 1
        for i in range(n_runs):
            label = clip.clip_id if i == 0 else f"{clip.clip_id}__rep{i}"
            print(f"[runner]   {label} ({clip.category})...", end="", flush=True)
            try:
                out = run_clip(backend, clip, args.mode, args.max_tokens, args.timeout)
            except Exception as e:  # noqa: BLE001 - we want to continue the batch on any clip-level error
                out = {"clip": asdict(clip), "mode": args.mode, "error": f"{type(e).__name__}: {e}"}
                print(f" ERROR: {e}")
            else:
                br = out["backend_result"]
                ok_count += 1 if br["status"] == "ok" else 0
                print(f" {br['status']} ({br['wall_call_s']*1000:.0f}ms)")
            # record the iteration index so scoring can group repeats
            out["clip"]["iteration"] = i
            (out_dir / f"{label}.json").write_text(json.dumps(out, indent=2))

    print(f"[runner] done. ok={ok_count}. results in {out_dir}")
    backend.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
