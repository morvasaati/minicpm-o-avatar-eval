#!/usr/bin/env bash
# PostToolUse hook (Edit/Write): after Python edits in harness/, eval/ or baseline/, run ruff and pytest.
# Exit code 2 reports failures back to Claude so it fixes them.

input=$(cat)
path=$(printf '%s' "$input" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("tool_input",{}).get("file_path",""))' 2>/dev/null)

case "$path" in
  *harness/*.py|*eval/*.py|*baseline/*.py) ;;
  *) exit 0 ;;
esac

cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0

if command -v ruff >/dev/null 2>&1; then
  if ! ruff check "$path" >&2; then
    echo "ruff found issues in $path" >&2
    exit 2
  fi
fi

if command -v pytest >/dev/null 2>&1 && [ -d tests ]; then
  pytest -q tests >&2
  rc=$?
  # 5 = no tests collected yet; not a failure.
  if [ "$rc" -ne 0 ] && [ "$rc" -ne 5 ]; then
    echo "Tests failing after editing $path" >&2
    exit 2
  fi
fi

exit 0
