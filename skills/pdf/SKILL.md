---
name: pdf
description: Turn any PP-Agent advice, report, analysis or plan into a readable PDF file saved on disk. Use proactively whenever you give the user advice, findings, suggestions, a plan, a price list or any multi-point answer, unless they said no PDF.
argument-hint: "[what to put in the PDF] (optional)"
---
# /pp-agent:pdf

Goal: the user gets every substantial answer as a PDF, without asking.

1. Write the content as clean Markdown (`# title`, `##` sections, lists, `| tables |`, `> notes`, ``` code ```). Same language as the user. Keep FACT / ESTIMATE / HYPOTHESIS labels. Never put full secrets in it (the tool also removes lines that look like secrets).
2. Save it and convert in one step (output goes to `pp-agent-reports/` in the project unless `output.pdf_dir` is set):
   `printf '%s' "<markdown>" | CLAUDE_PLUGIN_DATA="${CLAUDE_PLUGIN_DATA}" python3 "${CLAUDE_PLUGIN_ROOT}/scripts/pp.py" pdf - --out "<folder>/<short-name>.pdf" --title "<title>"` (for long text write a `.md` file first and pass its path).
3. Tell the user the full path of the PDF and give a 2-3 line summary in chat; the PDF holds the details. If the tool prints a fonts note about diacritics, say so.
4. Skip the PDF only for one-line answers or when `output.pdf_reports` is false or the user declined.
