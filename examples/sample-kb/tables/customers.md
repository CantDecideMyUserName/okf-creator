---
type: Table
title: Customers
description: One row per customer account.
resource: https://example.com/db/sales/customers
tags: [sales, customers]
timestamp: 2026-06-01T00:00:00Z
---

# Schema

| Column        | Type   | Description                  |
|---------------|--------|------------------------------|
| `customer_id` | STRING | Globally unique customer id. |
| `email`       | STRING | Primary contact email.       |

Referenced by [orders](/tables/orders.md).
