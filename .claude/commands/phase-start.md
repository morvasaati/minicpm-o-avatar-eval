---
description: Start working on a phase - load its plan and current status, then propose tasks in plan mode
argument-hint: <phase number 0-7>
---

We're starting Phase $ARGUMENTS.

1. Read `docs/STATUS.md` and the Phase $ARGUMENTS section of `docs/plan.md`. Don't read other docs unless needed.
2. Make sure we're on a branch named `phase-$ARGUMENTS-<short-name>`. If not, propose the branch name and create it after I approve.
3. Propose a task list for this phase:
   - which tasks go to subagents (`researcher`, `scorer`, `critic`) and which stay in the main session
   - which skills apply
   - the expected output files
4. Wait for my approval before writing any code or files.
