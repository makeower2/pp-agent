# Autopilot — automatic weekly checks · Autopilot — automatické týdenní kontroly

**[🇨🇿 Česky](#česky)** · **[🇬🇧 English](#english)**

## Česky
**Cíl:** projekt se kontroluje sám a návrhy ti přijdou bez zadání. **Jak to funguje:** Claude Code nemůže začít mluvit sám od sebe, když nic neběží. Proto PP-Agent využívá plánované úlohy, které spustí kontrolu za tebe.

1. Při **prvním** otevření projektu s PP-Agentem se tě Claude jednou zeptá: „Mám tenhle projekt automaticky kontrolovat každé pondělí v 8:30?“ Odpovíš ano/ne. Na „ne“ se už nezeptá.
2. Po „ano“ vytvoří plánovanou úlohu **v desktopové aplikaci Claude** (sekce *Scheduled*). Bez aplikace připraví definici pro cron / systemd / GitHub Actions a ukáže ti, jak ji zapnout (sám ji neinstaluje).
3. Každé pondělí úloha sama: zjistí soubory změněné od minula, spustí kontrolu tajných údajů, kódu a závislostí, ověří nálezy, spustí testy projektu a napíše shrnutí s nejdůležitějšími návrhy. Plný report uloží mimo projekt (`~/.claude/plugins/data/pp-agent-pp-agent/reports/`).

**Rozsah (`autopilot.scope`):** `safe-fix` (výchozí) smí opravit jen jistě bezpečné věci: doplnit `.gitignore`, opravit potvrzený nález, pokud je oprava mechanická, má do 10 řádků a testy procházejí před i po. `report-only` nezmění žádný soubor. V obou případech platí: **nic nekomituje, nepushuje, nemaže, nemění závislosti ani produkční data**; změny zůstanou jako necommitnuté k tvé kontrole.

**Poctivě o mezích:** úloha běží jen když je aplikace zapnutá a počítač vzhůru (zmeškané se spustí při dalším startu aplikace, starší než 7 dní se přeskočí). Každý běh spotřebuje tokeny. Je to dobrovolné: bez tvého „ano“ se nic neplánuje.

**Ovládání:** napiš „vypni automatické kontroly“ / „zapni automatické kontroly“, nebo `/pp-agent:autopilot on|off|status`. Nastavení: `autopilot.cron`, `autopilot.scope`, `autopilot.offer_once` (vypne nabídku).

## English
**Goal:** your project gets checked by itself and suggestions reach you without you asking. **How:** Claude Code cannot start talking by itself when nothing is running, so PP-Agent uses scheduled tasks to run the check for you.

1. On the **first** session in a project with PP-Agent, Claude asks once: "Should I check this project automatically every Monday at 08:30?" You answer yes/no. After "no" it never asks again.
2. After "yes" it creates a scheduled task **in the Claude desktop app** (*Scheduled*). Without the app it prepares a cron / systemd / GitHub Actions definition and shows how to enable it (it never installs it itself).
3. Every Monday the task by itself: finds files changed since last time, runs the secret / code / dependency checks, verifies findings, runs the project's tests and writes a summary with the top suggestions. The full report is saved outside the project (`~/.claude/plugins/data/pp-agent-pp-agent/reports/`).

**Scope (`autopilot.scope`):** `safe-fix` (default) may fix only clearly safe things: add `.gitignore` entries, fix a confirmed finding when the change is mechanical, ≤10 lines and tests pass before and after. `report-only` changes no file. Either way: **it never commits, pushes, deletes, changes dependencies or touches production data**; edits stay uncommitted for you to review.

**Honest limits:** the task runs only while the app is open and the computer awake (missed runs start at next launch; runs over 7 days late are skipped). Each run uses tokens. It is opt-in: nothing is scheduled without your "yes".

**Control:** say "turn off automatic checks" / "turn on automatic checks", or `/pp-agent:autopilot on|off|status`. Settings: `autopilot.cron`, `autopilot.scope`, `autopilot.offer_once` (disables the offer).
