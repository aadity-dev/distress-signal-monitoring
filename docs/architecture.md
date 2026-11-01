# Architecture Documentation

## 1. System Diagram

```text
┌───────────────────────────────────────────────┐
│ React TypeScript Web Application              │
│ - Participant Console (Consent, Chat, Checkin)│
│ - Simulated Counsellor Queue & Case Detail    │
│ - Dedicated Research NLP Benchmark Page       │
└───────────────────────┬───────────────────────┘
                        │ HTTPS / JSON API (Port 8000)
                        ▼
┌───────────────────────────────────────────────┐
│ FastAPI Application Core                      │
│ - Cookie-based Session RBAC                   │
│ - Envelope Cryptography Manager               │
│ - Idempotency-Key & Rate Boundary Enforcement │
└───────┬───────────────┬───────────────┬───────┘
        │               │               │
        ▼               ▼               ▼
┌────────────────┐ ┌───────────────┐ ┌──────────────────────┐
│ Deterministic  │ │ Case & Outbox │ │ Research Classifier  │
│ Safety Rules   │ │ Service       │ │ (Offline M2 Adapter) │
│ - Spans        │ │ - 2 Indep.    │ │ - Isolated from      │
│ - Uncertainty  │ │   State Mach. │ │   live case reviews  │
└───────┬────────┘ └───────┬───────┘ └──────────────────────┘
        │                  │
        ▼                  ▼
┌───────────────────────────────────────────────┐
│ Evidence-Linked Summary Service               │
│ - Extractive Fallback + Schema Validation     │
│ - 100% Claims Traced to Valid Message UUIDs   │
└───────────────────────┬───────────────────────┘
                        ▼
┌───────────────────────────────────────────────┐
│ PostgreSQL / SQLite Storage Layer             │
│ - 13 Explicit Normalized Tables               │
│ - SHA-256 Append-Only Hash-Chained Audit      │
└───────────────────────────────────────────────┘
```

## 2. Invariants & Isolation Boundaries

1. **Safety Pipeline Independence:** The deterministic rule engine evaluates stored messages independently of generative models and classifiers. If the rule engine throws an unhandled exception, `analysis_status` defaults to `FAILED` and renders a safe, supportive error template ("The demo could not assess this message. That does not mean there is no concern."), never "No concern detected".
2. **Classifier Isolation:** The research classifier is evaluated offline on benchmark datasets. In the live web application, its output is strictly confined to `/research/classify` on the Research page. It never creates, ranks, suppresses, or closes cases, and is excluded from the case detail view to prevent human anchoring bias.
3. **Evidence Linkage:** Every claim in an AI case summary draft must map to valid source message UUIDs. Factuality validation checks that unknown IDs or unsupported clinical terms are rejected.
4. **State Machine Separation:**
   - Case Status: `NEW -> IN_REVIEW -> ACTION_RECORDED -> CLOSED` (or `DUPLICATE`, `CANCELLED`).
   - Delivery Status: `CREATED -> QUEUED -> DELIVERED_TO_DEMO_QUEUE` (or `DELIVERY_FAILED -> RETRY_PENDING`).
5. **Envelope Cryptography & Deletion:**
   - Per-participant AES-256 data key wrapped under the master key.
   - Deletion immediately sets `deleted_at`, destroys the wrapped key (cryptographic erase), purges messages, checkins, cases, and summaries, and appends a non-identifying completion audit event.
