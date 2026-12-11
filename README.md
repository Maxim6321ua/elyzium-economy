# Economy — Elyzium

**English** · [Українська](README.uk.md)

Three currencies (iron, gold, diamonds) with deposit, withdraw, exchange, transfers and top.

## Features
- Bank menu
- /pay, /baltop, admin /eco
- Death penalty (percent of balance)
- API: balances(), credit(), debit(), fmt()

## Installation
1. Open **Releases** on the right and download **`endstone_economy-1.0.0-py3-none-any.whl`** from the latest release.
2. Copy the `.whl` file into the `plugins/` folder of your [Endstone](https://github.com/EndstoneMC/endstone) server.
3. Restart the server. In the console you should see `Enabling economy`.

**Requirements:** Endstone 0.11 or newer, Bedrock Dedicated Server 1.26.60+, Python 3.10+.

### Other Elyzium plugins
- No other plugins needed.

## Commands
| Command | What it does | Usage |
|---|---|---|
| `/balance` | Show balance (aliases: /bal, /money) | `/balance`<br>`/balance <player: str>` |
| `/pay` | Send currency to a player | `/pay <player: str> <currency: str> <amount: int>` |
| `/baltop` | Richest players | `/baltop`<br>`/baltop <currency: str>` |
| `/bank` | Bank: deposit, withdraw, exchange, transfer | `/bank` |
| `/eco` | Manage balances | `/eco <action: str> <player: str> <currency: str> <amount: int>` |

## Permissions
| Permission | Gives | Default |
|---|---|---|
| `economy.use` | Use the bank and currency | everyone |
| `economy.admin` | Give, take and set balances | nobody (grant it) |

Grant permissions with any permission plugin (on Elyzium: [elyzium-ranks](https://github.com/Maxim6321ua/elyzium-ranks), `/rank`).

## Configuration
The default config is `src/endstone_economy/config.toml`; on first start it is copied to `plugins/economy/config.toml` in the server folder (edit it there, then restart). Comments in the file are in Ukrainian. Top-level sections/options: `database`, `currencies`, `deposit`, `death`, `messages`.

## Languages
Every text is a lang key `ely.*`: players whose game is in Ukrainian see Ukrainian, everyone else sees English. Server-side texts use the `lang.json` bundled in the wheel. Forms and translatable chat messages are translated by the client, so install the **Elyzium Texts** resource pack — **`elyzium-texts.mcpack`** is attached to every release of this plugin (unzip it into `resource_packs/`, add it to `world_resource_packs.json` and set `texturepack-required=true`; without it players see raw keys like `ely.arena.title`).

## Notes
Base plugin for shops, arena, auction, mines, territory.

## Building from source
```bash
pip install build
python -m build --wheel   # the wheel appears in dist/
```

## Author & license
Made by **[Maxim6321ua](https://github.com/Maxim6321ua)** — **[Timoxa Craft Studio (TCS)](https://timoxacraft.com)**.

Released under the [MIT License](LICENSE): you may use, change and share this plugin, also on servers with donations, as long as you keep the copyright notice with the author's name. If you fork it or build on it, please credit Timoxa Craft Studio and link back to this repository.

---

## 💬 Community

Beta builds, bug reports and voting on new features:

[![Discord](https://discord.com/api/guilds/1461404933600444530/widget.png?style=banner2)](https://discord.gg/xTBa3JYG8n) [![Telegram](https://timoxacraft.com/live/telegram.png)](https://t.me/addonsmaxim)

[![YouTube](https://timoxacraft.com/live/youtube.png)](https://www.youtube.com/@TimoxaCraftStudio) [![TikTok](https://timoxacraft.com/live/tiktok.png)](https://www.tiktok.com/@timoxacraftstudio)

[![Website](https://timoxacraft.com/live/site.png)](https://timoxacraft.com)

Found a bug or have an idea? Leave a comment — updates are driven by your feedback.

Made by **Timoxa Craft Studio (TCS)** · part of the Elyzium Network plugin set.
