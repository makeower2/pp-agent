# Choosing a license (decided: MIT, 2026-12-17)
| License | Allows | Requires | Pick when |
|---|---|---|---|
| MIT | anything, incl. closed-source/commercial reuse | keep copyright notice | maximum adoption, minimal friction |
| Apache-2.0 | same + explicit patent grant | notices, state changes | you want patent safety for contributors/users |
| GPL-3.0 | use/modify/redistribute | derivative works stay GPL | you want improvements to stay open |
| AGPL-3.0 | GPL + network-service clause | source for hosted derivatives | SaaS forks are a concern |
| MPL-2.0 | file-level copyleft | modified files stay MPL | middle ground |
| No license | nothing (all rights reserved) | — | not recommended for a public tool: nobody may legally reuse it |
Recommendation for a plugin people should freely adopt: **MIT or Apache-2.0**. This is not legal advice. Applied: `LICENSE` added and `"license": "MIT"` set in `.claude-plugin/plugin.json`.
