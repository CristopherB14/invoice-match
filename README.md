<p align="center">
  <img src="assets/cover.svg" alt="Invoice Match: reconcile orders and invoices you can actually trust" width="100%" />
</p>

<p align="center">
  <a href="https://github.com/CristopherB14/invoice-match/actions/workflows/tests.yml"><img src="https://github.com/CristopherB14/invoice-match/actions/workflows/tests.yml/badge.svg" alt="Tests" /></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-60A5FA?style=flat-square" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/dependencies-none-2DD4BF?style=flat-square" alt="No dependencies" />
  <img src="https://img.shields.io/badge/license-MIT-F5B942?style=flat-square" alt="MIT license" />
</p>

> Checks that every paid order has its invoice, every amount matches and every cancelled order has its credit note. Built to flag only the problems that are real.

## Why this exists

At work I built an automated check between sales and invoices. The first version raised 79 alerts, and none of them were real. If people have to double-check everything an automation says, they still have the old job, plus a new one.

This repository rebuilds the idea from scratch on **synthetic data**, so the matching logic can be public. Nothing here comes from a real business.

## What it finds

| Rule | Meaning |
| --- | --- |
| `MISSING_INVOICE` | A paid order with no invoice |
| `AMOUNT_MISMATCH` | The invoiced total differs from the order beyond a rounding tolerance |
| `CANCELLED_WITHOUT_CREDIT_NOTE` | A cancelled order that was invoiced and never credited |
| `INVOICE_WITHOUT_ORDER` | An invoice that points to an order that doesn't exist |

## Naive match vs. refined rules

The generator plants 15 real problems among 400 orders, plus the noise that real systems produce:

- the same order written as `10001`, `ORD-010001`, `ord-010001 ` or `#10001`
- orders billed in two invoices
- one-cent rounding differences

```text
$ python -m invoice_match --data data --out output
Naive exact match: 161 alerts
Refined rules:     15 exceptions
  AMOUNT_MISMATCH                 4
  CANCELLED_WITHOUT_CREDIT_NOTE   3
  INVOICE_WITHOUT_ORDER           2
  MISSING_INVOICE                 6
```

The refined rules find exactly the 15 planted problems. The tests check that they keep doing so.

## How it works

```mermaid
flowchart LR
    A[(orders.csv)] --> L[Load into SQLite]
    B[(invoices.csv)] --> L
    C[(credit_notes.csv)] --> L
    L --> S[Staging<br/>normalize order IDs,<br/>total split invoices]
    S --> R[Exception rules<br/>in SQL]
    R --> O[exceptions.csv<br/>report.md]
```

- **Python** loads the CSVs, registers a `norm_ref()` SQL function and writes the report.
- **SQL** does the matching: [`sql/01_staging.sql`](sql/01_staging.sql) and [`sql/02_exceptions.sql`](sql/02_exceptions.sql).
- **No dependencies.** Standard library only, so it runs anywhere Python 3.10+ does.

## Run it

```bash
git clone https://github.com/CristopherB14/invoice-match.git
cd invoice-match
python -m invoice_match.generate --out data      # synthetic dataset
python -m invoice_match --data data --out output # reconcile and report
python -m unittest discover -s tests -v          # tests
```

Use `--tolerance 0.00` to see how strict matching turns rounding noise into false alarms.

## Project structure

```text
invoice_match/
  generate.py   synthetic data with planted problems and realistic noise
  match.py      load, reconcile, report
sql/
  00_naive_staging.sql   the naive first version, kept for comparison
  01_staging.sql         normalization and totals
  02_exceptions.sql      the four rules
tests/                   unit and end-to-end tests
data/                    sample synthetic dataset (regenerate with the command above)
.github/workflows/       CI that runs the tests on every push
```

## Contributing

Issues and pull requests are welcome. If you have a reconciliation case these rules miss, open an
issue with an anonymized example and I'll take a look.

## License

[MIT](LICENSE)

---

**Cristopher Benítez** · [LinkedIn](https://www.linkedin.com/in/cristopher-benitez) · [GitHub](https://github.com/CristopherB14)
