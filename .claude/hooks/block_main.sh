#!/usr/bin/env bash
# PreToolUse hook (Bash): block commits and pushes on main, and pushes to main from any branch.
# Exit code 2 blocks the tool call and shows the message to Claude.

input=$(cat)
cmd=$(printf '%s' "$input" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("tool_input",{}).get("command",""))' 2>/dev/null)

case "$cmd" in
  *"git commit"*|*"git push"*) ;;
  *) exit 0 ;;
esac

branch=$(git -C "${CLAUDE_PROJECT_DIR:-.}" rev-parse --abbrev-ref HEAD 2>/dev/null)
if [ "$branch" = "main" ] || [ "$branch" = "master" ]; then
  echo "Blocked: don't commit or push on '$branch'. Create a phase branch (phase-N-<name>) and open a PR." >&2
  exit 2
fi

if printf '%s' "$cmd" | grep -Eq 'git push.*[[:space:]](main|HEAD:main|[^[:space:]]*:main)([[:space:]]|$)'; then
  echo "Blocked: don't push to main. Push the phase branch and open a PR." >&2
  exit 2
fi

exit 0
