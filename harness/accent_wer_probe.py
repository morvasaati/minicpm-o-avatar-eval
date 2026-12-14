"""R7 accent + R5 WER probe.

For each voice, synthesize the same text prompt with macOS `say`, feed it to
`llama-omni-single-test-audio`, then:
  - R7 accent: check whether the model's text answer contains the expected
    keyword(s) — accuracy drop vs. US-English baseline.
  - R5 WER loopback: transcribe the model's TTS output (concatenated
    tts_wav/*.wav) with openai-whisper and compute WER vs. the model's own
    text answer. Objective speech-intelligibility proxy.

Writes JSON to results/scores/audio-probes/<run_id>.json.

Usage:
  python -m harness.accent_wer_probe \\
    --model-path ~/dev/minicpm-o-gguf/MiniCPM-o-4_5-Q4_K_M.gguf \\
    --llamacpp-root ~/dev/llama.cpp-omni \\
    --prompt "What is the capital of France?" \\
    --expected "paris" \\
    --voices Samantha,Daniel,Karen,Moira \\
    --output results/scores/audio-probes/mac-m3pro.json
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import time
import wave
from pathlib import Path
from typing import Optional


REPO_ROOT = Path(__file__).resolve().parent.parent


def synth_input_chunks(text: str, voice: str, out_prefix: Path) -> int:
    """Write <prefix>0000.wav — one chunk, 16 kHz mono LEI16.

    Returns the number of chunks (always 1 here).
    """
    out_path = Path(f"{out_prefix}0000.wav")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "say", "-v", voice,
        "-o", str(out_path),
        "--data-format=LEI16@16000",
        text,
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if r.returncode != 0 or not out_path.exists():
        raise RuntimeError(f"say failed for voice={voice}: {r.stderr.strip()}")
    return 1


def read_llm_text(round_dir: Path) -> str:
    """Concatenate llm_text.txt across all chunks in chronological order."""
    parts: list[str] = []
    for chunk_dir in sorted(
        (round_dir / "llm_debug").glob("chunk_*"),
        key=lambda p: int(re.search(r"chunk_(\d+)", p.name).group(1)),
    ):
        f = chunk_dir / "llm_text.txt"
        if f.exists():
            parts.append(f.read_text(encoding="utf-8", errors="ignore"))
    return "".join(parts).strip()


def concat_wavs(src_dir: Path, out_path: Path) -> Optional[Path]:
    """Concatenate all wav_N.wav files in src_dir, in numeric order, into one WAV."""
    files = sorted(
        src_dir.glob("wav_*.wav"),
        key=lambda p: int(re.search(r"wav_(\d+)", p.name).group(1)),
    )
    if not files:
        return None
    # Read parameters from the first file; concatenate raw frames.
    with wave.open(str(files[0]), "rb") as w0:
        params = w0.getparams()
    frames = []
    for f in files:
        with wave.open(str(f), "rb") as w:
            frames.append(w.readframes(w.getnframes()))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_path), "wb") as wo:
        wo.setparams(params)
        for chunk in frames:
            wo.writeframes(chunk)
    return out_path


def transcribe_whisper(wav_path: Path, model_name: str = "tiny.en") -> str:
    """Transcribe with openai-whisper, loading audio via Python's wave module
    (no ffmpeg dependency). Whisper expects mono float32 at 16 kHz.
    """
    import numpy as np
    import whisper  # type: ignore

    model = transcribe_whisper._model  # type: ignore[attr-defined]
    if model is None:
        model = whisper.load_model(model_name)
        transcribe_whisper._model = model  # type: ignore[attr-defined]

    with wave.open(str(wav_path), "rb") as w:
        sr = w.getframerate()
        n_channels = w.getnchannels()
        samp_width = w.getsampwidth()
        raw = w.readframes(w.getnframes())
    if samp_width != 2:
        raise RuntimeError(f"expected 16-bit PCM, got sampwidth={samp_width}")
    audio = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if n_channels > 1:
        audio = audio.reshape(-1, n_channels).mean(axis=1)
    # Resample to 16 kHz if needed (whisper expects 16 kHz).
    if sr != 16000:
        try:
            from scipy.signal import resample_poly  # type: ignore
            audio = resample_poly(audio, 16000, sr).astype(np.float32)
        except ImportError:
            # Nearest-neighbour fallback is fine for a smoke-level eval.
            idx = (np.arange(0, len(audio), sr / 16000)).astype(int)
            idx = idx[idx < len(audio)]
            audio = audio[idx].astype(np.float32)
    result = model.transcribe(audio, fp16=False)
    return result["text"].strip()

transcribe_whisper._model = None  # type: ignore[attr-defined]


_WORD_RE = re.compile(r"[a-z0-9']+")


def _tokens(s: str) -> list[str]:
    return _WORD_RE.findall(s.lower())


def wer(ref: str, hyp: str) -> float:
    """Simple edit-distance WER on normalised tokens."""
    r = _tokens(ref)
    h = _tokens(hyp)
    if not r:
        return 0.0 if not h else 1.0
    # Levenshtein over tokens.
    m, n = len(r), len(h)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m + 1):
        dp[i][0] = i
    for j in range(n + 1):
        dp[0][j] = j
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            cost = 0 if r[i - 1] == h[j - 1] else 1
            dp[i][j] = min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + cost)
    return dp[m][n] / m


def run_one_voice(
    model_path: Path,
    llamacpp_root: Path,
    prompt: str,
    voice: str,
    expected: str,
    scratch_dir: Path,
) -> dict:
    """One probe: synth input via `say -v voice`, run audio binary, score."""
    # Clean output dir.
    output_dir = llamacpp_root / "tools" / "omni" / "output"
    if output_dir.exists():
        shutil.rmtree(output_dir, ignore_errors=True)
    output_dir.mkdir(parents=True, exist_ok=True)

    scratch_dir.mkdir(parents=True, exist_ok=True)
    input_prefix = scratch_dir / f"in_{voice}_"
    n_chunks = synth_input_chunks(prompt, voice, input_prefix)

    bin_path = llamacpp_root / "build" / "bin" / "llama-omni-single-test-audio"
    env = os.environ.copy()
    env["DYLD_LIBRARY_PATH"] = str(llamacpp_root / "build" / "bin")

    t0 = time.perf_counter()
    r = subprocess.run(
        [
            str(bin_path),
            "-m", str(model_path),
            "--test", str(input_prefix), str(n_chunks),
        ],
        capture_output=True,
        text=True,
        timeout=600,
        env=env,
        cwd=str(llamacpp_root),
    )
    wall_s = time.perf_counter() - t0

    round_dir = output_dir / "round_000"
    model_text = read_llm_text(round_dir)
    merged_wav = scratch_dir / f"out_{voice}.wav"
    cat = concat_wavs(round_dir / "tts_wav", merged_wav)
    transcription = ""
    wer_val: Optional[float] = None
    if cat is not None and cat.exists():
        try:
            transcription = transcribe_whisper(cat)
            wer_val = wer(model_text, transcription)
        except Exception as e:  # noqa: BLE001
            transcription = f"<whisper failed: {e}>"
            wer_val = None

    answer_contains_expected = expected.lower() in model_text.lower()
    return {
        "voice": voice,
        "prompt": prompt,
        "expected_in_answer": expected,
        "wall_s": wall_s,
        "model_text": model_text,
        "accent_pass": answer_contains_expected,
        "merged_wav": str(cat) if cat else None,
        "whisper_transcription": transcription,
        "wer": wer_val,
        "returncode": r.returncode,
        "stderr_tail": r.stderr[-1500:] if r.stderr else "",
    }


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="R7 accent + R5 WER probe")
    ap.add_argument("--model-path", type=Path, required=True)
    ap.add_argument("--llamacpp-root", type=Path, required=True)
    ap.add_argument("--prompt", default="What is the capital of France?")
    ap.add_argument("--expected", default="paris", help="keyword expected in model's text answer")
    ap.add_argument("--voices", default="Samantha,Daniel,Karen,Moira",
                    help="comma-separated macOS `say` voices")
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--scratch", type=Path,
                    default=Path("/private/tmp/claude-501/s/607355661961/scratchpad/accent-wer"))
    args = ap.parse_args(argv)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    voices = [v.strip() for v in args.voices.split(",") if v.strip()]

    runs: list[dict] = []
    for v in voices:
        print(f"[accent-wer] voice={v}... ", end="", flush=True)
        rec = run_one_voice(
            model_path=args.model_path,
            llamacpp_root=args.llamacpp_root,
            prompt=args.prompt,
            voice=v,
            expected=args.expected,
            scratch_dir=args.scratch,
        )
        print(f"accent_pass={rec['accent_pass']} wer={rec['wer']:.3f}" if rec["wer"] is not None else
              f"accent_pass={rec['accent_pass']} wer=n/a")
        runs.append(rec)

    summary = {
        "prompt": args.prompt,
        "expected": args.expected,
        "voices": voices,
        "runs": runs,
        "accent_pass_rate": sum(1 for r in runs if r["accent_pass"]) / max(1, len(runs)),
        "wer_values": [r["wer"] for r in runs if r["wer"] is not None],
    }
    args.output.write_text(json.dumps(summary, indent=2))
    print(f"[accent-wer] wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
