# AI-Assisted Longitudinal Distress Signal Monitoring and Human Case Review (Research Prototype)

> [!WARNING]
> **SAFETY & SCOPE BOUNDARY — ACADEMIC RESEARCH PROTOTYPE ONLY**
> 
> This is an academic demonstration using **synthetic data only**. It is **not** a diagnostic, therapeutic, clinical triage, emergency-response, or clinically validated system. It is **not monitored by a real counsellor** and cannot provide emergency help, diagnosis, suicide or relapse prediction, or medical treatment.
> 
> - **Adults 18+ only** (via self-attestation; no date of birth collected).
> - **English only** (`en-IN` formatting, India demo configuration).
> - **No real survivor data** is used anywhere in this project.
> - **All counsellor alerts and review queues are strictly simulated.**
> - If you or someone you know is in immediate crisis, contact emergency services or a verified crisis line in your location.

---

## 1. Overview & Problem Statement

A single message rarely captures how an individual's self-reported wellbeing evolves over time, while reviewing lengthy narratives can be time-consuming for human support workers. This prototype demonstrates how an opt-in, privacy-first system can:
1. Organize participant-provided check-ins and messages over time.
2. Apply an explainable, deterministic safety-rule layer to flag messages that may warrant human attention with exact evidence spans.
3. Build a structured, evidence-linked case summary where every factual claim points directly to source message IDs.
4. Keep experimental NLP models strictly isolated from the live safety workflow (offline classifier results appear on a dedicated Research page only, never triggering, suppressing, or ranking cases).
5. Ensure cryptographic privacy via envelope encryption, hash-chained tamper-evident audit trails, and a complete deletion workflow that purges all derived artifacts and cancels pending jobs.

---

## 2. Core Architectural Principles & Invariants

1. **Independent Safety Rules:** Deterministic rule evaluation runs independently of generative summary models and research classifiers. Failure of safety rules yields a safe failure reply (`"The demo could not assess this message. That does not mean there is no concern."`), never `"No concern detected"`.
2. **Classifier Isolation:** Machine learning models are evaluated offline on external licensed benchmarks. The research classifier is never in the live decision loop, never creates or closes cases, and is excluded from the case detail review view to prevent anchoring bias.
3. **Evidence-Linked Summaries:** Every point in an AI-generated summary draft must cite one or more valid source message IDs. If validation fails or a model outage occurs, a deterministic extractive summary fallback is provided.
4. **Two Independent State Machines:**
   - **Case Workflow:** `NEW` → `IN_REVIEW` → `ACTION_RECORDED` → `CLOSED` (or `DUPLICATE` with `canonical_case_id`, or `CANCELLED` with explicit reason).
   - **Delivery Workflow (Outbox):** `CREATED` → `QUEUED` → `DELIVERED_TO_DEMO_QUEUE` (or `DELIVERY_FAILED` → `RETRY_PENDING`).
5. **Privacy by Design:**
   - Server-generated opaque participant IDs and session tokens in HttpOnly, Secure, SameSite=Strict cookies.
   - Envelope encryption for message ciphertext using per-participant data keys.
   - Tamper-evident append-only SHA-256 hash-chained audit table containing no PII, no message bodies, and no participant IDs.
   - Atomic deletion workflow that invalidates the session, cryptographically erases the data key, deletes derived records, and records a non-identifying completion audit event.

---

## 3. Technology Stack

- **Backend:** Python 3.11+ / FastAPI, SQLAlchemy, Alembic, SQLite & PostgreSQL support, Pydantic v2, Cryptography (AES-256-GCM).
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Lucide icons, accessible ARIA primitives.
- **ML & Data:** scikit-learn, pandas, numpy, scipy; Hugging Face Transformers.
- **Testing:** Pytest (Unit, API, Integration, Edge-case fixtures EC-01 through EC-62), Playwright.
- **Containerization:** Docker & Docker Compose.

---

## 4. Quickstart & Local Setup

### Prerequisites
- Python 3.11 or 3.12
- Node.js 18+ and npm
- (Optional) Docker and Docker Compose

### Step 1: Clone & Configure
```bash
cp .env.example .env
```

### Step 2: Backend Setup
```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
pip install -r ml/requirements.txt

# Run migrations & seed synthetic demo database
python -m scripts.reset_demo_db
python -m scripts.seed_demo_data
```

### Step 3: Run Backend Server
```bash
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```
API Documentation will be available at `http://localhost:8000/docs`.

### Step 4: Frontend Setup & Run
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` to access the demo web application.

### Seeded Counsellor Account
- **Email:** `counsellor@demo.local`
- **Password:** `DemoCounsellorPass2026!`

---

## 5. Running Tests & Audit Verification

```bash
# Backend unit, API, integration, and P0 edge-case test suite
pytest backend/tests -v

# Verify SHA-256 audit chain integrity
python scripts/verify_audit_chain.py
```

---

## 6. Machine Learning Pipeline & Reproducibility

See [`docs/ml-evaluation-report.md`](docs/ml-evaluation-report.md) and [`docs/model-card.md`](docs/model-card.md).

```bash
# 1. Prepare benchmark splits (raw data gitignored)
python ml/src/prepare_data.py --sample --out ml/data/processed

# 2. Overlap and leakage audit across Dataset A and Dataset B
python ml/src/audit_overlap.py --a ml/data/processed/A.parquet --b ml/data/processed/B.parquet --report ml/metrics/overlap_report.json

# 3. Train models (M0 baseline, M1 TF-IDF, M2 TF-IDF + char n-grams)
python ml/src/train.py --exp E1 --model m2 --seed 42
python ml/src/evaluate.py --exp E1 --model m2 --bootstrap 1000

# 4. Offline rule-engine benchmark
python ml/src/rules_benchmark.py --data ml/data/processed --out ml/metrics/rules_benchmark.json
```

---

## 7. Dataset Attribution & Licenses

- **Dataset A:** *MentalDistress*, Mendeley Data v1, DOI `10.17632/twbypxgzym.1`. Classes: `Anxious`, `Depressed`, `Frustrated`, `Others`, `Suicidal`.
- **Dataset B:** *MentalDistress*, Mendeley Data v2, DOI `10.17632/b42wr437hg.2`. Independent secondary benchmark used for cross-dataset evaluation.
- Dataset labels represent external benchmark annotations only, never medical facts or individual risk determinations.

---

## 8. License & Disclaimer

Academic Research Prototype. Released for educational, peer-review, and portfolio evaluation purposes only. No warranty of clinical fitness, diagnostic accuracy, or emergency safety is provided or implied.
