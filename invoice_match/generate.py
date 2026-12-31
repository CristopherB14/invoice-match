"""Generate a synthetic, reproducible dataset of orders, invoices and credit notes.

Nothing here comes from a real business. The generator plants a known set of
real problems plus the kind of noise that makes naive matching raise false alarms:
order IDs written differently in each system, cent-level rounding and orders billed
in more than one invoice.
"""
from __future__ import annotations

import argparse
import csv
import random
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

START = date(2026, 11, 1)


@dataclass(frozen=True)
class Planted:
    missing_invoice: int = 6
    amount_mismatch: int = 4
    cancelled_without_credit_note: int = 3
    orphan_invoice: int = 2


def _order_ref(n: int, style: int) -> str:
    """The same order, written the way different systems tend to write it."""
    return (f"{n}", f"ORD-{n:06d}", f"ord-{n:06d} ", f"#{n}")[style]


def generate(out_dir: Path, n_orders: int = 400, seed: int = 7, planted: Planted = Planted()) -> dict:
    rng = random.Random(seed)
    out_dir.mkdir(parents=True, exist_ok=True)
    orders, invoices, credit_notes = [], [], []

    order_ids = list(range(10_001, 10_001 + n_orders))
    pool = order_ids[:]
    rng.shuffle(pool)

    def take(k: int) -> set[int]:
        return {pool.pop() for _ in range(k)}

    missing = take(planted.missing_invoice)
    mismatch = take(planted.amount_mismatch)
    cancelled_bad = take(planted.cancelled_without_credit_note)
    cancelled_ok = take(5)
    split = take(12)        # billed in two invoices: noise, not a problem
    rounding = take(15)     # invoice differs by one cent: noise, not a problem

    inv_seq = 1
    for oid in order_ids:
        day = START + timedelta(days=rng.randrange(30))
        total = round(rng.uniform(15_000, 450_000), 2)
        cancelled = oid in cancelled_bad or oid in cancelled_ok
        orders.append({
            "order_id": oid,
            "order_date": day.isoformat(),
            "status": "cancelled" if cancelled else "paid",
            "total": f"{total:.2f}",
        })
        if oid in missing:
            continue
        ref = _order_ref(oid, rng.choices(range(4), weights=(85, 7, 4, 4))[0])
        inv_date = (day + timedelta(days=rng.randrange(3))).isoformat()
        amount = total
        if oid in mismatch:
            amount = round(total * rng.choice((0.9, 1.15)), 2)
        if oid in rounding:
            amount = round(total + rng.choice((-0.01, 0.01)), 2)
        parts = [round(amount * 0.6, 2)] if oid in split else []
        parts.append(round(amount - sum(parts), 2))
        for part in parts:
            invoices.append({"invoice_id": f"A-{inv_seq:05d}", "order_ref": ref,
                             "invoice_date": inv_date, "amount": f"{part:.2f}"})
            inv_seq += 1
        if oid in cancelled_ok:
            credit_notes.append({"credit_note_id": f"NC-{len(credit_notes) + 1:04d}", "order_ref": ref,
                                 "amount": f"{amount:.2f}"})

    for k in range(planted.orphan_invoice):
        invoices.append({"invoice_id": f"A-{inv_seq:05d}", "order_ref": f"ORD-{99_000 + k:06d}",
                         "invoice_date": START.isoformat(), "amount": f"{rng.uniform(10_000, 90_000):.2f}"})
        inv_seq += 1

    for name, rows in (("orders", orders), ("invoices", invoices), ("credit_notes", credit_notes)):
        with open(out_dir / f"{name}.csv", "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

    return {"orders": len(orders), "invoices": len(invoices), "credit_notes": len(credit_notes)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("data"))
    parser.add_argument("--orders", type=int, default=400)
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()
    counts = generate(args.out, args.orders, args.seed)
    print(", ".join(f"{v} {k}" for k, v in counts.items()), f"written to {args.out}/")


if __name__ == "__main__":
    main()
