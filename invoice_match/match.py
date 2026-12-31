"""Load the CSVs into SQLite, run the reconciliation rules and report the exceptions."""
from __future__ import annotations

import argparse
import csv
import re
import sqlite3
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

SQL_DIR = Path(__file__).resolve().parent.parent / "sql"
TABLES = ("orders", "invoices", "credit_notes")
_DIGITS = re.compile(r"\d+")


def norm_ref(value: str | None) -> str | None:
    """'ORD-010001', 'ord-010001 ', '#10001' and '10001' all become '10001'."""
    if value is None:
        return None
    digits = _DIGITS.findall(str(value))
    return str(int("".join(digits))) if digits else str(value).strip().upper()


@dataclass(frozen=True)
class Result:
    exceptions: list[dict]

    @property
    def by_rule(self) -> Counter:
        return Counter(row["rule"] for row in self.exceptions)


def _load(conn: sqlite3.Connection, data_dir: Path) -> None:
    for table in TABLES:
        path = data_dir / f"{table}.csv"
        with open(path, newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        if not rows:
            raise ValueError(f"{path} has no rows")
        cols = list(rows[0].keys())
        if not all(re.fullmatch(r"[a-z_]+", c) for c in cols):
            raise ValueError(f"Unexpected column names in {path}: {cols}")
        conn.execute(f"DROP TABLE IF EXISTS {table}")
        conn.execute(f"CREATE TABLE {table} ({', '.join(c + ' TEXT' for c in cols)})")
        conn.executemany(
            f"INSERT INTO {table} VALUES ({', '.join('?' for _ in cols)})",
            [tuple(r[c] for c in cols) for r in rows],
        )


def reconcile(data_dir: Path, tolerance: float = 0.05, naive: bool = False) -> Result:
    if tolerance < 0:
        raise ValueError("tolerance must be zero or positive")
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.create_function("norm_ref", 1, norm_ref, deterministic=True)
    try:
        _load(conn, data_dir)
        staging = "00_naive_staging.sql" if naive else "01_staging.sql"
        conn.executescript((SQL_DIR / staging).read_text(encoding="utf-8"))
        rules = (SQL_DIR / "02_exceptions.sql").read_text(encoding="utf-8")
        drop, create = rules.split(";", 1)
        conn.execute(drop)
        conn.execute(create.strip().rstrip(";"), {"tolerance": 0.0 if naive else tolerance})
        rows = conn.execute("SELECT * FROM exceptions ORDER BY rule, order_id").fetchall()
        return Result([dict(r) for r in rows])
    finally:
        conn.close()


def write_report(result: Result, out_dir: Path, naive_count: int | None = None) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "exceptions.csv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["order_id", "rule", "expected", "actual"])
        writer.writeheader()
        writer.writerows(result.exceptions)
    lines = ["# Reconciliation report", "", "| Rule | Exceptions |", "| --- | ---: |"]
    lines += [f"| {rule} | {count} |" for rule, count in sorted(result.by_rule.items())]
    lines += [f"| **Total** | **{len(result.exceptions)}** |", ""]
    if naive_count is not None:
        lines.append(f"A naive exact match on the same data raises {naive_count} alerts.")
    (out_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--out", type=Path, default=Path("output"))
    parser.add_argument("--tolerance", type=float, default=0.05, help="accepted rounding difference")
    args = parser.parse_args()

    naive = reconcile(args.data, naive=True)
    result = reconcile(args.data, args.tolerance)
    write_report(result, args.out, naive_count=len(naive.exceptions))

    print(f"Naive exact match: {len(naive.exceptions)} alerts")
    print(f"Refined rules:     {len(result.exceptions)} exceptions")
    for rule, count in sorted(result.by_rule.items()):
        print(f"  {rule:<32}{count}")
    print(f"Report written to {args.out}/")


if __name__ == "__main__":
    main()
