"""Backend abstraction for the test harness.

Each backend exposes:
  init(cfg: dict) -> None
  run_text(prompt: str, image_path: Optional[str], max_tokens: int) -> dict
      returns {"text": str, "timings": {...}, "raw": {...}}
  close() -> None

Backends must not raise for soft failures (empty output, LS stuck). Surface those
in the returned timings dict with a status field. Hard failures (network down,
model missing) do raise.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class BackendResult:
    text: str
    first_byte_s: Optional[float]
    total_s: float
    http_status: int
    tokens: Optional[int]
    status: str          # "ok" | "empty" | "http_error" | "timeout"
    raw: dict


class BaseBackend:
    name = "base"

    def init(self, cfg: dict) -> None:
        raise NotImplementedError

    def run_text(self, prompt: str, image_path: Optional[str], max_tokens: int, timeout: float) -> BackendResult:
        raise NotImplementedError

    def close(self) -> None:
        pass


class LlamaOmniBackend(BaseBackend):
    """Target a running llama-omni-server. Uses /v1/stream/omni_init once per run
    then the custom prefill/decode protocol. For now only exercises the omni_init
    boot and uses a minimal text-only probe to surface the server is responsive.

    Measures what we can without implementing the full streaming client:
      - omni_init time (once, in init())
      - /health response time (per clip, as a "first-byte to a responsive server")

    This is intentionally minimal; it's enough to characterize engine health on
    any hardware. Richer TTFT/TTFA measurement requires implementing the full
    prefill/decode streaming client (deferred to Phase 4).
    """

    name = "llamacpp-omni"

    def __init__(self) -> None:
        self.endpoint: str = ""
        self.model_dir: str = ""
        self._init_s: Optional[float] = None

    def init(self, cfg: dict) -> None:
        self.endpoint = cfg["endpoint"].rstrip("/")
        self.model_dir = cfg.get("model_dir", "")
        if self.model_dir:
            payload = {
                "media_type": 2,
                "use_tts": True,
                "duplex_mode": False,
                "model_dir": self.model_dir,
                "tts_bin_dir": f"{self.model_dir}/tts",
                "tts_gpu_layers": 100,
                "token2wav_device": cfg.get("token2wav_device", "gpu:0"),
                "output_dir": cfg["output_dir"],
                "language": cfg.get("language", "en"),
                "vision_backend": cfg.get("vision_backend", "metal"),
            }
            t0 = time.perf_counter()
            try:
                self._post_json(f"{self.endpoint}/v1/stream/omni_init", payload, timeout=180)
                self._init_s = time.perf_counter() - t0
            except urllib.error.URLError as e:
                raise RuntimeError(f"omni_init failed against {self.endpoint}: {e}") from e

    @property
    def init_s(self) -> Optional[float]:
        return self._init_s

    def run_text(self, prompt: str, image_path: Optional[str], max_tokens: int, timeout: float) -> BackendResult:
        t0 = time.perf_counter()
        try:
            body = self._get(f"{self.endpoint}/health", timeout=timeout)
            total = time.perf_counter() - t0
            return BackendResult(
                text="",
                first_byte_s=total,
                total_s=total,
                http_status=200,
                tokens=None,
                status="ok",
                raw={"probe": "health", "body": body},
            )
        except urllib.error.HTTPError as e:
            return BackendResult("", None, time.perf_counter() - t0, e.code, None, "http_error", {"err": str(e)})
        except urllib.error.URLError as e:
            return BackendResult("", None, time.perf_counter() - t0, 0, None, "timeout", {"err": str(e)})

    @staticmethod
    def _post_json(url: str, payload: dict, timeout: float) -> str:
        data = json.dumps(payload).encode()
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read().decode()

    @staticmethod
    def _get(url: str, timeout: float) -> str:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.read().decode()


class CompletionBackend(BaseBackend):
    """Target any llama.cpp-style /completion or /v1/completions endpoint.

    Suitable for Colab PyTorch runs wrapped in a simple HTTP server, or for
    OpenAI-compatible endpoints. Streams are not required; we take the first
    full response and extract timings from the server's own timing block if
    present.
    """

    name = "completion"

    def __init__(self) -> None:
        self.endpoint = ""

    def init(self, cfg: dict) -> None:
        self.endpoint = cfg["endpoint"].rstrip("/")

    def run_text(self, prompt: str, image_path: Optional[str], max_tokens: int, timeout: float) -> BackendResult:
        payload = {"prompt": prompt, "n_predict": max_tokens, "stream": False}
        t0 = time.perf_counter()
        data = json.dumps(payload).encode()
        req = urllib.request.Request(
            f"{self.endpoint}/completion",
            data=data,
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read().decode()
                total = time.perf_counter() - t0
                parsed = json.loads(body) if body else {}
                text = parsed.get("content", "")
                timings = parsed.get("timings", {})
                tok = timings.get("predicted_n")
                return BackendResult(
                    text=text,
                    first_byte_s=timings.get("prompt_ms", 0) / 1000.0 if timings else None,
                    total_s=total,
                    http_status=r.status,
                    tokens=tok,
                    status="ok" if text else "empty",
                    raw=parsed,
                )
        except urllib.error.HTTPError as e:
            return BackendResult("", None, time.perf_counter() - t0, e.code, None, "http_error", {"err": str(e)})
        except urllib.error.URLError as e:
            return BackendResult("", None, time.perf_counter() - t0, 0, None, "timeout", {"err": str(e)})


_THINK_RE = re.compile(r"<think>.*?</think>\s*", re.DOTALL)
_PERF_RE = re.compile(
    r"(?P<phase>load time|prompt eval time|eval time|total time)\s*=\s*(?P<ms>[\d.]+)\s*ms"
    r"(?:\s*/\s*(?P<n>\d+)\s*(?:tokens|runs))?"
)
# The llama-completion chat template echoes:  user\n<prompt>\nassistant\n<answer>\n> EOF by user
_EOF_RE = re.compile(r"\n?>\s*EOF by user\s*$", re.MULTILINE)


def _strip_thinking(text: str) -> str:
    """Strip chat-template chrome + Qwen3 <think>...</think> + EOF marker.

    llama-completion echoes the entire chat so stdout looks like:
        user
        <prompt>
        assistant
        <optional <think>...</think>>
        <actual answer>
        > EOF by user
    We return only <actual answer>, stripped and with thinking removed.
    """
    # Cut off at the EOF marker if present.
    text = _EOF_RE.sub("", text)
    # If there's an "assistant" line, keep only what follows it.
    if "\nassistant\n" in text:
        text = text.rsplit("\nassistant\n", 1)[1]
    elif text.startswith("assistant\n"):
        text = text[len("assistant\n"):]
    # Drop <think>...</think> blocks.
    text = _THINK_RE.sub("", text)
    return text.strip()


def _parse_llama_perf(stderr: str) -> dict:
    """Pull the common_perf_print block that llama-completion emits.

    Returns dict with ms_load, ms_prompt_eval, ms_eval, ms_total, n_prompt, n_pred.
    Not all keys populate (mtmd-cli suppresses perf lines by default).
    """
    out: dict = {}
    for m in _PERF_RE.finditer(stderr):
        phase = m.group("phase")
        ms = float(m.group("ms"))
        n = int(m.group("n")) if m.group("n") else None
        key = {
            "load time": "ms_load",
            "prompt eval time": "ms_prompt_eval",
            "eval time": "ms_eval",
            "total time": "ms_total",
        }[phase]
        out[key] = ms
        if n is not None:
            if phase == "prompt eval time":
                out["n_prompt"] = n
            elif phase == "eval time":
                out["n_pred"] = n
    return out


class OmniCliBackend(BaseBackend):
    """Shell out to llama.cpp-omni's single-shot binaries.

    Text-only clips go to llama-completion (perf timings included in stderr).
    Image clips go to llama-mtmd-cli (final text includes Qwen3 <think> blocks,
    which we strip for scoring but keep in the raw dict).

    Each run is a fresh process, so cold-load cost (~12 s) is paid per clip.
    That's a feature for latency measurement, not a bug — the first clip gets
    labeled as the cold anchor, later clips show steady-state in ms_total -
    ms_load.
    """

    name = "omni-cli"

    def __init__(self) -> None:
        self.model_path: str = ""
        self.vision_mmproj: str = ""
        self.completion_bin: str = ""
        self.mtmd_bin: str = ""
        self.dyld_lib: str = ""

    def init(self, cfg: dict) -> None:
        self.model_path = cfg["model_path"]
        self.vision_mmproj = cfg["vision_mmproj"]
        home = str(Path.home())
        self.completion_bin = cfg.get(
            "completion_bin", f"{home}/dev/llama.cpp-omni/build/bin/llama-completion"
        )
        self.mtmd_bin = cfg.get(
            "mtmd_bin", f"{home}/dev/llama.cpp-omni/build/bin/llama-mtmd-cli"
        )
        self.dyld_lib = cfg.get("dyld_lib", f"{home}/dev/llama.cpp-omni/build/bin")
        for p in (self.model_path, self.vision_mmproj, self.completion_bin, self.mtmd_bin):
            if not Path(p).exists():
                raise FileNotFoundError(f"omni-cli backend: missing {p}")

    def run_text(
        self,
        prompt: str,
        image_path: Optional[str],
        max_tokens: int,
        timeout: float,
    ) -> BackendResult:
        env = os.environ.copy()
        env["DYLD_LIBRARY_PATH"] = self.dyld_lib
        if image_path:
            abs_image = str(Path(image_path).expanduser().resolve())
            cmd = [
                self.mtmd_bin,
                "-m", self.model_path,
                "--mmproj", self.vision_mmproj,
                "--image", abs_image,
                "-p", prompt,
                "-n", str(max_tokens),
                "--temp", "0.0",
            ]
        else:
            cmd = [
                self.completion_bin,
                "-m", self.model_path,
                "-p", prompt,
                "-n", str(max_tokens),
                "--temp", "0.0",
            ]
        t0 = time.perf_counter()
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env)
        except subprocess.TimeoutExpired as e:
            return BackendResult(
                text="",
                first_byte_s=None,
                total_s=time.perf_counter() - t0,
                http_status=0,
                tokens=None,
                status="timeout",
                raw={"cmd": cmd, "err": str(e)},
            )
        total = time.perf_counter() - t0
        raw_stdout = r.stdout or ""
        stripped = _strip_thinking(raw_stdout)
        perf = _parse_llama_perf(r.stderr or "")
        first_byte_s = perf.get("ms_prompt_eval", None)
        if first_byte_s is not None:
            first_byte_s = first_byte_s / 1000.0
        return BackendResult(
            text=stripped,
            first_byte_s=first_byte_s,
            total_s=total,
            http_status=0 if r.returncode == 0 else r.returncode,
            tokens=perf.get("n_pred"),
            status="ok" if stripped else ("empty" if r.returncode == 0 else "exit_nonzero"),
            raw={
                "cmd": cmd,
                "returncode": r.returncode,
                "raw_stdout": raw_stdout,
                "stderr_tail": (r.stderr or "")[-2500:],
                "perf": perf,
            },
        )


def make_backend(name: str) -> BaseBackend:
    if name == "llamacpp-omni":
        return LlamaOmniBackend()
    if name == "completion":
        return CompletionBackend()
    if name == "omni-cli":
        return OmniCliBackend()
    raise ValueError(f"unknown backend: {name}. known: llamacpp-omni, completion, omni-cli")
