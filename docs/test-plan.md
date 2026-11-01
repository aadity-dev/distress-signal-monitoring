# Test Plan & Quality Assurance Protocol

## 1. Test Layers & Scope

| Layer | Implementation | Verification Criteria |
|---|---|---|
| **Unit Tests** | `backend/tests/test_edge_cases.py` | Negation handling, evidence offsets, quote detection, historical statement classification, state machine transitions. |
| **API Acceptance** | `backend/tests/test_api_acceptance.py` | All 14 acceptance criteria from Section 12.7 (consent enforcement, 404 IDOR handling, idempotency, classifier isolation, deletion). |
| **Audit Integrity** | `backend/tests/test_audit_chain.py`, `scripts/verify_audit_chain.py` | SHA-256 sequential integrity, previous_hash verification, tamper detection on edited or deleted rows. |
| **ML Evaluation** | `ml/src/evaluate.py`, `ml/src/audit_overlap.py` | In-domain & cross-dataset macro-F1, 95% bootstrap confidence intervals, false negatives, latency benchmarks. |
| **Frontend Compilation** | `npm run build` | Strict TypeScript (`noUnusedLocals`, `strict: true`) and Vite production bundle compilation. |

## 2. P0 Edge-Case Register Coverage (Section 13)

- **Language & Meaning:** EC-01 (unsupported language $\rightarrow$ uncertain), EC-05 (sarcasm/humor), EC-06 (short tokens lack context).
- **Temporal & Speaker Context:** EC-09 (historical distress), EC-10 (negation parsing), EC-11 (quoted speech), EC-13 (third-party subject), EC-14 (third-party threat).
- **Emotional & Conversation Boundary:** EC-17 (negative sentiment without danger), EC-18 (peaceful tone with explicit danger), EC-23 (diagnosis boundary), EC-24 (medication boundary).
- **Crisis & Escalation:** EC-26 (direct self-harm intent), EC-29 (overdose), EC-30 (participant review request with no risk words), EC-34 (alert deduplication in active window).
- **Security & Data:** EC-39 (missing consent blocked), EC-40 (withdrawn consent blocked), EC-41 (idempotency key protection), EC-45 (summary factuality check), EC-47 (server ownership check), EC-51 (complete deletion cascade).
