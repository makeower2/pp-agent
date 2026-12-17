---
name: voucher
description: Create real voucher files (PNG/JPG/PDF; A4, A5, digital) with unique checksummed codes, optional QR and a validity registry.
argument-hint: "[type, value, issuer, count, format]"
disable-model-invocation: true
---
# /pp-agent:voucher

Request: $ARGUMENTS

Collect (ask once for what's missing): type (gift|discount|loyalty|seasonal), value text, issuer, title, valid days, terms text, size (a4|a5|digital), format (png|jpg|pdf), count, output folder (default `./vouchers`).
Generate real files:
```
CLAUDE_PLUGIN_DATA="${CLAUDE_PLUGIN_DATA}" python3 "${CLAUDE_PLUGIN_ROOT}/scripts/pp.py" voucher issue --out ./vouchers --type gift --title "Gift voucher" --value "500 CZK" --issuer "Name" --size a5 --format pdf --count 5 --valid-days 365 --terms "..."
```
Verify/redeem: `CLAUDE_PLUGIN_DATA="${CLAUDE_PLUGIN_DATA}" python3 "${CLAUDE_PLUGIN_ROOT}/scripts/pp.py" voucher check --out ./vouchers --code PP-XXXX-XXXX-XXX` / `... redeem ...`.
Facts to state: files are real images/PDF made with Pillow; QR needs optional `segno` (output says if not embedded); the registry CSV is the validity record - keep it private and backed up; have terms of use reviewed legally. Use `pp-agent:voucher` for design/wording help when asked. Needs Pillow (`pip install pillow`).
