import json

from endstone import Player
from endstone.form import ActionForm, Dropdown, ModalForm, TextInput

from .db import CURRENCIES
from .i18n import T, lang_of, tr

ICON_BACK = "textures/items/arrow"


def _values(data: str) -> list:
    try:
        v = json.loads(data)
    except (TypeError, ValueError):
        return []
    return v if isinstance(v, list) else []


def _pid(player: Player) -> str:
    return player.xuid or str(player.unique_id)


def _to_int(value) -> int | None:
    try:
        n = int(str(value).strip())
    except (TypeError, ValueError):
        return None
    return n if n > 0 else None


def _balance_lines(plugin, balances: dict[str, int], lang: str = "uk") -> str:
    return "\n".join(f"§f{plugin.currencies[c].get('glyph', '')} {plugin.currencies[c]['color']}{plugin.cname(c, lang)}§7: §f{balances[c]:,}".replace(",", " ")
                     for c in CURRENCIES)


def _names(plugin, lang: str) -> list[str]:
    return [plugin.cname(c, lang) for c in CURRENCIES]


def top_text(plugin, currency: str | None, lang: str = "uk") -> str:
    title = plugin.cname(currency, lang) if currency else text_all(lang)
    lines = [plugin.text(lang, "ely.eco.top.title", title)]
    for i, row in enumerate(plugin.top(currency), 1):
        value = row["score"] if currency else f"{row['score']:,}".replace(",", " ")
        lines.append(f"§e{i}. §f{row['name']} §7- §f{value}")
    return "\n".join(lines)


def text_all(lang: str) -> str:
    from .i18n import text
    return text(lang, "ely.eco.top.all_lower")


def open_bank(plugin, player: Player, notice: str = "") -> None:
    balances = plugin.balances(player)
    lang = lang_of(player)
    content = _balance_lines(plugin, balances, lang)
    if notice:
        content = notice + "\n\n" + content
    form = ActionForm(title=T("ely.eco.bank.title"), content=content)
    form.add_button(T("ely.eco.bank.deposit_all"), icon="textures/items/chest_minecart",
                    on_click=lambda p: _deposit(plugin, p, None))
    for cid in CURRENCIES:
        c = plugin.currencies[cid]
        form.add_button(T("ely.eco.bank.deposit_one", plugin.cname(cid, lang)), icon=c["icon"] or "textures/items/iron_ingot",
                        on_click=lambda p, x=cid: _deposit(plugin, p, x))
    form.add_button(T("ely.eco.bank.withdraw"), icon="textures/items/gold_nugget", on_click=lambda p: open_withdraw(plugin, p))
    form.add_button(T("ely.eco.bank.exchange"), icon="textures/items/emerald", on_click=lambda p: open_exchange(plugin, p))
    form.add_button(T("ely.eco.bank.pay"), icon="textures/ui/FriendsIcon", on_click=lambda p: open_pay(plugin, p))
    form.add_button(T("ely.eco.bank.top"), icon="textures/items/gold_ingot", on_click=lambda p: open_top(plugin, p))
    form.add_button(T("ely.eco.close"), icon="textures/ui/cancel")
    player.send_form(form)


def _deposit(plugin, player: Player, only: str | None) -> None:
    added = plugin.deposit(player, only)
    lang = lang_of(player)
    parts = [plugin.fmt(c, n, lang) for c, n in added.items() if n]
    notice = tr(player, "ely.eco.deposited", ", ".join(parts)) if parts else tr(player, "ely.eco.nothing_to_deposit")
    open_bank(plugin, player, notice)


def open_withdraw(plugin, player: Player) -> None:
    names = _names(plugin, lang_of(player))

    def submit(p: Player, data: str) -> None:
        v = _values(data)
        if len(v) < 2:
            return
        cid = CURRENCIES[int(v[0] or 0)]
        amount = _to_int(v[1])
        if amount is None:
            open_bank(plugin, p, tr(p, "ely.eco.need_positive"))
            return
        balance = plugin.balances(p)[cid]
        if amount > balance:
            open_bank(plugin, p, tr(p, "ely.eco.not_enough_have", balance))
            return
        given = plugin.withdraw(p, cid, amount)
        note = tr(p, "ely.eco.withdrawn", plugin.fmt(cid, given, lang_of(p)))
        if given < amount:
            note += " " + tr(p, "ely.eco.withdrawn_full")
        open_bank(plugin, p, note)

    player.send_form(
        ModalForm(
            title=T("ely.eco.withdraw.title"),
            controls=[Dropdown(T("ely.eco.currency"), names, 0), TextInput(T("ely.eco.amount"), "64", "")],
            submit_button=T("ely.eco.withdraw.submit"),
            on_submit=submit,
            on_close=lambda p: open_bank(plugin, p),
        )
    )


