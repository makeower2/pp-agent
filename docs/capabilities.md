# What PP-Agent can do · Co PP-Agent umí

**[🇨🇿 Česky](#česky)** · **[🇬🇧 English](#english)**

---

## Česky

PP-Agent je rozšíření (plugin) pro Claude Code. Napíšeš běžnou větu a Claude sám zvolí **nejmenší potřebnou sadu specializovaných agentů**, zadá jim práci, zkontroluje výsledky a vrátí jednu odpověď. Slash příkazy jsou jen volitelné zkratky.

### 1. Co dělá samo (bez příkazů)
| Kdy | Co se stane | Spotřeba tokenů |
|---|---|---|
| Začátek relace | Zkontroluje soubory změněné od minulé relace (tajné údaje, rizikový kód). Při vážném nálezu to Claude zmíní v první odpovědi. | skript = 0; krátké shrnutí jen při nálezu |
| Po každé úpravě souboru | Zkontroluje upravený soubor; Claude opraví nalezený klíč či zranitelnost. | skript = 0 |
| Každý netriviální požadavek | Claude ho sám nasměruje přes PP-Agent na správné agenty. | jen nezbytní agenti |
| Rizikový příkaz / zápis klíče | Požádá o potvrzení (smazání `/` nebo `~`, force push, `reset --hard`, `curl | sh`, destruktivní SQL, publikace, infrastruktura, zápis vypadající jako skutečný klíč). | 0 |
| Před každým promptem | Hlídá limity tokenů/nákladů, pokud je nastavíš. | 0 |

### 2. Specializovaní agenti (21)
Research · Creative Intelligence · Business Intelligence · Pricing Advisor · Marketing AI · Voucher Designer · Security · Software Architect · Developer · Code Auditor · Testing & QA · UI/UX Designer · Data Intelligence · Document Creator · SEO & Website Intelligence · Database Intelligence · Performance Optimizer · Integration · Automation · Project Manager · Learning & Adaptation.
Každý má jasnou roli, vlastní nástroje (nejmenší nutná oprávnění) a omezení. Analytičtí agenti nemají právo zapisovat soubory. Přehled: [agents.md](agents.md).

### 3. Konkrétní schopnosti
**Bezpečnost** (`/pp-agent:security`, `/pp-agent:audit`)
- Detekce API klíčů, tokenů, hesel a privátních klíčů ve stromu souborů **i v historii gitu** (hodnoty se nikdy nevypisují celé).
- Kontrola `.gitignore`, sledovaných citlivých souborů (`.env`, `*.pem`…).
- Heuristiky zranitelností: SQL injection, XSS, SSRF, CSRF, vypnuté TLS, `eval`, path traversal, slabá kryptografie, CORS, JWT bez ověření, injekce v GitHub Actions a další.
- Offline kontrola závislostí (nepřipnuté verze, chybějící lockfile, instalační skripty, Docker bez non-root uživatele).
- Report podle závažnosti Critical/High/Medium/Low/Informational; u každého nálezu popis, umístění, důkaz, dopad, oprava, stav ověření.
- Při úniku klíče doporučí nejdřív rotaci. Neslibuje, že klíč ochrání před procesem, který ho potřebuje.

**Výzkum a web** (`/pp-agent:research`, `competitor`)
- Vyhledávání a porovnání zdrojů; u každého tvrzení zdroj a datum ověření, rozlišení FAKT / ODHAD / HYPOTÉZA.
- Snímky veřejných stránek se sledováním změn a cen v čase. Respektuje robots.txt, nepřekonává přihlášení ani CAPTCHA, blokuje interní adresy.

**Business, ceny, marketing, kreativita** (`business`, `pricing`, `marketing`, `creative`)
- Scénáře (nízký/základní/vysoký), jednotková ekonomika, marže, ROI, bod zvratu – všechny odhady označené jako odhad.
- Cenové modely, balíčky, slevy; konkurenční ceny s datem.
- Texty reklam, příspěvky, newslettery, kampaně; více variant lišících se úhlem, ne jen slovy.
- Kreativní návrhy se skutečnou kritikou a výběrem; první nápad není automaticky vítěz.

**Vouchery** (`/pp-agent:voucher`) – skutečné soubory **PNG, JPG, PDF**, velikosti A4, A5 a digitální; typy dárkový, slevový, věrnostní, sezónní; unikátní kódy s kontrolním znakem; evidence platnosti a uplatnění (CSV); QR kód po `pip install segno`.

**Vývoj** (`developer`, `architect`, `code`, `test`, `design`, `database`, `performance`, `data`, `documents`, `seo`, `project`)
implementace a opravy s ověřením testy; návrh architektury s rozhodovacím záznamem; revize kódu jen změněných souborů; psaní a spouštění testů; UI/UX a přístupnost; návrhy schémat, dotazů a migrací (nikdy nad produkční databází); měření výkonu před/po; analýza dat bez změny zdroje; dokumenty a reporty; SEO audit; plánování úkolů.

**Automatizace a integrace** (`automate`, `integrate`) – generuje definice pro cron / systemd / GitHub Actions s explicitním seznamem povolených nástrojů a limitem kroků (nic neinstaluje samo); navrhuje integrace API, webhooků a MCP s uvedením nákladů a toho, jaká data opouštějí počítač.

### 4. Úspora tokenů
Režimy **MAXIMUM_ECONOMY**, **BALANCED** (výchozí), **QUALITY**, **ADAPTIVE** (liší se počtem agentů, hloubkou a ověřováním). Dále: líné načítání modulů (stálý kontext asi 1 000 tokenů, odhad), práce skriptů místo modelu, cache s platností, analýza jen změněných souborů, jeden agent na jednoduché úkoly, limity (denní/měsíční tokeny a náklady, paralelní agenti…).
**Dashboard** (`/pp-agent:report usage`): skutečné input/output tokeny, cache read/creation, počet volání, po dnech, modelech a hlavní vlákno vs. podagenti – z transkriptů Claude Code. Náklady jsou odhad z ceníku, který si vyplníš.

### 5. Nastavení
`/pp-agent:settings` – režim, limity, zapnutí/vypnutí modulů, cache, bezpečnostní pravidla, rozsah automatických kontrol. Citlivé hodnoty se do konfigurace neukládají. [configuration.md](configuration.md)

### 6. Co PP-Agent NEUMÍ / meze
- Nepřepíná automaticky model (to děláš ty přes `/model`); režimy mění počet agentů a hloubku.
- Neběží na pozadí, když je Claude Code zavřený; opakované úlohy vyžadují externí plánovač, který nastavíš ty.
- Bezpečnostní kontroly jsou heuristiky, nálezy je třeba ověřit; nehledají CVE (použij `pip-audit`, `npm audit`, `osv-scanner`).
- Dashboard nezná spotřebu podle modulů ani samostatná API volání mimo Claude Code.
- Integrace a MCP jsou „připravené“, dokud je neotestuješ se svými přístupy.
- Oprávnění Claude Code se neobcházejí: úpravy souborů a příkazy se dál potvrzují podle tvého nastavení.
- Živé chování agentů zatím nebylo měřeno benchmarkem. Podrobný stav: [status.md](status.md).

---

## English

PP-Agent is a plugin for Claude Code. You write a normal sentence and Claude picks the **smallest necessary set of specialist agents**, hands them the work, checks the results and returns one answer. Slash commands are optional shortcuts.

### 1. What it does on its own (no commands)
| When | What happens | Token cost |
|---|---|---|
| Session start | Scans files changed since the last session (secrets, risky code). On a serious finding Claude mentions it in its first reply. | script = 0; short summary only on findings |
| After every file edit | Scans the edited file; Claude fixes a found credential or vulnerability. | script = 0 |
| Every non-trivial request | Claude routes it through PP-Agent to the right agents by itself. | only necessary agents |
| Risky command / key write | Asks for confirmation (deleting `/` or `~`, force push, `reset --hard`, `curl | sh`, destructive SQL, publishing, infrastructure changes, writes that look like a real credential). | 0 |
| Before each prompt | Watches token/cost limits if you set them. | 0 |

### 2. Specialist agents (21)
Research · Creative Intelligence · Business Intelligence · Pricing Advisor · Marketing AI · Voucher Designer · Security · Software Architect · Developer · Code Auditor · Testing & QA · UI/UX Designer · Data Intelligence · Document Creator · SEO & Website Intelligence · Database Intelligence · Performance Optimizer · Integration · Automation · Project Manager · Learning & Adaptation.
Each has a defined role, its own tools (least privilege) and limits. Analysis agents cannot write files. Overview: [agents.md](agents.md).

### 3. Concrete capabilities
**Security** (`/pp-agent:security`, `/pp-agent:audit`)
- Detects API keys, tokens, passwords and private keys in the file tree **and in git history** (values are never printed in full).
- Checks `.gitignore` and tracked sensitive files (`.env`, `*.pem`…).
- Vulnerability heuristics: SQL injection, XSS, SSRF, CSRF, disabled TLS, `eval`, path traversal, weak crypto, CORS, unverified JWT, GitHub Actions injection and more.
- Offline dependency hygiene (unpinned versions, missing lockfile, install scripts, Docker running as root).
- Severity-ranked report (Critical/High/Medium/Low/Informational); each finding has description, location, evidence, impact, fix and verification status.
- On a leaked key it recommends rotation first. It does not claim to protect a key from the process that needs it.

**Research & web** (`/pp-agent:research`, `competitor`)
- Search and source comparison; each claim carries a source and verification date, labelled FACT / ESTIMATE / HYPOTHESIS.
- Snapshots of public pages with change and price tracking over time. Respects robots.txt, never bypasses logins or CAPTCHAs, blocks internal addresses.

**Business, pricing, marketing, creativity** (`business`, `pricing`, `marketing`, `creative`)
- Low/base/high scenarios, unit economics, margins, ROI, break-even — every projection labelled an estimate.
- Price models, bundles, discounts; competitor prices with dates.
- Ad copy, posts, newsletters, campaigns; variants that differ in angle, not just wording.
- Creative options with genuine critique and a pick; the first idea is never the automatic winner.

**Vouchers** (`/pp-agent:voucher`) – real **PNG, JPG, PDF** files in A4, A5 and digital sizes; gift, discount, loyalty and seasonal types; unique codes with a check character; validity/redemption registry (CSV); QR codes after `pip install segno`.

**Development** (`developer`, `architect`, `code`, `test`, `design`, `database`, `performance`, `data`, `documents`, `seo`, `project`)
implementation and fixes verified by running tests; architecture decision records; review of changed files only; writing and running tests; UI/UX and accessibility; schema, query and migration proposals (never against a production database); before/after performance measurement; data analysis that never alters the source; documents and reports; SEO audit; task planning.

**Automation & integration** (`automate`, `integrate`) – generates cron / systemd / GitHub Actions definitions with an explicit tool allowlist and turn limit (installs nothing itself); designs API, webhook and MCP integrations stating costs and what data leaves your machine.

### 4. Token savings
Modes **MAXIMUM_ECONOMY**, **BALANCED** (default), **QUALITY**, **ADAPTIVE** (differ in agent count, depth and verification). Also: lazy-loaded modules (always-on context about 1,000 tokens, estimate), scripts instead of the model, TTL cache, changed-files-only analysis, a single agent for simple tasks, limits (daily/monthly tokens and cost, parallel agents…).
**Dashboard** (`/pp-agent:report usage`): real input/output tokens, cache read/creation, call counts, by day, by model, main thread vs subagents — parsed from Claude Code transcripts. Cost is an estimate from a price table you fill in.

### 5. Settings
`/pp-agent:settings` – mode, limits, switching modules on/off, cache, security rules, scope of automatic checks. Secrets are never stored in config. [configuration.md](configuration.md)

### 6. What PP-Agent can NOT do / limits
- It does not switch models automatically (you use `/model`); modes change agent count and depth.
- It does not run in the background while Claude Code is closed; recurring jobs need an external scheduler you set up.
- Security checks are heuristics that need verification; no CVE lookup (use `pip-audit`, `npm audit`, `osv-scanner`).
- The dashboard cannot attribute usage per module, nor standalone API calls made outside Claude Code.
- Integrations and MCP stay "prepared" until you test them with your credentials.
- Claude Code permissions are never bypassed: file edits and commands are still confirmed per your settings.
- Live agent behaviour has not been benchmarked yet. Detailed state: [status.md](status.md).
