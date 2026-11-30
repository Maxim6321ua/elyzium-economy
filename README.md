# Economy — Elyzium

Three currencies (iron, gold, diamonds) with deposit, withdraw, exchange, transfers and top.

> 🇺🇦 Економіка з трьома валютами (залізо, золото, діаманти): внесення, зняття, обмін, переказ, топ

Part of the **Elyzium Network** plugin set by Timoxa Craft Studio (Minecraft Bedrock, [Endstone](https://github.com/EndstoneMC/endstone)).

## Features
- Bank menu
- /pay, /baltop, admin /eco
- Death penalty (percent of balance)
- API: balances(), credit(), debit(), fmt()

## Install
1. Download `endstone_economy-1.0.0-py3-none-any.whl` from the latest **Release** of this repo.
2. Put the `.whl` file into the `plugins/` folder of your Endstone server.
3. Restart the server. The config appears in `plugins/economy/config.toml` (the plugin data folder) on first start.

Requirements: Endstone 0.11+, Bedrock Dedicated Server 1.26.60+, Python 3.10+.

### Works with
- none

## Commands
- `/balance`
- `/balance <player: str>`
- `/pay <player: str> <currency: str> <amount: int>`
- `/baltop`
- `/baltop <currency: str>`
- `/bank`
- `/eco <action: str> <player: str> <currency: str> <amount: int>`

## Permissions
| Permission | Description | Default |
|---|---|---|
| `economy.use` | Користування банком і валютою | True |
| `economy.admin` | Видача, зняття і встановлення балансів | False |

## Languages
Texts are lang keys `ely.*`: Ukrainian for players whose game is in Ukrainian, English for everyone else. Server-side texts come from the bundled `lang.json`; forms and chat texts sent as translatable keys need the **Elyzium Texts** resource pack (repo `elyzium-i18n`, or the `elyzium-leaderboards-pack` RP).
## Notes
Base plugin for shops, arena, auction, mines, territory.

## Build from source
```bash
pip install build
python -m build --wheel
```
The wheel is written to `dist/`.

---
Private repository of Timoxa Craft Studio. Version 1.0.0.