def open_exchange(plugin, player: Player) -> None:
    lang = lang_of(player)
    names = _names(plugin, lang)
    rates = ", ".join(f"1 {plugin.cname(c, lang)} = {plugin.currencies[c]['value']}" for c in CURRENCIES)

    def submit(p: Player, data: str) -> None:
        v = _values(data)
        if len(v) < 3:
            return
        src, dst = CURRENCIES[int(v[0] or 0)], CURRENCIES[int(v[1] or 0)]
        amount = _to_int(v[2])
        if src == dst:
            open_bank(plugin, p, tr(p, "ely.eco.exchange.same"))
            return
        if amount is None:
            open_bank(plugin, p, tr(p, "ely.eco.need_positive"))
            return
        result = plugin.exchange(p, src, dst, amount)
        if result is None:
            open_bank(plugin, p, tr(p, "ely.eco.exchange.failed"))
            return
        spent, received = result
        lg = lang_of(p)
        open_bank(plugin, p, tr(p, "ely.eco.exchange.done", plugin.fmt(src, spent, lg), plugin.fmt(dst, received, lg)))

    player.send_form(
        ModalForm(
            title=T("ely.eco.exchange.title"),
            controls=[
                Dropdown(T("ely.eco.exchange.give", rates), names, 0),
                Dropdown(T("ely.eco.exchange.get"), names, 1),
                TextInput(T("ely.eco.exchange.amount"), "10", ""),
            ],
            submit_button=T("ely.eco.exchange.submit"),
            on_submit=submit,
            on_close=lambda p: open_bank(plugin, p),
        )
    )


def open_pay(plugin, player: Player) -> None:
    others = [p.name for p in plugin.server.online_players if p is not player]
    names = _names(plugin, lang_of(player))

    def submit(p: Player, data: str) -> None:
        v = _values(data)
        if len(v) < 4:
            return
        typed = str(v[1] or "").strip()
        name = typed or (others[int(v[0] or 0)] if others else "")
        target = plugin.storage.find(name) if name else None
        if target is None:
            open_bank(plugin, p, tr(p, "ely.eco.no_player"))
            return
        cid = CURRENCIES[int(v[2] or 0)]
        amount = _to_int(v[3])
        if amount is None:
            open_bank(plugin, p, tr(p, "ely.eco.need_positive"))
            return
        open_bank(plugin, p, plugin.transfer(p, target, cid, amount))

    player.send_form(
        ModalForm(
            title=T("ely.eco.pay.title"),
            controls=[
                Dropdown(T("ely.eco.pay.online"), others or [tr(player, "ely.eco.pay.nobody")], 0),
                TextInput(T("ely.eco.pay.typed"), T("ely.eco.pay.nick")),
                Dropdown(T("ely.eco.currency"), names, 0),
                TextInput(T("ely.eco.amount"), "10", ""),
            ],
            submit_button=T("ely.eco.pay.submit"),
            on_submit=submit,
            on_close=lambda p: open_bank(plugin, p),
        )
    )


def open_top(plugin, player: Player, currency: str | None = None) -> None:
    lang = lang_of(player)
    form = ActionForm(title=T("ely.eco.top.short"), content=top_text(plugin, currency, lang))
    form.add_button(T("ely.eco.top.all"), on_click=lambda p: open_top(plugin, p, None))
    for cid in CURRENCIES:
        form.add_button("§2" + plugin.cname(cid, lang), on_click=lambda p, x=cid: open_top(plugin, p, x))
    form.add_button(T("ely.eco.back"), icon=ICON_BACK, on_click=lambda p: open_bank(plugin, p))
    player.send_form(form)
