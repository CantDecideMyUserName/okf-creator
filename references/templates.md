# OKF templates - copy/paste

Prefer the CLI (`okf.py new`, `okf.py index`, `okf.py log`) which stamps
timestamps and builds listings for you. Use these when hand-authoring.

## Bundle layout (minimal)
```
my_bundle/
├── index.md          # root listing (only place okf_version lives)
├── log.md            # changelog, newest first
├── datasets/
│   ├── index.md
│   └── sales.md
└── tables/
    ├── index.md
    ├── orders.md
    └── customers.md
```

## Concept bound to a resource
```markdown
---
type: BigQuery Table
title: Orders
description: One row per completed customer order.
resource: https://console.cloud.google.com/bigquery?p=acme&d=sales&t=orders
tags: [sales, orders, revenue]
timestamp: 2026-05-28T14:30:00Z
---

# Schema

| Column        | Type      | Description                                |
|---------------|-----------|--------------------------------------------|
| `order_id`    | STRING    | Globally unique order identifier.          |
| `customer_id` | STRING    | FK to [customers](/tables/customers.md).   |
| `total_usd`   | NUMERIC   | Order total in US dollars.                 |

# Joins
Joined with [customers](/tables/customers.md) on `customer_id`.

# Citations
[1] [BigQuery table schema](https://console.cloud.google.com/bigquery?p=acme&d=sales&t=orders)
```

## Concept NOT bound to a resource (abstract)
```markdown
---
type: Playbook
title: Incident response - data freshness alert
description: Steps to triage a freshness alert on the orders pipeline.
tags: [oncall, incident]
timestamp: 2026-04-12T09:00:00Z
---

# Trigger
Fires when `orders` lags >30 min behind SLA. See [orders](/tables/orders.md).

# Steps
1. Check the [ingestion dashboard](https://example.com/dash).
2. ...
```

## Root index.md (only index allowed frontmatter)
```markdown
---
okf_version: "0.1"
---
# My Bundle - Index

## Subdirectories
* [tables](tables/)
* [datasets](datasets/)

## Concepts
* [Glossary](glossary.md) - shared terms used across the bundle.
```

## Subdirectory index.md (no frontmatter)
```markdown
# Tables - Index

## Concepts
* [Orders](orders.md) - one row per completed customer order.
* [Customers](customers.md) - one row per customer account.
```

## log.md
```markdown
# Update Log

## 2026-05-22
* **Update**: Added [Customer Metrics](/tables/customer-metrics.md).
* **Creation**: Established the [Dataplex Playbook](/playbooks/dataplex.md).

## 2026-05-15
* **Initialization**: Created foundational directory structure.
```

## Common `type` values
`BigQuery Table`, `BigQuery Dataset`, `API Endpoint`, `Metric`, `Playbook`,
`Reference`, `Glossary`, `Process`, `Service`, `Dashboard`. Pick descriptive,
self-explanatory values; they are not registered anywhere.
