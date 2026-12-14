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


def make_backend(name: str) -> BaseBackend:
    if name == "llamacpp-omni":
        return LlamaOmniBackend()
    if name == "completion":
        return CompletionBackend()
    raise ValueError(f"unknown backend: {name}. known: llamacpp-omni, completion")
