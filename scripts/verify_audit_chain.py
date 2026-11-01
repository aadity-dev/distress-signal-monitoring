#!/usr/bin/env python3
"""
Audit Hash Chain Verification Script
Verifies sequence ordering, previous_hash linkage, and event_hash SHA-256 integrity.
"""
import sys
import os
import json
import hashlib

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from sqlalchemy import select, asc
from backend.app.db.session import SyncSessionLocal
from backend.app.models.entities import AuditEvent
from backend.app.services.audit_service import canonical_json, ALLOWED_AUDIT_KEYS, INITIAL_PREVIOUS_HASH


def verify_chain() -> bool:
    session = SyncSessionLocal()
    try:
        events = session.execute(
            select(AuditEvent).order_by(asc(AuditEvent.sequence))
        ).scalars().all()

        if not events:
            print("[INFO] Audit chain is empty. Verification passed (no events to verify).")
            return True

        print(f"[INFO] Verifying {len(events)} audit events...")

        expected_seq = 1
        expected_prev_hash = INITIAL_PREVIOUS_HASH

        for idx, ev in enumerate(events):
            # 1. Sequence check
            if ev.sequence != expected_seq:
                print(f"[FAIL] Sequence gap or reorder at index {idx}! Expected sequence {expected_seq}, found {ev.sequence}")
                return False

            # 2. Previous hash check
            if ev.previous_hash != expected_prev_hash:
                print(f"[FAIL] Broken hash link at sequence {ev.sequence}!")
                print(f"       Expected previous_hash: {expected_prev_hash}")
                print(f"       Found previous_hash:    {ev.previous_hash}")
                return False

            # 3. Payload integrity check
            try:
                parsed_meta = json.loads(ev.metadata_json)
            except Exception as e:
                print(f"[FAIL] Invalid JSON in metadata at sequence {ev.sequence}: {e}")
                return False

            # 4. Prohibited key check
            for key in parsed_meta.keys():
                if key not in ALLOWED_AUDIT_KEYS:
                    print(f"[FAIL] Forbidden key '{key}' found in audit metadata at sequence {ev.sequence}!")
                    return False

            canonical_payload = canonical_json(parsed_meta)
            recomputed_hash = hashlib.sha256((ev.previous_hash + canonical_payload).encode("utf-8")).hexdigest()

            if recomputed_hash != ev.event_hash:
                print(f"[FAIL] Hash mismatch at sequence {ev.sequence}!")
                print(f"       Stored event_hash:     {ev.event_hash}")
                print(f"       Recomputed event_hash: {recomputed_hash}")
                return False

            expected_prev_hash = ev.event_hash
            expected_seq += 1

        print(f"[SUCCESS] All {len(events)} audit events verified successfully. Tamper check passed.")
        return True
    finally:
        session.close()


if __name__ == "__main__":
    is_valid = verify_chain()
    sys.exit(0 if is_valid else 1)
