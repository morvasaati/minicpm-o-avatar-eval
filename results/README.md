# Results

Every number in the report must come from a file here.

```
results/
├── raw/        # per-clip harness logs (gitignored; small samples only if needed)
├── latency/    # per-turn CSVs and summary.csv
├── scores/     # scorer JSON output
├── charts/     # PNG charts used in the report
└── summary.csv # one row per requirement: value, type (measured/projected), hardware, source file
```

Naming: `<metric>_<system>_<run_id>.<ext>`, e.g. `latency_minicpm-int4_2026-12-14_colab-t4.csv`.
