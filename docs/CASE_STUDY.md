# Rebuilding Fleet Maintenance Facts Without Double Counting

## Problem

Fleet operations produce inspections, defects and work-order lifecycle changes.
The daily reporting view must reflect those events per vehicle and day, and an
operator must be able to rerun a rebuild without duplicating facts.

This case uses synthetic local PostgreSQL data. It does not ingest real GPS,
passenger, driver, or vehicle telemetry.

## Architecture

```mermaid
flowchart LR
    Admin[Admin registers vehicle] --> Fleet[(PostgreSQL fleet records)]
    Driver[Driver submits inspection] --> Inspection[Inspection + defect]
    Inspection --> WorkOrder[Open maintenance work order]
    Mechanic[Mechanic completes repair] --> WorkOrder
    Fleet --> Rebuild[Bounded daily ETL rebuild]
    Inspection --> Rebuild
    WorkOrder --> Rebuild
    Rebuild --> Facts[(Unique vehicle-day facts)]
    Facts --> Report[Daily maintenance API]
```

The ETL aggregates inspections and defects by inspection date, created work
orders by creation date, and completed work orders by completion date. A
unique `(report_date, vehicle_id)` key and PostgreSQL `ON CONFLICT ... DO
UPDATE` make repeated rebuilds idempotent. The rebuild rejects reversed ranges
and ranges larger than 366 calendar days.

The decision is to recompute bounded date ranges from source records instead
of incrementing counters on every event. This makes retry behavior
deterministic and lets corrected source records be reflected on a later
rebuild, at the cost of scanning the selected date range.

## Evidence

- Repository: `https://github.com/imtarget05/smart-transportation-platform`
- Branch: `feat/maintenance-workflow-case`
- Exact source/test SHA: `cdc7168d41fed90dca31f423d35118f3296b5ec8`
- Synthetic PostgreSQL 16 / `pgvector/pgvector:pg16`, disposable container,
  no persistent data volume.
- Acceptance result: **22 passed** across `tests/test_booking.py` and
  `tests/test_maintenance_ai.py`.
- The maintenance ETL test registers a synthetic vehicle, submits a critical
  defect, completes the generated work order, rebuilds the same date twice,
  then verifies a single vehicle-day row and exact counts for inspection,
  defect, critical defect, created work order, and completed work order.
- Booking acceptance also exercises a 12-way same-seat race (one winner,
  eleven conflicts), duplicate prevention, hold expiry/reuse, forced database
  rollback, idempotent confirmation, ownership, JWT validation and audit
  redaction.
- Raw command and result: [focused PostgreSQL evidence](evidence/2027-01-01-postgres-acceptance.md).

## Trade-offs and limits

- Source is recomputed for the requested range. Large backfills are bounded;
  incremental streaming and very large fleets are not benchmarked here.
- The test asserts the same-date rerun yields one row and correct totals; it
  does not simulate process death during a transaction or concurrent ETL
  workers.
- Maintenance RAG uses local deterministic embeddings and extractive answers;
  no hosted LLM, paid model, or real maintenance corpus is involved.
- JWT claims in tests are generated with a synthetic local key. A real
  identity provider, browser E2E, deployment, backup/restore, and production
  observability were not tested in this checkpoint.
- This is an engineering simulation, not a transport operator or production
  safety system.

## Contribution boundary

The application, ETL and tests were already present at the tested SHA. This
checkpoint adds a focused case-study and raw evidence record; it does not
claim authorship of the existing workflow. Documentation was AI-assisted.
