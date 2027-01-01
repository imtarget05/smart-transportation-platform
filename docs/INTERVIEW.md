# Interview guide: idempotent fleet-maintenance analytics

## One-minute explanation

An inspection can create defects and a work order; after a mechanic completes
the work, a bounded ETL rebuild derives daily facts from the source tables.
The ETL upserts by vehicle and date instead of incrementing counters. A
PostgreSQL acceptance test repeats the same daily rebuild and verifies one
row with the expected synthetic inspection, defect, and work-order counts.

## Likely questions

1. **What makes a rebuild idempotent?**

   The report table is unique on `(report_date, vehicle_id)`. The SQL insert
   handles a conflict by replacing derived counts and computation time rather
   than adding to them.

2. **Which event dates are used?**

   Inspections and defects follow the inspection's creation date; work-order
   creation and completion are grouped by their respective timestamps.

3. **What failure behavior was tested?**

   The broader PostgreSQL suite forces a seat-hold trigger failure and checks
   the insert is rolled back. It also races 12 synthetic claims for one seat
   and gets one success plus eleven conflicts. The ETL test does not inject a
   crash or run competing rebuild workers.

4. **What did this checkpoint verify?**

   At source SHA `cdc7168d41fed90dca31f423d35118f3296b5ec8`, 22 acceptance tests
   passed against a disposable PostgreSQL 16 database, using synthetic data.

5. **Is this production-ready fleet software?**

   No. Real identity, real telemetry, fleet safety approval, operational
   observability, backups, deployment and scale testing remain outside this
   local portfolio simulation.

## Contribution boundary

The source behavior and acceptance tests predate this documentation change.
This checkpoint records what was executed and where the evidence stops.
