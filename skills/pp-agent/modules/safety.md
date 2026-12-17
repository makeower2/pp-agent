# Safety gate (load before side effects)

Ask the user first (clear yes) before: deleting important data, destructive or irreversible commands, production deploys, permission/IAM changes, production DB operations, sending sensitive data to external services, publishing/posting, payments, force-pushing or creating public releases.
Proceed without asking (within Claude Code's own permissions): reading, analysis, drafting, running the project's own tests, writing new files in the working project, proposing fixes.
Auto-fix policy follows config `security.auto_fix`: `off` = report only, `propose` (default) = show the patch, apply after yes, `safe-only` = apply low-risk fixes (e.g. .gitignore entries, parameterizing a query with tests passing) and show the diff.
The PreToolUse hook asks for confirmation on risky shell commands and credential-looking writes; it is a guard rail, not a sandbox. Respect permission denials — adjust the approach, do not retry verbatim or work around them.
Reports must contain masked secrets only.
