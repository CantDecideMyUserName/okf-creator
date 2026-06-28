---
type: Table
title: Orders
description: One row per completed customer order.
resource: https://example.com/db/sales/orders
tags: [sales, orders, revenue]
timestamp: 2026-06-01T00:00:00Z
---

# Schema

| Column        | Type    | Description                               |
|---------------|---------|-------------------------------------------|
| `order_id`    | STRING  | Globally unique order identifier.         |
| `customer_id` | STRING  | FK to [customers](/tables/customers.md).  |
| `total_usd`   | NUMERIC | Order total in US dollars.                |

# Joins
Joined with [customers](/tables/customers.md) on `customer_id`.
