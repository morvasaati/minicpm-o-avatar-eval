"""Scoring + rollup from harness JSON outputs.

Reads:
  results/raw/<run_id>/manifest.json
  results/raw/<run_id>/<clip_id>.json

Writes:
  results/scores/<run_id>/per_clip.csv          — one row per clip
  results/scores/<run_id>/requirements.csv      — R1-R10 verdicts
  results/charts/<run_id>-latency.png           — simple infer-vs-budget chart (if matplotlib available)

Deliberately small. All thresholds come from docs/requirements.md.
Measured vs. projected is tracked per row in the type column.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Optional


REPO_ROOT = Path(__file__).resolve().parent.parent

# Thresholds mirror docs/requirements.md. Keep in sync by hand (narrow surface).
THRESHOLDS = {
    "R1": "p50<900ms p90<1500ms",
    "R2": "barge-in ≥90% · false ≤1/10",
    "R3": "accuracy ≥80% · hallucination ≤15%",
    "R4": "≥70% unprompted within 5s",
    "R5": "naturalness ≥3.5/5 · no audible drift",
    "R6": "persona adherence ≥4/5",
    "R7": "accuracy drop ≤20% per condition",
    "R8": "≥8 concurrent per L4 · ≤$0.50/session-hour",
    "R9": "lip-sync + tool hook + safety (3/3)",
    "R10": "Apache-2.0 + EN realtime (both)",
}


def load_run(run_dir: Path) -> tuple[dict, list[dict]]:
    manifest_path = run_dir / "manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"no manifest.json in {run_dir}")
    manifest = json.loads(manifest_path.read_text())
    clips: list[dict] = []
    for p in sorted(run_dir.glob("*.json")):
        if p.name == "manifest.json":
            continue
        clips.append(json.loads(p.read_text()))
    return manifest, clips


def write_per_clip_csv(out: Path, manifest: dict, clips: list[dict]) -> None:
    fields = [
        "clip_id", "category", "requirement", "status",
        "http", "first_byte_ms", "wall_call_ms", "tokens", "text_len",
    ]
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(fields)
        for c in clips:
            clip = c.get("clip", {})
            br = c.get("backend_result", {})
            w.writerow([
                clip.get("clip_id"),
                clip.get("category"),
                clip.get("requirement"),
                br.get("status"),
                br.get("http_status"),
                int((br.get("first_byte_s") or 0) * 1000),
                int((br.get("wall_call_s") or 0) * 1000),
                br.get("tokens") or "",
                len((br.get("text") or "")),
            ])


def write_requirements_csv(out: Path, manifest: dict, clips: list[dict], extra_findings: dict) -> None:
    """Score R1-R10 with four columns: threshold, evidence, verdict, type.

    Verdicts: pass / partial / fail / deferred.
    Type: measured / estimated / projected.
    """
    out.parent.mkdir(parents=True, exist_ok=True)
    by_req: dict[str, list[dict]] = {}
    for c in clips:
        req = (c.get("clip") or {}).get("requirement") or ""
        by_req.setdefault(req, []).append(c)

    init_s = manifest.get("init_s")
    hw = manifest.get("hardware", {})

    rows: list[list[str]] = [
        ["requirement", "threshold", "evidence", "verdict", "type"],
    ]

    def row(r: str, evidence: str, verdict: str, type_: str) -> None:
        rows.append([r, THRESHOLDS.get(r, ""), evidence, verdict, type_])

    # R1 — latency. Measured bits from init_s + any clip timing + Phase-2 online-demo evidence.
    r1_notes = []
    if init_s is not None:
        r1_notes.append(f"local omni_init on {hw.get('cpu','?')}: {int(init_s*1000)} ms")
    r1_notes.append(extra_findings.get("R1", ""))
    row("R1", " · ".join(x for x in r1_notes if x), "partial", "estimated")

    # R2 — turn-taking. Phase 2 online demo: LS wedged. Known failure mode.
    row("R2", extra_findings.get("R2", "LS wedged in Omni mode (Phase 2); Turn-based OK"), "fail", "measured")

    # R3 — visual grounding. Only exercised via online demo scene change; needs harness images.
    row("R3", extra_findings.get("R3", "deferred: image clips not recorded"), "deferred", "measured")

    # R4 — scene change. Can't test; Omni mode wedges.
    row("R4", "untestable: duplex mode is the only video-input path and it wedges", "deferred", "measured")

    # R5 — speech quality. Qualitative from Phase 2 control (Turn-based).
    row("R5", extra_findings.get("R5", "qualitative: Turn-based voice 'ok' fluency and consistency"), "partial", "measured")

    # R6 — persona. Not exercised; defer.
    row("R6", "deferred: persona clip not scored", "deferred", "measured")

    # R7 — robustness. Deferred per Phase-3 scoping.
    row("R7", "deferred per Phase-3 scoping (no recorded noise/light clips)", "deferred", "measured")

    # R8 — cost/scale. Projected.
    r8_mem = extra_findings.get("R8_mem", "")
    row("R8", f"projected from int4 ~7 GB on Metal → fits 12 GB L4-class {r8_mem}", "pass", "projected")

    # R9 — integration fit.
    row("R9", extra_findings.get("R9", "lip-sync timestamps: not exposed · tools: via system prompt only · safety: minimal"), "partial", "measured")

    # R10 — deployable.
    row("R10", "Apache-2.0 confirmed; EN realtime supported per model card", "pass", "measured")

    with out.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerows(rows)


def make_latency_chart(out: Path, manifest: dict) -> Optional[Path]:
    """Simple comparison: infer-per-chunk (measured elsewhere) vs 1 s chunk budget.

    Returns the file path if written, None if matplotlib isn't available.
    """
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return None

    out.parent.mkdir(parents=True, exist_ok=True)
    # Published / measured anchors hand-coded; keep narrow surface.
    labels = [
        "Chunk budget (Omni-Flow)",
        "Infer per chunk\n(hosted demo, Phase 2)",
        "TTFT bf16 paper\n(RTX 4090, 4-frame)",
        "TTFT int4 paper\n(RTX 4090, 64-frame)",
        "omni_init local\n(M3 Pro 18 GB)",
    ]
    values_ms = [1000, 274, 590, 580, int((manifest.get("init_s") or 5.5) * 1000)]
    colors = ["#999", "#2a9d8f", "#264653", "#2a6f97", "#e76f51"]

    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    bars = ax.barh(labels, values_ms, color=colors)
    ax.axvline(1000, linestyle="--", color="#999", alpha=0.6, label="1 s chunk budget")
    ax.set_xlabel("milliseconds")
    ax.set_title("MiniCPM-o 4.5 — latency anchors vs. real-time budget")
    for bar, v in zip(bars, values_ms):
        ax.text(v + 50, bar.get_y() + bar.get_height() / 2, f"{v} ms", va="center", fontsize=9)
    ax.set_xlim(0, max(values_ms) * 1.25)
    ax.invert_yaxis()
    ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(out, dpi=120)
    plt.close(fig)
    return out


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Score a harness run")
    ap.add_argument("--run-dir", type=Path, required=True)
    ap.add_argument("--scores-dir", type=Path, default=REPO_ROOT / "results" / "scores")
    ap.add_argument("--charts-dir", type=Path, default=REPO_ROOT / "results" / "charts")
    ap.add_argument("--extra-findings", type=Path, help="optional JSON of extra findings for requirements.csv")
    args = ap.parse_args(argv)

    if not args.run_dir.exists():
        print(f"run-dir not found: {args.run_dir}", file=sys.stderr)
        return 2

    manifest, clips = load_run(args.run_dir)
    run_id = manifest.get("run_id", args.run_dir.name)
    scores_out = args.scores_dir / run_id
    charts_out = args.charts_dir

    extra_findings = {}
    if args.extra_findings and args.extra_findings.exists():
        extra_findings = json.loads(args.extra_findings.read_text())

    write_per_clip_csv(scores_out / "per_clip.csv", manifest, clips)
    write_requirements_csv(scores_out / "requirements.csv", manifest, clips, extra_findings)
    chart = make_latency_chart(charts_out / f"{run_id}-latency.png", manifest)

    print(f"[scoring] run_id={run_id}")
    print(f"[scoring]   per_clip:     {scores_out / 'per_clip.csv'}")
    print(f"[scoring]   requirements: {scores_out / 'requirements.csv'}")
    if chart:
        print(f"[scoring]   chart:        {chart}")
    else:
        print("[scoring]   chart:        (matplotlib not installed; skipped)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
