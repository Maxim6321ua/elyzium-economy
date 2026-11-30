from pathlib import Path

from endstone import Player
from endstone.command import Command, CommandSender
from endstone.event import PlayerDeathEvent, PlayerJoinEvent, event_handler
from endstone.inventory import ItemStack
from endstone.plugin import Plugin

from . import ui
from .db import CURRENCIES, Storage
from .i18n import T, lang_of, text, tr

__all__ = ["EconomyPlugin"]

ALIASES = {
    "iron": "iron", "залізо": "iron", "залізо.": "iron", "железо": "iron",
    "gold": "gold", "золото": "gold",
    "diamond": "diamond", "diamonds": "diamond", "діаманти": "diamond", "діамант": "diamond", "алмази": "diamond",
}


def pid(player: Player) -> str:
    return player.xuid or str(player.unique_id)


class EconomyPlugin(Plugin):
    prefix = "Economy"
    api_version = "0.11"

    commands = {
        "balance": {
            "description": "ely.cmd.balance",
            "usages": ["/balance", "/balance <player: str>"],
            "aliases": ["bal", "money"],
            "permissions": ["economy.use"],
        },
        "pay": {
            "description": "ely.cmd.pay",
            "usages": ["/pay <player: str> <currency: str> <amount: int>"],
            "permissions": ["economy.use"],
        },
        "baltop": {
            "description": "ely.cmd.baltop",
            "usages": ["/baltop", "/baltop <currency: str>"],
            "permissions": ["economy.use"],
        },
        "bank": {
            "description": "ely.cmd.bank",
            "usages": ["/bank"],
            "permissions": ["economy.use"],
        },
        "eco": {
            "description": "ely.cmd.eco",
            "usages": ["/eco <action: str> <player: str> <currency: str> <amount: int>"],
            "permissions": ["economy.admin"],
        },
    }

    permissions = {
        "economy.use": {"description": "Користування банком і валютою", "default": True},
        "economy.admin": {
            "description": "Видача, зняття і встановлення балансів",
            "default": False,
            "children": {"economy.use": True},
        },
    }

    # ---- lifecycle ----

    def on_enable(self) -> None:
        self.save_default_config()
        cfg = self.config
        database = dict(cfg.get("database") or {})
        self.storage = Storage(Path(self.data_folder) / str(database.get("file", "economy.db")))

        self.currencies: dict[str, dict] = {}
        defaults = {"iron": ("Залізо", "§f", 1), "gold": ("Золото", "§6", 10), "diamond": ("Діаманти", "§b", 100)}
        defaults_en = {"iron": "Iron", "gold": "Gold", "diamond": "Diamonds"}
        configured = dict(cfg.get("currencies") or {})
        for cid in CURRENCIES:
            c = dict(configured.get(cid) or {})
            name, color, value = defaults[cid]
            self.currencies[cid] = {
                "name": str(c.get("name", name)),
                "name_en": str(c.get("name_en", defaults_en[cid])),
                "color": str(c.get("color", color)),
                "value": max(1, int(c.get("value", value))),
                "item": str(c.get("withdraw_item", "")),
                "icon": str(c.get("icon", "")),
                # Іконка в тексті (гліф з паку меню). Порожній рядок у конфігу прибирає іконку.
                "glyph": str(c.get("glyph", {"iron": "\ue300", "gold": "\ue301", "diamond": "\ue302"}[cid])),
            }
        self.deposit_map: dict[str, tuple[str, int]] = {}
        for item_id, spec in dict(cfg.get("deposit") or {}).items():
            try:
                self.deposit_map[str(item_id)] = (str(spec[0]), int(spec[1]))
            except (IndexError, TypeError, ValueError):
                self.logger.warning(f"Некоректний запис deposit: {item_id}")
        self.loss_percent = max(0, min(100, int(dict(cfg.get("death") or {}).get("loss_percent", 10))))
        self.msg_prefix = str(dict(cfg.get("messages") or {}).get("prefix", "§8[§6Банк§8]§r "))

        self.register_events(self)
        for name in self.commands:
            self.get_command(name).executor = self
        for player in self.server.online_players:
            self.storage.ensure(pid(player), player.name)

    def on_disable(self) -> None:
        storage = getattr(self, "storage", None)
        if storage is not None:
            storage.close()

    # ---- public API (used by the scoreboard plugin) ----

    def balances(self, player: Player) -> dict[str, int]:
        return self.storage.get(pid(player))

    def credit(self, player: Player, currency: str, amount: int) -> bool:
        """Adds currency to the balance shown on the scoreboard. Returns False if nothing was added."""
        if currency not in CURRENCIES or amount <= 0:
            return False
        self.storage.ensure(pid(player), player.name)
        return self.storage.add(pid(player), currency, amount)

    def debit(self, player: Player, currency: str, amount: int) -> bool:
        """Removes currency from the balance. Returns False if nothing was removed."""
        if currency not in CURRENCIES or amount <= 0:
            return False
        self.storage.ensure(pid(player), player.name)
        return self.storage.add(pid(player), currency, -amount)

    def total_value(self, balances: dict[str, int]) -> int:
        return sum(balances[c] * self.currencies[c]["value"] for c in CURRENCIES)

    def cname(self, currency: str, lang: str = "uk") -> str:
        c = self.currencies[currency]
        return c["name"] if lang == "uk" else c["name_en"]

    def fmt(self, currency: str, amount: int, lang: str = "uk") -> str:
        """Amount with the currency icon and name; lang "uk" or "en" (other plugins pass the reader's language)."""
        c = self.currencies[currency]
        icon = f"§f{c['glyph']} " if c.get("glyph") else ""
        return f"{icon}{c['color']}{amount:,} {self.cname(currency, lang)}§r".replace(",", " ")

    @staticmethod
    def text(lang: str, key: str, *params) -> str:
        return text(lang, key, *params)

    @staticmethod
    def lang_of(player) -> str:
        return lang_of(player)

    def _t(self, sender, key: str, *params) -> str:
        return tr(sender, key, *params)

    def parse_currency(self, text: str) -> str | None:
        text = text.strip().lower()
        if text in CURRENCIES:
            return text
        if text in ALIASES:
            return ALIASES[text]
        for cid, c in self.currencies.items():
            if text in (c["name"].lower(), c["name_en"].lower()):
                return cid
        return None

    def prefix_for(self, player) -> str:
        return self.msg_prefix if lang_of(player) == "uk" else "§8[§6Bank§8]§r "

    def say(self, player: CommandSender, message: str) -> None:
        player.send_message(self.prefix_for(player) + message)

    # ---- operations ----

    def deposit(self, player: Player, only: str | None = None) -> dict[str, int]:
        """Moves matching items from the inventory to the balance. Returns amounts added per currency."""
        inv = player.inventory
        added = {c: 0 for c in CURRENCIES}
        for slot in range(inv.size):
            item = inv.get_item(slot)
            if item is None:
                continue
            spec = self.deposit_map.get(item.type.id)
            if spec is None or spec[0] not in CURRENCIES or (only and spec[0] != only):
                continue
            added[spec[0]] += item.amount * spec[1]
            inv.set_item(slot, None)
        for cid, amount in added.items():
            if amount:
                self.storage.add(pid(player), cid, amount)
        return added

    def withdraw(self, player: Player, currency: str, amount: int) -> int:
        """Gives items for the balance. Whatever does not fit in the inventory is returned to the balance."""
        if amount <= 0:
            return 0
        if not self.storage.add(pid(player), currency, -amount):
            return 0
        item_id = self.currencies[currency]["item"]
        remaining = amount
        given = 0
        while remaining > 0:
            chunk = min(64, remaining)
            leftover = player.inventory.add_item(ItemStack(item_id, chunk))
            not_stored = sum(s.amount for s in leftover.values())
            given += chunk - not_stored
            remaining -= chunk
            if not_stored:
                self.storage.add(pid(player), currency, not_stored + remaining)
                break
        return given

    def exchange(self, player: Player, src: str, dst: str, amount: int) -> tuple[int, int] | None:
        """Converts `amount` of src into dst. Returns (spent, received) or None."""
        if src == dst or amount <= 0:
            return None
        vs, vd = self.currencies[src]["value"], self.currencies[dst]["value"]
        received = amount * vs // vd
        if received <= 0:
            return None
        spent = -(-received * vd // vs)  # exact cost of what is received, rounded up
        if not self.storage.add(pid(player), src, -spent):
            return None
        self.storage.add(pid(player), dst, received)
        return spent, received

    def transfer(self, player: Player, target: tuple[str, str], currency: str, amount: int) -> str:
        xuid, name = target
        if xuid == pid(player):
            return tr(player, "ely.eco.pay.self")
        if amount <= 0:
            return tr(player, "ely.eco.need_positive")
        if not self.storage.add(pid(player), currency, -amount):
            return tr(player, "ely.eco.not_enough")
        self.storage.add(xuid, currency, amount)
        online = self.server.get_player(name)
        if online is not None and pid(online) == xuid:
            self.say(online, tr(online, "ely.eco.pay.received", self.fmt(currency, amount, lang_of(online)), player.name))
        return tr(player, "ely.eco.pay.sent", self.fmt(currency, amount, lang_of(player)), name)

    def top(self, currency: str | None) -> list:
        if currency:
            expr = currency
        else:
            expr = "+".join(f"{c}*{self.currencies[c]['value']}" for c in CURRENCIES)
        return self.storage.top(expr)

    # ---- events ----

    @event_handler
    def on_join(self, event: PlayerJoinEvent) -> None:
        self.storage.ensure(pid(event.player), event.player.name)

    @event_handler
    def on_death(self, event: PlayerDeathEvent) -> None:
        if not self.loss_percent:
            return
        player = event.player
        xuid = pid(player)
        balances = self.storage.get(xuid)
        lost = []
        for cid in CURRENCIES:
            loss = balances[cid] * self.loss_percent // 100
            if loss > 0 and self.storage.add(xuid, cid, -loss):
                lost.append(self.fmt(cid, loss, lang_of(player)))
        if lost:
            self.say(player, tr(player, "ely.eco.death_loss", f"{self.loss_percent}%", ", ".join(lost)))

    # ---- commands ----

    def on_command(self, sender: CommandSender, command: Command, args: list[str]) -> bool:
        name = command.name
        if name == "eco":
            return self._cmd_eco(sender, args)
        if name == "bank":
            if isinstance(sender, Player):
                ui.open_bank(self, sender)
            else:
                sender.send_message(tr(sender, "ely.eco.players_only"))
            return True
        if name == "baltop":
            currency = self.parse_currency(args[0]) if args else None
            if args and currency is None:
                sender.send_message(tr(sender, "ely.eco.currencies"))
                return True
            sender.send_message(ui.top_text(self, currency, lang_of(sender)))
            return True
        if name == "balance":
            return self._cmd_balance(sender, args)
        if name == "pay":
            return self._cmd_pay(sender, args)
        return False

    def _cmd_balance(self, sender: CommandSender, args: list[str]) -> bool:
        if args:
            target = self.storage.find(args[0])
            if target is None:
                sender.send_message(tr(sender, "ely.eco.no_player"))
                return True
            xuid, name = target
        elif isinstance(sender, Player):
            xuid, name = pid(sender), sender.name
        else:
            sender.send_message(tr(sender, "ely.eco.need_nick"))
            return True
        balances = self.storage.get(xuid)
        lang = lang_of(sender)
        sender.send_message(tr(sender, "ely.eco.balance_of", name, "§7, ".join(self.fmt(c, balances[c], lang) for c in CURRENCIES)))
        return True

    def _cmd_pay(self, sender: CommandSender, args: list[str]) -> bool:
        if not isinstance(sender, Player):
            sender.send_message(tr(sender, "ely.eco.players_only"))
            return True
        if len(args) < 3:
            return False
        target = self.storage.find(args[0])
        currency = self.parse_currency(args[1])
        if target is None:
            self.say(sender, tr(sender, "ely.eco.no_player"))
            return True
        if currency is None:
            self.say(sender, tr(sender, "ely.eco.currencies"))
            return True
        try:
            amount = int(args[2])
        except ValueError:
            self.say(sender, tr(sender, "ely.eco.need_number"))
            return True
        self.say(sender, self.transfer(sender, target, currency, amount))
        return True

    def _cmd_eco(self, sender: CommandSender, args: list[str]) -> bool:
        if not sender.has_permission("economy.admin"):
            sender.send_message(tr(sender, "ely.eco.no_permission"))
            return True
        if len(args) < 4:
            return False
        action = args[0].lower()
        target = self.storage.find(args[1])
        currency = self.parse_currency(args[2])
        if target is None or currency is None:
            sender.send_message(tr(sender, "ely.eco.no_player_or_currency"))
            return True
        try:
            amount = int(args[3])
        except ValueError:
            sender.send_message(tr(sender, "ely.eco.need_number"))
            return True
        xuid, name = target
        if action == "give":
            self.storage.add(xuid, currency, abs(amount))
        elif action == "take":
            current = self.storage.get(xuid)[currency]
            self.storage.add(xuid, currency, -min(current, abs(amount)))
        elif action == "set":
            self.storage.set(xuid, currency, amount)
        else:
            sender.send_message(tr(sender, "ely.eco.eco_actions"))
            return True
        self.logger.info(f"{sender.name}: eco {action} {name} {currency} {amount}")
        sender.send_message(f"§a{name}: {self.fmt(currency, self.storage.get(xuid)[currency])}")
        return True
