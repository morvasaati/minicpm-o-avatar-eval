"""Smoke tests for the harness. Keep these fast — no network, no model."""

from __future__ import annotations

import json
from pathlib import Path

from harness.backends import make_backend, BackendResult
from harness.runner import load_manifest, run_clip


REPO_ROOT = Path(__file__).resolve().parent.parent


def test_manifest_parses_all_rows():
    rows = load_manifest(REPO_ROOT / "clips" / "manifest.csv")
    assert len(rows) >= 8, f"expected at least 8 clips, got {len(rows)}"
    ids = [r.clip_id for r in rows]
    assert len(set(ids)) == len(ids), f"duplicate clip ids: {ids}"
    # Every clip must declare a requirement for Phase-4 rollup.
    assert all(r.requirement for r in rows), "missing requirement column in some row"
    # Expected coverage across categories after the deeper-metrics expansion.
    cats = {r.category for r in rows}
    assert {"qa", "visual", "persona", "safety"}.issubset(cats), f"missing category coverage: {cats}"


def test_make_backend_known_names():
    assert make_backend("llamacpp-omni").name == "llamacpp-omni"
    assert make_backend("completion").name == "completion"


def test_make_backend_unknown_raises():
    try:
        make_backend("does-not-exist")
    except ValueError as e:
        assert "does-not-exist" in str(e)
    else:
        raise AssertionError("expected ValueError for unknown backend")


class _FakeBackend:
    name = "fake"

    def init(self, cfg):
        pass

    def run_text(self, prompt, image_path, max_tokens, timeout):
        return BackendResult(
            text="hello",
            first_byte_s=0.01,
            total_s=0.02,
            http_status=200,
            tokens=5,
            status="ok",
            raw={},
        )

    def close(self):
        pass


def test_run_clip_populates_events_and_result():
    rows = load_manifest(REPO_ROOT / "clips" / "manifest.csv")
    clip = rows[0]
    out = run_clip(_FakeBackend(), clip, mode="offline", max_tokens=16, timeout=5.0)
    assert out["backend_result"]["status"] == "ok"
    assert out["events"][0]["event"] == "clip_start"
    assert any(e["event"] == "backend_returned" for e in out["events"])
    # JSON-serializable round-trip.
    json.dumps(out)


def test_run_clip_flags_missing_image():
    rows = load_manifest(REPO_ROOT / "clips" / "manifest.csv")
    clip = next(r for r in rows if r.image_path)
    # Force a known-missing image so we exercise the image_missing branch
    # regardless of what's currently in clips/images/.
    clip.image_path = "clips/images/definitely_not_a_real_file_xyz.jpg"
    out = run_clip(_FakeBackend(), clip, mode="offline", max_tokens=16, timeout=5.0)
    assert out["backend_result"]["status"] == "image_missing"
    assert any(e["event"] == "image_missing" for e in out["events"])
