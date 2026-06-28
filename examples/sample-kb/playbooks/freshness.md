---
type: Playbook
title: Incident response - data freshness alert
description: Triage steps for a freshness alert on the orders pipeline.
tags: [oncall, incident]
timestamp: 2026-06-01T00:00:00Z
---

# Trigger
Fires when [orders](/tables/orders.md) lags >30 min behind SLA.

# Steps
A multi-line note, to exercise block scalars when re-authored:

1. Check the ingestion dashboard.
2. Re-run the loader.
3. Escalate if still stale after one retry.
