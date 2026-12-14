"""Test harness for MiniCPM-o avatar eval.

Two modes on one code path:
  offline  — feeds clips without real-time pacing; scores output JSON for Phase 4 rubrics.
  latency  — feeds clips at wall-clock speed; records ms-precise event timestamps.

Backends are pluggable (see harness/backends.py). Results go to results/raw/<run_id>/.
"""
