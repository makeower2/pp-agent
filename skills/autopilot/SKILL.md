---
name: autopilot
description: Turn on, turn off or inspect PP-Agent's automatic weekly project check (runs by itself, sends suggestions). Use when the user answers PP-Agent's autopilot offer (yes or no) or asks for automatic/scheduled/regular checks.
argument-hint: "[on | off | status]"
---
# /pp-agent:autopilot

Request: $ARGUMENTS (a yes/no answer to the offer counts as on/off)

Helper prefix (`$PP` below): `CLAUDE_PLUGIN_DATA="${CLAUDE_PLUGIN_DATA}" python3 "${CLAUDE_PLUGIN_ROOT}/scripts/pp.py"`

**Status:** `$PP autopilot status`.
**No / decline:** `$PP autopilot decline` — say OK, it will not ask again; can be enabled any time with "turn on automatic checks".
**Yes / on:**
1. Tell the user in 3 lines exactly what will happen: weekly (default Monday 08:30 local time) run for THIS project folder; reads files, runs the project's own tests, may apply only safe test-covered fixes (scope `safe-fix`, default) or nothing (`report-only`), never commits/pushes/deletes; uses tokens; runs only while the app/computer is on (the desktop app runs missed tasks on next launch). Let them change day/time or choose `report-only`.
2. Get the self-contained run prompt: `$PP autopilot prompt --project "<project folder>" --scope <scope>`.
3. Create the schedule, in this order of preference:
   a. If a scheduled-tasks tool is available (Claude desktop app: `create_scheduled_task`), create one: `taskId` `pp-agent-autopilot-<project-name>`, the prompt from step 2, `cronExpression` (5 fields, local time), a short description. If it is refused or unavailable, go to b.
   b. Otherwise generate an OS/CI definition: `$PP schedule --name pp-autopilot --prompt "<prompt>" --cron "<cron>" --project "<project folder>" --scope read-only` and show it. NEVER install it yourself; give the exact steps and let the user do it.
4. Record it: `$PP autopilot enable --project "<project folder>" --cron "<cron>" --scope <scope> --backend <app-scheduled-task|external>`.
5. Offer to run the first check right now (do not make the user wait until Monday): if a `run_scheduled_task` tool is available, run the task you just created; otherwise run the prompt from step 2 yourself in this session.
6. Say how to switch it off ("turn off automatic checks" → `$PP autopilot disable --project "<folder>"` and delete/disable the scheduled task).
**Off:** disable as above, and delete or pause the scheduled task if you created one.
Be honest: it is opt-in, each run costs tokens, nothing runs while the computer/app is off.
