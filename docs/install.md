# Installation guide · Návod k instalaci

**[🇨🇿 Česky](#česky)** · **[🇬🇧 English](#english)**

---

## Česky

### 0. Co potřebuješ
| Požadavek | Poznámka |
|---|---|
| **Claude Code** ≥ 2.1.323 | Návod k instalaci: oficiální dokumentace https://code.claude.com/docs. Ověř: `claude --version` |
| Přihlášení do Claude Code | Předplatné Claude, nebo Anthropic Console (API). Při prvním spuštění `claude` si vybereš způsob přihlášení. |
| **Python ≥ 3.10** jako `python3` | Ověř: `python3 --version`. Plugin používá jen standardní knihovnu. |
| **git** | Pro stažení z GitHubu a kontrolu historie. |
| *Volitelně* Pillow, segno | Pillow = vouchery (PNG/JPG/PDF), segno = QR kódy ve voucherech. |

Pokud po zadání `claude` dostaneš „příkaz nebyl nalezen“, ale Claude Code máš nainstalovaný (typicky v `~/.local/bin`), přidej složku do `PATH`:
```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc && source ~/.bashrc
```

### 1. Varianta A – instalace přes marketplace (doporučeno)
```bash
claude plugin marketplace add makeower2/pp-agent
claude plugin install pp-agent@pp-agent
```
Pak spusť `claude` v libovolném projektu. Plugin se načte sám. Ověření: `claude plugin list` musí ukázat `pp-agent`.

Uvnitř běžící relace můžeš po instalaci použít `/reload-plugins`.

### 2. Varianta B – stažení z GitHubu (git clone) a spuštění z disku
```bash
git clone https://github.com/makeower2/pp-agent.git ~/projekty/pp-agent
claude --plugin-dir ~/projekty/pp-agent
```
`--plugin-dir` načte plugin jen pro tuto relaci (vhodné pro zkoušení a vývoj). Při každém spuštění ho musíš zadat znovu. Pro trvalou instalaci použij variantu A, nebo lokální marketplace:
```bash
claude plugin marketplace add ~/projekty/pp-agent
claude plugin install pp-agent@pp-agent
```

### 3. Varianta C – stažení ZIP bez gitu
1. Otevři https://github.com/makeower2/pp-agent → zelené tlačítko **Code** → **Download ZIP**.
2. Rozbal do složky, např. `~/projekty/pp-agent` (uvnitř musí být přímo `.claude-plugin/`, `skills/`, `agents/`; pokud vznikla vnořená složka, použij tu vnitřní).
3. Spusť jako ve variantě B.

### 4. Volitelné knihovny (vouchery, QR)
```bash
python3 -m pip install pillow segno
```
(Příkaz `pip` nemusí existovat; `python3 -m pip` je spolehlivější. Na Debian/Ubuntu může být nutné `sudo apt install python3-pip`, případně použít virtuální prostředí.)
Bez Pillow nefungují vouchery, bez segno se voucher vytvoří bez QR kódu (skript to výslovně oznámí).

### 5. Ověření, že to běží
```bash
cd ~/projekty/pp-agent    # jen u varianty B/C
python3 scripts/pp.py validate-plugin
python3 -m unittest discover -s tests -t .
claude plugin validate .
```
V relaci Claude Code pak napiš běžnou větu, např. „projdi tenhle projekt a najdi bezpečnostní problémy“. Claude by měl sám použít skill `pp-agent` a agenta `pp-agent:security`. Nic psát jako příkaz nemusíš; `/pp-agent:…` příkazy jsou volitelná zkratka.

### 6. Aktualizace
```bash
claude plugin marketplace update pp-agent
claude plugin update pp-agent@pp-agent
```
U varianty B: `git -C ~/projekty/pp-agent pull`.

### 7. Nastavení a vypnutí částí
```bash
python3 ~/projekty/pp-agent/scripts/pp.py config show
python3 ~/projekty/pp-agent/scripts/pp.py config mode MAXIMUM_ECONOMY
```
Nebo v relaci: `/pp-agent:settings …`. Přehled klíčů: [configuration.md](configuration.md). Automatické kontroly vypneš: `autonomy.auto_checks.session_start_scan` / `post_edit_scan` = `false`, automatické směrování úkolů: `autonomy.auto_route` = `false`.
(Při instalaci přes marketplace leží skripty v adresáři pluginu pod `~/.claude/plugins/`; nejjednodušší je nastavovat přes `/pp-agent:settings`.)

### 8. Odinstalace
```bash
claude plugin uninstall pp-agent
claude plugin marketplace remove pp-agent
```
Data pluginu (konfigurace, cache) jsou v `~/.claude/plugins/data/` a odstraní se s pluginem.

### 9. Řešení potíží
| Problém | Řešení |
|---|---|
| `claude: příkaz nebyl nalezen` | Přidej `~/.local/bin` do `PATH` (viz výše) nebo spusť celou cestou. |
| `Not logged in` | Spusť `claude` interaktivně a přihlas se. |
| `<cesta>` hlásí chybu syntaxe | Do příkazu se píše skutečná cesta, ne zástupný text v lomených závorkách. |
| Hooky nefungují | Zkontroluj `python3 --version` (≥ 3.10) a že `python3` je v `PATH`. Na Windows není plugin testován. |
| Vouchery: `No module named PIL` | `python3 -m pip install pillow` |
| Plugin se nenačetl | `claude plugin validate <cesta>` a `/reload-plugins`. |

Co se děje s tvými daty: žádná telemetrie, žádné skryté síťové požadavky (síť používá jen webová analýza, když ji spustíš). Podrobně: [security.md](security.md).

---

## English

### 0. Requirements
| Requirement | Note |
|---|---|
| **Claude Code** ≥ 2.1.323 | Install guide: official docs https://code.claude.com/docs. Check: `claude --version` |
| Claude Code login | Claude subscription or Anthropic Console (API). First `claude` run asks you to choose. |
| **Python ≥ 3.10** as `python3` | Check: `python3 --version`. Standard library only. |
| **git** | For cloning and history scans. |
| *Optional* Pillow, segno | Pillow = vouchers (PNG/JPG/PDF), segno = QR codes on vouchers. |

If `claude` is "command not found" although Claude Code is installed (typically in `~/.local/bin`), add it to `PATH`:
```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc && source ~/.bashrc
```

### 1. Option A – install via marketplace (recommended)
```bash
claude plugin marketplace add makeower2/pp-agent
claude plugin install pp-agent@pp-agent
```
Then run `claude` in any project; the plugin loads automatically. Verify with `claude plugin list`. Inside a running session use `/reload-plugins` after installing.

### 2. Option B – clone from GitHub and run from disk
```bash
git clone https://github.com/makeower2/pp-agent.git ~/projects/pp-agent
claude --plugin-dir ~/projects/pp-agent
```
`--plugin-dir` loads it for that session only (good for trying/developing); pass it each time. For a permanent install use option A or a local marketplace:
```bash
claude plugin marketplace add ~/projects/pp-agent
claude plugin install pp-agent@pp-agent
```

### 3. Option C – ZIP download (no git)
1. Open https://github.com/makeower2/pp-agent → green **Code** button → **Download ZIP**.
2. Extract so that `.claude-plugin/`, `skills/`, `agents/` sit directly in the folder (use the inner folder if the ZIP created a nested one).
3. Run as in option B.

### 4. Optional libraries (vouchers, QR)
```bash
python3 -m pip install pillow segno
```
(`pip` may not exist as a command; `python3 -m pip` is more reliable. On Debian/Ubuntu you may need `sudo apt install python3-pip` or a virtual environment.) Without Pillow vouchers don't work; without segno vouchers are created without a QR code (the tool says so explicitly).

### 5. Verify
```bash
cd ~/projects/pp-agent    # options B/C only
python3 scripts/pp.py validate-plugin
python3 -m unittest discover -s tests -t .
claude plugin validate .
```
Then, in a Claude Code session, just write a normal sentence such as "review this project for security problems". Claude should use the `pp-agent` skill and the `pp-agent:security` agent on its own. Slash commands (`/pp-agent:…`) are an optional shortcut.

### 6. Update
```bash
claude plugin marketplace update pp-agent
claude plugin update pp-agent@pp-agent
```
Option B: `git -C ~/projects/pp-agent pull`.

### 7. Settings and switching parts off
```bash
python3 ~/projects/pp-agent/scripts/pp.py config show
python3 ~/projects/pp-agent/scripts/pp.py config mode MAXIMUM_ECONOMY
```
Or in a session: `/pp-agent:settings …`. Key reference: [configuration.md](configuration.md). Disable automatic checks with `autonomy.auto_checks.session_start_scan` / `post_edit_scan` = `false`; automatic task routing with `autonomy.auto_route` = `false`. (With a marketplace install the scripts live inside the plugin directory under `~/.claude/plugins/`; using `/pp-agent:settings` is easiest.)

### 8. Uninstall
```bash
claude plugin uninstall pp-agent
claude plugin marketplace remove pp-agent
```
Plugin data (config, cache) lives in `~/.claude/plugins/data/` and is removed with the plugin.

### 9. Troubleshooting
| Problem | Fix |
|---|---|
| `claude: command not found` | Add `~/.local/bin` to `PATH` (above) or run it by full path. |
| `Not logged in` | Run `claude` interactively and sign in. |
| Shell syntax error on `<path>` | Type the real path; angle brackets are not literal. |
| Hooks don't run | Check `python3 --version` (≥ 3.10) and that `python3` is on `PATH`. Windows is untested. |
| Vouchers: `No module named PIL` | `python3 -m pip install pillow` |
| Plugin not loaded | `claude plugin validate <path>` and `/reload-plugins`. |

Your data: no telemetry, no hidden network requests (only web analysis uses the network, when you run it). Details: [security.md](security.md).
