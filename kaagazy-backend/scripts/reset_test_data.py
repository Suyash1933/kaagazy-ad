#!/usr/bin/env python3
"""Reset test data from both main and test databases.

Usage:
    cd kaagazy-backend

    # Reset test DB only (safe — doesn't touch main DB):
    python scripts/reset_test_data.py --test-only

    # Reset both databases (clears ALL data — use with caution):
    python scripts/reset_test_data.py --all

    # Dry run — show what would be deleted:
    python scripts/reset_test_data.py --test-only --dry-run
"""

import argparse
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import psycopg2
from app.core.config import settings


# Tables to clean in reverse dependency order
TABLES_TO_CLEAN = [
    "soap_notes",
    "medications",
    "prescriptions",
    "vitals",
    "visits",
    "patient_preferences",
    "medical_profiles",
    "insurance",
    "emergency_contacts",
    "patient_addresses",
    "patient_contacts",
    "allergies",
    "patient_media",
    "clinic_patient_counters",
    "patients",
    "doctor_availability_schedules",
    "appointment_slots",
    "waitlist_entries",
    "appointments",
    "doctors",
    "compliance_audit_logs",
    "audit_logs",
    "users",
    "clinics",
]


def reset_database(db_url: str, label: str, dry_run: bool = False):
    """Delete all data from the given database."""
    print(f"\n--- {label} ---")

    # Parse connection from SQLAlchemy URL
    url = db_url.replace("postgresql://", "")
    if "?" in url:
        url = url.split("?")[0]

    user_pass, host_db = url.split("@")
    user, password = user_pass.split(":", 1)
    host_port, dbname = host_db.rsplit("/", 1)
    host = host_port.split(":")[0]
    port = int(host_port.split(":")[1]) if ":" in host_port else 5432

    try:
        conn = psycopg2.connect(
            host=host, port=port, user=user, password=password,
            dbname=dbname, sslmode="require"
        )
        conn.autocommit = True
        cur = conn.cursor()

        total_deleted = 0
        for table in TABLES_TO_CLEAN:
            try:
                cur.execute(f"SELECT count(*) FROM {table}")
                count = cur.fetchone()[0]
                if count > 0:
                    if dry_run:
                        print(f"  Would delete {count} rows from {table}")
                    else:
                        cur.execute(f"DELETE FROM {table}")
                        print(f"  Deleted {count} rows from {table}")
                    total_deleted += count
            except psycopg2.errors.UndefinedTable:
                conn.rollback()
            except Exception as e:
                conn.rollback()
                print(f"  Skipped {table}: {e}")

        if dry_run:
            print(f"\n  Total: {total_deleted} rows would be deleted")
        else:
            print(f"\n  Total: {total_deleted} rows deleted")

        conn.close()
    except Exception as e:
        print(f"  Error connecting to {label}: {e}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Reset test data from databases.")
    parser.add_argument("--test-only", action="store_true", help="Only reset the test database (safe)")
    parser.add_argument("--all", action="store_true", help="Reset both main and test databases")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be deleted without deleting")
    args = parser.parse_args()

    if not args.test_only and not args.all:
        print("Specify --test-only (safe) or --all (caution)")
        print("Add --dry-run to preview without deleting")
        sys.exit(1)

    if args.all:
        reset_database(settings.DATABASE_URL, "Main DB", args.dry_run)

    if settings.TEST_DATABASE_URL:
        reset_database(settings.TEST_DATABASE_URL, "Test DB", args.dry_run)
    else:
        print("TEST_DATABASE_URL not configured — skipping test DB")

    print("\nDone. Databases are clean for the next test run.")
