#!/usr/bin/env python3
"""
Reset Database Script
Drops all tables and re-creates them cleanly with schema definitions.
"""
import sys
from backend.app.db.session import Base, sync_engine
import backend.app.models  # Ensure all model tables are registered with Base.metadata


def reset_db():
    print("[INFO] Dropping existing database tables...")
    Base.metadata.drop_all(bind=sync_engine)
    print("[INFO] Creating fresh database tables...")
    Base.metadata.create_all(bind=sync_engine)
    print("[SUCCESS] Database reset complete.")


if __name__ == "__main__":
    reset_db()
