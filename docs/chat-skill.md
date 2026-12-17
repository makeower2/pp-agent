# PP-Agent for normal chat (claude.ai / desktop app) · PP-Agent pro běžný chat

**[🇨🇿 Česky](#česky)** · **[🇬🇧 English](#english)**

## Česky
Plugin PP-Agent funguje jen v **Claude Code**. Pro běžné chaty (claude.ai a desktopová aplikace mimo kartu Code) existuje zvláštní balíček **`pp-agent-chat.zip`**: jeden *skill*, který se v chatu načte sám, když zadání odpovídá jeho popisu. Stáhneš ho z [vydání na GitHubu](https://github.com/makeower2/pp-agent/releases) (od verze 0.1.3), nebo si ho vygeneruješ: `python3 scripts/build_chat_skill.py` → `dist/pp-agent-chat.zip`.

### Nahrání
1. V claude.ai nebo desktopové aplikaci: **Plugins** v postranním panelu (nebo **Customize → Skills**) → **Add / + Create skill → Upload a skill** → vyber `pp-agent-chat.zip`.
2. Zapni skill přepínačem. V nastavení musí být zapnuté **spouštění kódu a tvorba souborů** (Code execution / Create and edit files); u Team/Enterprise to povoluje správce.
3. Napiš zadání obyčejně, třeba „navrhni ceny pro můj salon, konkurenti jsou …“ nebo nahraj kód a napiš „zkontroluj bezpečnost“. Příkaz není potřeba.

### Co umí / neumí
| Umí | Neumí (oproti pluginu v Claude Code) |
|---|---|
| 21 „rolí“ jako playbooky: ceny, byznys, marketing, research, kreativita, bezpečnost, kód, testy, data, dokumenty, SEO, DB, výkon, integrace, automatizace, plánování | automatické kontroly při startu a po úpravě souborů (hooky), hlídání rizikových příkazů, limity tokenů |
| sken nahraných souborů: tajné údaje, zranitelnosti, závislosti → report podle závažnosti | samostatné podagenty (role provádí jeden model postupně) |
| vouchery PNG/JPG/PDF s kódy a evidencí (potřebuje Pillow; QR potřebuje `segno`) | přístup k tvým složkám na disku (jen nahrané soubory) |
| generování definice plánované úlohy | spolehlivý internet v pískovišti (závisí na nastavení účtu); webové snímky tam nemusí fungovat |
Skripty jsou ověřené automatickými testy v čistém prostředí; **živé chování v chatu na claude.ai nebylo zkoušeno**. Před nahráním zkontroluj, že ZIP neobsahuje nic, co nechceš sdílet (neobsahuje žádné klíče; je v něm jen kód z tohoto repozitáře).
Může docházet k překryvu, pokud máš zároveň zapnutou synchronizaci skillů claude.ai → Claude Code (od verze 2.1.273). Proto má skill jiný název než plugin (`pp-agent-chat`).

## English
The PP-Agent plugin works in **Claude Code** only. For normal chats (claude.ai and the desktop app outside the Code tab) there is a separate package, **`pp-agent-chat.zip`**: a single *skill* that loads by itself when your request matches its description. Download it from the [GitHub releases](https://github.com/makeower2/pp-agent/releases) (from 0.1.3) or build it: `python3 scripts/build_chat_skill.py` → `dist/pp-agent-chat.zip`.

### Upload
1. In claude.ai or the desktop app: **Plugins** in the sidebar (or **Customize → Skills**) → **Add / + Create skill → Upload a skill** → choose `pp-agent-chat.zip`.
2. Switch it on. **Code execution and file creation** must be enabled in settings (Team/Enterprise: an admin enables it).
3. Just write your request, e.g. "suggest prices for my salon, competitors are …", or upload code and say "check security". No command needed.

### What it can / cannot do
| Can | Cannot (compared with the Claude Code plugin) |
|---|---|
| 21 roles as playbooks: pricing, business, marketing, research, creativity, security, code, tests, data, documents, SEO, DB, performance, integrations, automation, planning | automatic checks at start / after edits (hooks), risky-command guard, token limits |
| scan uploaded files: secrets, vulnerabilities, dependencies → severity report | separate sub-agents (one model plays the roles in turn) |
| PNG/JPG/PDF vouchers with codes and a registry (needs Pillow; QR needs `segno`) | access to folders on your disk (uploaded files only) |
| generate a scheduled-job definition | reliable internet in the sandbox (depends on account settings); web snapshots may not work there |
Scripts are covered by automated tests in a clean environment; **live behaviour inside claude.ai chat has not been tested**. The ZIP contains no credentials, only code from this repository.
Skills enabled in claude.ai can also sync into Claude Code (v2.1.273+), hence the different name from the plugin (`pp-agent-chat`).
