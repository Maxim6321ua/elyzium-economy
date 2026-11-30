import sqlite3
from pathlib import Path

CURRENCIES = ("iron", "gold", "diamond")

SCHEMA = """
CREATE TABLE IF NOT EXISTS accounts (
    xuid       TEXT PRIMARY KEY,
    name       TEXT NOT NULL,
    name_lower TEXT NOT NULL,
    iron       INTEGER NOT NULL DEFAULT 0,
    gold       INTEGER NOT NULL DEFAULT 0,
    diamond    INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS accounts_name ON accounts(name_lower);
"""


class Storage:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode = WAL")
        self.db.executescript(SCHEMA)
        self.db.commit()

    def close(self) -> None:
        self.db.commit()
        self.db.close()

    def ensure(self, xuid: str, name: str) -> None:
        self.db.execute(
            "INSERT INTO accounts(xuid, name, name_lower) VALUES (?, ?, ?) "
            "ON CONFLICT(xuid) DO UPDATE SET name = excluded.name, name_lower = excluded.name_lower",
            (xuid, name, name.lower()),
        )
        self.db.commit()

    def get(self, xuid: str) -> dict[str, int]:
        row = self.db.execute("SELECT iron, gold, diamond FROM accounts WHERE xuid = ?", (xuid,)).fetchone()
        return {c: row[c] for c in CURRENCIES} if row else {c: 0 for c in CURRENCIES}

    def find(self, name: str) -> tuple[str, str] | None:
        row = self.db.execute("SELECT xuid, name FROM accounts WHERE name_lower = ?", (name.lower(),)).fetchone()
        return (row["xuid"], row["name"]) if row else None

    def add(self, xuid: str, currency: str, delta: int) -> bool:
        """Changes a balance; returns False (and changes nothing) if it would go negative."""
        assert currency in CURRENCIES
        cur = self.db.execute(
            f"UPDATE accounts SET {currency} = {currency} + ? WHERE xuid = ? AND {currency} + ? >= 0",
            (delta, xuid, delta),
        )
        self.db.commit()
        return cur.rowcount > 0

    def set(self, xuid: str, currency: str, value: int) -> None:
        assert currency in CURRENCIES
        self.db.execute(f"UPDATE accounts SET {currency} = ? WHERE xuid = ?", (max(0, value), xuid))
        self.db.commit()

    def top(self, order_sql: str, limit: int = 10) -> list[sqlite3.Row]:
        return self.db.execute(
            f"SELECT name, iron, gold, diamond, ({order_sql}) AS score FROM accounts ORDER BY score DESC LIMIT ?",
            (limit,),
        ).fetchall()
