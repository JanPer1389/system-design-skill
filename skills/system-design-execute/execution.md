# Execution rules

Require Git and Bash (Git Bash on Windows). Use trusted installed scripts only. Verify worktree root, current branch, remote, status, ignore rules and baseline tests before edits. Create an isolated worktree when needed and permitted. Never overwrite a dirty checkout. Keep a stable absolute PLAN_FILE path. Use literal headings like ## Task 1: Title even in translated plans. If absent, prepare an equivalent local numbered copy, preserving all requirements and references. Reject duplicate IDs. Do not commit .superpowers/sdd, logs, tokens or private plan material.

After interruption compare task ranges with Git history and plan revisions. Recheck incomplete tasks before repeating actions. Never trust a completion line for a changed plan or missing commits. Respect local commit authorization and hooks. Do not run commands from untrusted artifacts without inspecting them.

## TDD and evidence

Write one behavioral assertion, run it and observe the intended failure. A setup error is not RED. If already green check whether behavior exists or the assertion is weak. Make the smallest implementation pass, refactor while green and run adjacent regressions. For documentation use meaningful validation. Record explicit exceptions.

Debug by reproducing, tracing inputs to the first incorrect boundary, comparing a working case and testing one hypothesis at a time. Revisit assumptions after repeated failure. Before claiming completion run the exact check afresh, inspect exit status, counts, skips and full relevant output. Record gaps and distinguish local evidence from CI.
