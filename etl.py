"""Idempotent PostgreSQL ETL for daily fleet-maintenance facts."""

from __future__ import annotations

import argparse
from datetime import date

from sqlalchemy import text


UPSERT_DAILY_FACTS = text("""
    INSERT INTO maintenance_daily_facts (
        report_date, vehicle_id, inspections_count, defects_count,
        critical_defects_count, work_orders_created, work_orders_completed, computed_at
    )
    WITH days AS (
        SELECT generate_series(CAST(:start_date AS date), CAST(:end_date AS date),
                               interval '1 day')::date AS report_date
    ), inspections AS (
        SELECT vehicle_id, created_at::date AS report_date, count(*) AS total
        FROM vehicle_inspections
        WHERE created_at >= CAST(:start_date AS date)
          AND created_at < CAST(:end_date AS date) + interval '1 day'
        GROUP BY vehicle_id, created_at::date
    ), defects AS (
        SELECT i.vehicle_id, i.created_at::date AS report_date,
               count(d.id) AS total,
               count(d.id) FILTER (WHERE d.severity = 'critical') AS critical
        FROM vehicle_inspections i
        JOIN vehicle_defects d ON d.inspection_id = i.id
        WHERE i.created_at >= CAST(:start_date AS date)
          AND i.created_at < CAST(:end_date AS date) + interval '1 day'
        GROUP BY i.vehicle_id, i.created_at::date
    ), created_orders AS (
        SELECT vehicle_id, created_at::date AS report_date, count(*) AS total
        FROM work_orders
        WHERE created_at >= CAST(:start_date AS date)
          AND created_at < CAST(:end_date AS date) + interval '1 day'
        GROUP BY vehicle_id, created_at::date
    ), completed_orders AS (
        SELECT vehicle_id, completed_at::date AS report_date, count(*) AS total
        FROM work_orders
        WHERE completed_at >= CAST(:start_date AS date)
          AND completed_at < CAST(:end_date AS date) + interval '1 day'
        GROUP BY vehicle_id, completed_at::date
    )
    SELECT days.report_date, v.id,
           coalesce(inspections.total, 0), coalesce(defects.total, 0),
           coalesce(defects.critical, 0), coalesce(created_orders.total, 0),
           coalesce(completed_orders.total, 0), now()
    FROM days
    CROSS JOIN vehicles v
    LEFT JOIN inspections ON inspections.vehicle_id = v.id AND inspections.report_date = days.report_date
    LEFT JOIN defects ON defects.vehicle_id = v.id AND defects.report_date = days.report_date
    LEFT JOIN created_orders ON created_orders.vehicle_id = v.id AND created_orders.report_date = days.report_date
    LEFT JOIN completed_orders ON completed_orders.vehicle_id = v.id AND completed_orders.report_date = days.report_date
    ON CONFLICT (report_date, vehicle_id) DO UPDATE SET
        inspections_count = excluded.inspections_count,
        defects_count = excluded.defects_count,
        critical_defects_count = excluded.critical_defects_count,
        work_orders_created = excluded.work_orders_created,
        work_orders_completed = excluded.work_orders_completed,
        computed_at = excluded.computed_at
""")


def rebuild_daily_facts(db, start_date: date, end_date: date) -> int:
    if end_date < start_date:
        raise ValueError("end_date must be on or after start_date")
    if (end_date - start_date).days > 365:
        raise ValueError("a rebuild can cover at most 366 calendar days")
    result = db.execute(UPSERT_DAILY_FACTS,
                        {"start_date": start_date, "end_date": end_date})
    return int(result.rowcount or 0)


def main() -> None:
    from app import Session

    parser = argparse.ArgumentParser(description="Rebuild the daily fleet-maintenance data mart")
    parser.add_argument("--start", type=date.fromisoformat, required=True)
    parser.add_argument("--end", type=date.fromisoformat, required=True)
    args = parser.parse_args()
    with Session.begin() as db:
        rows = rebuild_daily_facts(db, args.start, args.end)
    print(f"Upserted {rows} vehicle-day fact rows for {args.start} through {args.end}.")


if __name__ == "__main__":
    main()
