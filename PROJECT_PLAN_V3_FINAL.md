# AI-Assisted Longitudinal Distress Signal Monitoring and Human Case Review (Research Prototype)

> **Project plan — Version 3.0 (single source of truth)**
> Status: implementation-ready academic prototype plan
> Planned duration: **5 weeks**, one developer
> Operating mode: **synthetic data only, adults only, English only, simulated counsellor, simulated alerts**
> Safety boundary: this is not a diagnostic, therapeutic, clinical triage, emergency-response, or clinically validated system.
>
> This file is complete and self-contained. It replaces `PROJECT_PLAN_Mental_Health_Monitoring.md` (V1), `PROJECT_PLAN_V2_FOCUSED.md` (V2), and the V2 addendum. Do not consult those for decisions; keep them only as history.

---

## 0. What changed

| Version | Main change |
|---|---|
| V1 | Broad safety, privacy, and engineering design. Too large for one portfolio project; ML was optional |
| V2 | One vertical slice, mandatory ML experiment, two separate state machines, isolated classifier |
| **V3** | Title no longer implies atrocity-specific data. Cross-dataset ML evaluation with a dataset gate and overlap audit. Corrected API (bootstrap, auth, review-request, summary endpoints). Audit design that survives deletion. Classifier moved off the case page to a Research page. DistilBERT promoted from "first to cut" to "last to cut". Rule engine gets an offline external benchmark. Schedule rebalanced |

| Decision | V3 choice |
|---|---|
| Core slice | Consent → pseudonymous chat → independent safety rules → simulated alert → counsellor review of evidence-linked summary |
| Roles built | Participant and counsellor only |
| Users and data | Adults 18+; synthetic application data only; no real survivor data |
| Language and region | English (`en-IN` formatting); India demo configuration; no unverified helpline or resource claims |
| Chat replies | Curated templates; no free-form chatbot generating clinical or crisis advice |
| ML deliverable | Offline five-class text classification on external licensed benchmarks, with in-domain and cross-dataset evaluation |
| ML in the live workflow | None. It never triggers, suppresses, ranks, or closes a case. Output appears only on a Research page |
| Summaries | Structured, evidence-linked AI draft with validation and a deterministic fallback |
| State | Case workflow and delivery workflow are separate columns and separate state machines |
| Audit | Append-only, SHA-256 hash chain, contains no linkable personal data |
| Deferred | Supervisor/admin/researcher roles, real notifications, real counsellors, identity vault, exports, multi-language, audio, forecasting, mobile, clinical pilot |

---

## 1. Project definition

### 1.1 Title

**AI-Assisted Longitudinal Distress Signal Monitoring and Human Case Review (Research Prototype)**

Intended future context (README only, not the title): support workflows for adults affected by violence or displacement. No atrocity-specific data is used anywhere in this project.

### 1.2 Description

A privacy-conscious, text-based prototype where adults voluntarily share short check-ins and messages over multiple sessions. It records self-reported wellbeing separately from machine-generated observations, applies a transparent safety-rule layer to flag messages that may need human attention, and builds a counsellor-facing case summary linked to its source messages. A separate offline NLP experiment evaluates distress-related text classification across two public benchmark datasets. The classifier is never used to make safety decisions. All counsellor alerts and reviews in the demonstration are simulated.

### 1.3 Problem statement

A single message may not show how someone's self-reported wellbeing changes over time, and reviewing long narratives is slow for human support workers. The prototype demonstrates how an opt-in system could organise participant-provided information, surface explainable signals for human review, and preserve the evidence behind a summary, without diagnosing, predicting, or making care decisions.

### 1.4 Objectives

1. Build one complete participant-to-counsellor workflow.
2. Keep participant-reported data, deterministic safety flags, and experimental ML outputs strictly separate.
3. Train and evaluate supervised NLP classifiers on externally sourced datasets with documented licences, an overlap audit, in-domain and cross-dataset results, and confidence intervals.
4. Generate counsellor summaries where every factual claim points to source message IDs.
5. Demonstrate safe handling of ambiguous input, model failure, duplicates, deletion, and an unstaffed review queue.
6. Publish reproducible results, dataset and model cards, tests, and a limitations statement.

### 1.5 Success criteria

A demo participant can consent, exchange synthetic messages, complete optional check-ins, and trigger a clearly labelled simulated alert. A seeded counsellor can review the case, inspect source evidence, correct the AI summary, and close the case. The ML experiments can be rerun from documented commands and reproduce the reported metrics.

---

## 2. Strict scope

### 2.1 P0: must build

- Consent screen, consent version record, and 18+ self-attestation (no date of birth collected).
- Pseudonymous participant session; no legal names or contact details.
- Text chat with a small reviewed set of scripted supportive templates.
- Optional 1–5 self-report check-in with skip / prefer not to answer.
- Deterministic safety-rule baseline with evidence spans, uncertainty, and rule version.
- Participant-requested simulated counsellor review.
- Offline ML experiments E1–E4 (Section 8) with the dataset gate and overlap audit.
- Simulated case creation, outbox, and counsellor dashboard.
- Evidence-linked summary draft with human edit and approval.
- Separate case-status and delivery-status fields.
- Two-role authorisation: participant and counsellor.
- Append-only hash-chained audit metadata.
- Deletion workflow covering derived artefacts and pending jobs.
- Automated tests for the P0 edge cases in Section 13.
- Local Docker run instructions and a synthetic demo seed.

### 2.2 P1: only after P0 passes

- Longitudinal check-in chart with missing observations visibly marked.
- A small descriptive change indicator after at least three valid check-ins (no forecast, no diagnosis).
- E5 pooled-training experiment and calibration analysis.
- Optional public demo deployment with synthetic data only.
- P1 edge-case fixtures: EC-07, EC-15, EC-16, EC-21, EC-22, EC-25.

### 2.3 Explicitly deferred

- Real counsellors, real participants, or real survivor data.
- Real-time notifications, SMS, email, WhatsApp, police contact, emergency dispatch.
- Supervisor, admin, researcher, and organisation roles; staffing schedules.
- Identity or contact vault, GPS, IP location inference, contacts, camera, microphone, voice, image analysis.
- Minors or child-safeguarding workflows.
- Hindi, Punjabi, code-switching, other languages.
- Open-ended LLM chat, agents, tool calling, vector databases, RAG, fine-tuning of generative models, online learning.
- Diagnosis, prognosis, suicide or relapse prediction, treatment or medication advice.
- Any classifier-driven escalation or automated decision about care.
- Full data export, multi-region tenancy, analytics warehouse, research portal.

### 2.4 Non-negotiable safety rules

1. Never say or imply a person has a diagnosis.
2. A missing flag is not evidence of safety.
3. No model output can independently trigger, suppress, or close a case.
4. Dataset labels are benchmark annotation categories, not facts about any participant.
5. No alert is described as delivered to a real counsellor. Every demo alert shows **SIMULATED — no live person is monitoring this queue**.
6. Do not ask for graphic trauma details or pressure disclosure.
7. The safety-rule path is independent of the classifier and the summary model.
8. If analysis fails, show "Unable to assess this message in the demo", never "No concern detected".
9. Never send real participant data to public model APIs or external services.
10. Never present the prototype as a live support or emergency service.

---

## 3. Fixed assumptions

| Item | Decision |
|---|---|
| Audience | Adults aged 18+ only, by self-attestation |
| Language | English only |
| Region | India demo configuration; no unverified phone numbers or resources displayed |
| Data | Synthetic and manually authored examples only in the application |
| Counsellor | Seeded demo account; all activity simulated |
| Alerts | Internal dashboard queue only |
| Replies | Deterministic reviewed templates chosen by simple conversation state |
| Safety layer | Versioned deterministic rules; an explicit review request always creates a simulated case |
| Classifier | Offline research model, shown on a Research page only |
| Summary | LLM-generated structured draft over bounded synthetic messages; strict schema and evidence-ID validation; deterministic extractive fallback |
| Storage | Local PostgreSQL; synthetic database reset script |
| Deployment | Local Docker Compose first; public deployment optional and synthetic-only |

### 3.1 Participant-facing disclaimer

> This is an academic demonstration using synthetic data. It is not monitored by a real counsellor and cannot provide emergency help, diagnosis, or treatment. Do not enter real personal or traumatic information. In an immediate emergency, contact the appropriate emergency service in your location.

Show it on the welcome page and again near the chat input. Do not hide it in a footer.

---

## 4. The vertical slice

### 4.1 Participant

1. Open the landing page and read the disclaimer.
2. Self-attest 18+ and accept the consent notice. Declining prevents message storage.
3. The backend creates a pseudonymous participant and session.
4. Optionally submit a check-in, or skip.
5. Send a synthetic message.
6. The backend stores it, runs the deterministic rules, and (separately, only if enabled) runs the research classifier for the Research page.
7. The chat returns a reviewed template. If a rule matches, show the demo-only message and say no real person is monitoring.
8. The participant may request a simulated counsellor review, end the session, or request deletion.

### 4.2 Counsellor

1. Sign in with the seeded account.
2. See a queue with minimal information per row.
3. Open a case: alert reason, rule version, triggering source messages, check-in history, summary draft.
4. Edit, approve, or reject the draft; add a review note; change case state; close with a reason.
5. Audit records the actions without copying conversation text.

### 4.3 End-to-end flow that must work

`Consent → Participant → Message → Safety rules → Case + outbox (one transaction) → Counsellor queue → Evidence-linked summary → Human edit → Case closed`

The classifier is evaluated separately and is not in this chain.

---

## 5. Technology stack

| Layer | Technology |
|---|---|
| Frontend | React + TypeScript + Vite, Tailwind CSS, accessible primitives |
| Backend | Python FastAPI + Pydantic |
| Database | PostgreSQL, SQLAlchemy, Alembic |
| ML | scikit-learn, pandas, NumPy; Hugging Face Transformers (DistilBERT) |
| Summary model | Provider adapter; synthetic data only, or a local model |
| Background work | PostgreSQL outbox worker or FastAPI background worker (no Redis/Celery) |
| Tests | Pytest, Playwright |
| Local environment | Docker Compose |

Do not add a vector database, Kubernetes, multiple agents, or a message broker.

---

## 6. Architecture

```text
┌───────────────────────────────┐
│ React Web App                 │
│ Participant Chat • Counsellor │
│ Case Review • Research page   │
└───────────────┬───────────────┘
                │ HTTPS / JSON
                ▼
┌───────────────────────────────┐
│ FastAPI                       │
│ Consent • Sessions • RBAC     │
│ Messages • Check-ins • Cases  │
└─────┬───────────────┬─────────┘
      │               │
      ▼               ▼
┌────────────────┐  ┌──────────────────────┐
│ Deterministic  │  │ Research ML Adapter  │
│ Safety Rules   │  │ offline classifier   │
│ (independent)  │  │ Research page only   │
└───────┬────────┘  └──────────────────────┘
        │
        ▼
┌───────────────────────────────┐
│ Case Summary Service          │
│ Evidence-linked JSON draft    │
│ Schema validation + fallback  │
└───────────────┬───────────────┘
                ▼
┌───────────────────────────────┐
│ PostgreSQL                    │
│ Messages • Analyses • Cases   │
│ Outbox • Reviews • Audit      │
└───────────────┬───────────────┘
                ▼
┌───────────────────────────────┐
│ Simulated Counsellor Queue    │
│ No live external notifications│
└───────────────────────────────┘
```

### 6.1 Message pipeline (what `POST /sessions/{id}/messages` must do)

1. Verify cookie session → participant → session ownership.
2. Verify active consent (not declined, not withdrawn). Otherwise return `409 CONSENT_REQUIRED` and **store nothing**.
3. Validate length (≤ 2,000 characters), content type, rate limit, and `Idempotency-Key`.
4. In one transaction, insert the message (encrypted body).
5. Run the deterministic safety rules. On exception, store `analysis_status = FAILED` and continue.
6. Separately, if the research classifier is enabled, run it in try/except and store the result in `message_analyses` with `analysis_kind = RESEARCH_ML`. Failure must not affect steps 5, 7, or 8.
7. If a rule requires review, in the **same transaction** create or dedupe the case and insert the `alert_outbox` row (`delivery_status = CREATED`).
8. Return the curated reply. If `analysis_status = FAILED`, use the fixed failure template.
9. The outbox worker advances delivery states asynchronously and idempotently.

**Required test:** case creation and case state are identical with the classifier enabled, disabled, and raising an exception.

### 6.2 Failure principles

- Safety rules fail → `FAILED/UNCERTAIN`, safe failure response, never "no concern".
- Classifier fails → log and continue; no effect on the safety workflow.
- Summary model fails → deterministic extractive summary, labelled as fallback.
- Outbox delivery fails → case stays visible as pending/failed; never claim a real counsellor received it.
- Database fails → do not claim the message or alert was saved.

---

## 7. Functional requirements

### FR-01 Consent and age attestation
- Show purpose, limitations, data fields, simulated review, and deletion behaviour in plain language.
- Require an affirmative action; versioned; consent is not preselected.
- `granted` requires `age_attested = true`; no date of birth is collected.
- Declined or withdrawn consent blocks new stored messages.
- Consent to the demo is not consent to research publication or model training.
- If a participant later indicates they are under 18, stop the workflow and store nothing further.

**Acceptance:** API tests prove messages cannot be stored without active consent or without age attestation.

### FR-02 Pseudonymous participant session
- Server-generated opaque participant ID and session token (HttpOnly, Secure, SameSite=Strict cookie).
- No name, phone, email, address, or location collected.
- Every participant read/write checks ownership on the backend.

**Acceptance:** changing an ID in the browser cannot read or change another participant's data.

### FR-03 Chat and responses
- Store messages with server-generated IDs and UTC timestamps.
- Reply from a small reviewed template set; never diagnosis, prognosis, medication, treatment, or emergency instructions.
- Participant can stop at any time.

**Acceptance:** every template is tested and none can claim help has been dispatched.

### FR-04 Optional check-in
- One simple question on a 1–5 scale with "skip / prefer not to answer".
- Labelled participant-reported. Skipped values are stored as NULL, never 0.

**Acceptance:** skipped data produces no plotted point and is never treated as improvement.

### FR-05 Safety-rule analysis
- Runs on every stored message, independent of the classifier and summary model.
- Small documented rule set with evidence spans.
- Distinguish direct statements from historical, quoted, negated, fictional, or third-party references where possible.
- An explicit review request creates a simulated case even if no rule matches.
- Unsupported language or ambiguous context is marked uncertain, not safe.
- Store rule ID, rule-set version, matched span, timestamp, and uncertainty reason.

**Acceptance:** each signal traces to one source message and a specific rule version.

### FR-06 Research classifier
- Trained and evaluated offline per Section 8.
- Separate module and endpoint. Output name is `dataset_label_estimate`, never `diagnosis`, `clinical_risk`, or `crisis_score`.
- It must not create, suppress, rank, close, or escalate cases.
- Shown only on the **Research page** (counsellor login). It is **not** shown in case detail, because a label like `Suicidal` next to a case anchors a reviewer even with a disclaimer.

**Acceptance:** an integration test proves alert creation is unchanged with the classifier enabled, disabled, or erroring; the case-detail response contains no classifier field.

### FR-07 Evidence-linked summary
- Draft from a bounded, consented set of synthetic messages.
- Fields: `summary_points`, `participant_reported_themes`, `timeline`, `uncertainties`, `source_message_ids`, `generated_at`, `generator_version`.
- Each factual claim has one or more valid source message IDs.
- Reject unknown IDs, unsupported clinical terms, and malformed JSON.
- AI draft and human version are stored separately; the draft is never silently overwritten.
- The counsellor must edit/approve before it counts as a human case note.

**Acceptance:** 100% of claims in the test fixtures carry valid IDs; unsupported claims are rejected or omitted.

### FR-08 Simulated alert and review
- Create a case only from an explicit participant request or a documented deterministic rule.
- Dedupe key by participant, category, and time window; keep evidence for all triggering messages.
- Counsellor can acknowledge, add a review note, and close with a reason; every action is audited.

**Acceptance:** duplicate submissions do not create duplicate active cases.

### FR-09 Longitudinal view (P1)
- Plot only participant-reported check-ins. Show dates, scale definition, observation count, and missing intervals.
- Do not infer wellbeing from inactivity or sentiment.
- Fewer than three valid observations → "Not enough check-ins to show a trend".
- Any change marker is labelled exploratory, not a prediction.

### FR-10 Data deletion
- Participant can delete messages, check-ins, analyses, summaries, notes, and cases derived from their data.
- Pending summary and outbox jobs check deletion state inside their own transaction before writing.
- Workflow in Section 11.4.

**Acceptance:** after deletion, no API returns deleted content and no background job recreates it.

### FR-11 Minimal audit
- Record consent changes, case views, state changes, summary approvals/rejections, login events, and deletion completion.
- Payload follows the strict allow-list in Section 11.5.
- Append-only with SHA-256 hash chain; described as tamper-evident, not tamper-proof.

**Acceptance:** `verify_audit_chain.py` detects a modified, deleted, or reordered row.

---

## 8. ML component (required portfolio deliverable)

### 8.1 Question and claims

**Question:** do TF-IDF and compact-transformer classifiers trained on one five-class distress text benchmark still work on a second, independently packaged benchmark with the same label names?

**What this can show:** in-domain performance, out-of-dataset performance, and the gap between them.
**What it cannot show:** that any model detects real distress, works for atrocity-affected adults, or is safe for crisis decisions. Labels are annotation categories supplied by dataset authors. The `Suicidal` label is not an emergency detector and must never be a live trigger.

### 8.2 Datasets

| ID | Record | Role | Facts to verify on download |
|---|---|---|---|
| **A** | *MentalDistress*, Mendeley Data v1, DOI `10.17632/twbypxgzym.1`, published 9 Sep 2026 | Primary | ~9,935 rows; columns `original_row`, `text`, `label`, `text_length`, `locked_split`; classes Anxious, Depressed, Frustrated, Others, Suicidal |
| **B** | *MentalDistress*, Mendeley Data v2, DOI `10.17632/b42wr437hg.2`, published 16 Feb 2026 | Secondary / external | ~10,100 rows; columns `Text`, `Label`; same five class names; no published split |

These figures come from the Mendeley landing pages and may be wrong or change. **Everything above must be confirmed from the downloaded files.** If A or B fails the gate below, drop it and record why. If B fails, run in-domain experiments only and state that cross-dataset evaluation was not possible. Never substitute a dataset with a different label scheme without a documented mapping and a note that results are not comparable.

### 8.3 Dataset gate (must pass before any training)

For each dataset, record in `docs/dataset-card.md`:

- [ ] Title, version, DOI, access date, contributors, institution, citation.
- [ ] **Licence text exactly as displayed on the live record.** Do not assume CC BY 4.0; confirm it. A licence on the compilation does not clear the licence of underlying posts, so also record the stated text source.
- [ ] Stated collection and annotation procedure. Note documentation inconsistencies (for example, record A's description mentions personalised-alignment preference data while describing a classification corpus).
- [ ] Schema, row count, class counts, missing values, empty strings, label spelling variants, encoding problems.
- [ ] Text length distribution per class.
- [ ] Do not attempt re-identification. Do not print raw examples in public documents.
- [ ] Any additional use restriction. If terms contradict the landing page, stop.
- [ ] Raw data stays out of Git (`.gitignore`).

### 8.4 Overlap and leakage audit

Run `ml/src/audit_overlap.py`; save `ml/metrics/overlap_report.json`.

1. **Normalise for comparison only** (lowercase, collapse whitespace, strip URLs/handles/punctuation). Keep original text for modelling.
2. **Exact duplicates** within A, within B, and across A↔B on normalised text. Report counts per label and **label conflicts** (same text, different labels).
3. **Near-duplicates:** TF-IDF character n-gram cosine (or MinHash/LSH) with a documented threshold (start at ≥ 0.9). Report A-train↔A-test, A↔B, B↔B. Spot-check a small sample of pairs to validate the threshold; do not publish texts.
4. **Pre-registered decision rule:**
   - Remove from B every row that exactly or near-duplicates any row in A (all splits). The result is `B_clean`, the external test set for models trained on A.
   - For train-on-B experiments, remove from B-train any row that duplicates an A-test row.
   - Report rows removed and the surviving fraction of B. If more than ~30% of B overlaps A, treat B as largely derivative of A, say so, and downgrade the claim to "partially independent". Fix this threshold before looking at any test result.
5. **Within-dataset sensitivity:** repeat the in-domain A experiment on `A_dedup` (within-A duplicates and conflicting labels removed). Report both.
6. State plainly: neither dataset has source/user IDs, so source-level leakage cannot be ruled out.

### 8.5 Splits

- **A:** use `locked_split` exactly. Never tune or retrain on A-test.
- **B:** no published split. After deduplication, create one stratified 70/15/15 split with a fixed seed, **once**. Save row IDs to `ml/splits/b_split_seed42.json` (IDs only) and commit it. Never regenerate.
- Tune hyperparameters on validation sets only.
- Each final test set is touched once per frozen model configuration.

### 8.6 Experiment matrix

| Exp | Train | Tune on | Test | Answers |
|---|---|---|---|---|
| E1 | A-train | A-val | A-test | In-domain performance |
| E1b | A-train (dedup) | A-val (dedup) | A-test (dedup) | In-domain without duplicate inflation |
| E2 | A-train | A-val | `B_clean` (all) | Out-of-dataset, train A → test B |
| E3 | B-train | B-val | B-test | In-domain on B |
| E4 | B-train | B-val | A-test minus overlap | Out-of-dataset, train B → test A |
| E5 (P1) | A-train + B-train | A-val + B-val | A-test and B-test separately | Does pooling help |

E1, E1b, E2, E3, E4 are required.

### 8.7 Models

| ID | Model | Notes |
|---|---|---|
| M0 | Majority-class baseline | Reference floor |
| M1 | TF-IDF word 1–2-grams + Logistic Regression | `class_weight` tuned on validation only |
| M2 | TF-IDF word + char 3–5-grams + Logistic Regression | Preferred classical candidate |
| M3 | DistilBERT (or similar compact encoder), fine-tuned | Run after M1/M2 are evaluated; same splits; cap epochs; log hardware and time |

Fit vectorisers on the current experiment's training set only. Log library versions, seeds, hyperparameter grid, chosen values, and the exact command.

### 8.8 Metrics

For every (experiment × model):

- Macro-F1 (headline), weighted-F1, accuracy (secondary, never alone).
- Per-class precision, recall, F1, support.
- Confusion matrix (counts and row-normalised).
- **False negatives per class**, including `Suicidal`, described as benchmark-label misses, not missed people.
- A coarse merged view (`Suicidal + Depressed` vs the rest) only as an analysis of label overlap, never as a risk score.
- Inference latency per sample (median and p95) on the stated machine.

**Uncertainty:**

- Bootstrap the test set (≥ 1,000 resamples) for 95% CIs on macro-F1 and per-class recall.
- Run ≥ 3 seeds (5 if compute allows) for models with random components; report mean ± SD.
- Compare models with a **paired bootstrap** of the macro-F1 difference. Claim "better" only if the 95% interval excludes 0.
- Report the **generalisation gap** `macro-F1(in-domain) − macro-F1(external)` with a bootstrap interval for A→B and B→A.

**Calibration (P1):** reliability diagram and expected calibration error in-domain and external. Never present a score as a probability of harm; never show scores in the participant UI.

### 8.9 Error analysis (required, privacy-safe)

- Sample up to ~50 errors per experiment, stratified by true class and error direction.
- Tag: negation, historical vs current, quoted/third-party, sarcasm/idiom, very short text, noisy spelling, multiple themes, label looks ambiguous or wrong.
- For external experiments add "dataset style difference" and report aggregate shift indicators (length per class, vocabulary overlap, top n-gram differences as terms only).
- Publish counts and paraphrased descriptions only; no verbatim examples in public docs.

### 8.10 Rule-engine benchmark (offline)

Run the deterministic safety rules over A-test and `B_clean` offline, without writing to the application database.

- Report, per dataset label, how often each rule category fires.
- Compare rule firing with classifier predictions (agreement table, disagreement counts).
- Interpretation: dataset labels are not ground truth for "needs human review", and the rules are not built to predict them. Present this as characterising rule behaviour on external text and as a source of failure cases to turn into new fixtures, not as accuracy.
- Any rule change made after seeing results increments `rule_set_version` and is re-tested on fixtures written or labelled by someone other than the implementer where possible.

### 8.11 Decision rules fixed in advance

- The headline model is the best A-val macro-F1 among M1–M3, chosen before looking at any test set, then reported on A-test and `B_clean` however the results look.
- If external macro-F1 is far below in-domain, that is the main finding. Do not tune against `B_clean`; if you do, label it a separate post-hoc experiment.
- If M3 does not beat M2 by a paired-bootstrap-significant margin, say so and keep M2 as the shipped research model.
- A dataset-gate failure stops the affected experiments; it is never silently skipped.

### 8.12 Deliverables

- `ml/notebooks/01_dataset_audit.ipynb`, `ml/notebooks/02_baseline_training.ipynb`
- `ml/src/prepare_data.py`, `audit_overlap.py`, `train.py`, `evaluate.py`, `predict.py`, `rules_benchmark.py`
- `ml/metrics/overlap_report.json`, `ml/metrics/*_metrics.json`, confusion matrix images
- `ml/splits/b_split_seed42.json`
- `docs/dataset-card.md`, `docs/model-card.md`, `docs/ml-evaluation-report.md`, `docs/ml-error-analysis.md`

### 8.13 Model card minimum content

Intended research-only use and prohibited uses; dataset sources, versions, licences, attribution; training/validation/test protocol; architecture and preprocessing; per-class metrics with intervals; error analysis; known biases and domain limits; why the model is excluded from safety decisions; model version, date, environment, reproduction command.

### 8.14 Evaluation report outline (`docs/ml-evaluation-report.md`)

1. Summary (three sentences, headline in-domain and external macro-F1 with CIs and the gap).
2. Datasets and gate results.
3. Overlap audit and rows removed.
4. Splits and protocol.
5. Results table (experiment × model).
6. Confusion matrices.
7. Paired model comparisons.
8. Calibration (if done).
9. Error analysis and dataset shift.
10. Rule-engine benchmark.
11. Limitations: label noise, unknown provenance, English only, social-media style, no source IDs, no atrocity-specific data, not clinically valid, not for safety decisions.
12. Reproduction commands and environment.

### 8.15 Reproduction commands (target)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r ml/requirements.txt

# raw files are gitignored; download manually from the Mendeley records
python ml/src/prepare_data.py --a data/raw/A.csv --b data/raw/B.csv --out data/processed
python ml/src/audit_overlap.py --a data/processed/A.parquet --b data/processed/B.parquet \
    --report ml/metrics/overlap_report.json

python ml/src/train.py     --exp E1 --model m2 --seed 42
python ml/src/evaluate.py  --exp E1 --model m2 --bootstrap 1000
# repeat for E1b, E2, E3, E4 and models m0..m3

python ml/src/rules_benchmark.py --data data/processed --out ml/metrics/rules_benchmark.json
```

---

## 9. Safety rule design

The deterministic layer is separate from the classifier. Use a small, inspectable rule set; do not claim it understands every nuance.

### 9.1 Initial rule categories

- `EXPLICIT_URGENT_LANGUAGE`: carefully defined phrases from the synthetic suite that trigger the demo urgent-flow message.
- `POSSIBLE_DISTRESS_LANGUAGE`: broad language that may warrant counsellor review but is not an emergency.
- `THREAT_FROM_OTHER_PERSON`: participant describes danger from another person.
- `HISTORICAL_OR_QUOTED_REFERENCE`: language appears to describe the past or quote someone.
- `PARTICIPANT_REQUESTED_REVIEW`: user chose "Request demo counsellor review".
- `UNCERTAIN_OR_UNSUPPORTED`: language or context cannot be assessed reliably.

### 9.2 Rule output schema

```json
{
  "analysis_id": "opaque-id",
  "message_id": "opaque-message-id",
  "rule_set_version": "rules-0.1.0",
  "signals": [
    {
      "rule_id": "POSSIBLE_DISTRESS_LANGUAGE",
      "category": "POSSIBLE_DISTRESS_LANGUAGE",
      "evidence_start": 12,
      "evidence_end": 38,
      "uncertainty": "context_requires_human_review"
    }
  ],
  "analysis_status": "COMPLETED"
}
```

Do not show numeric risk scores in the participant UI. Evidence offsets refer to the original stored text; normalisation must not silently shift them.

### 9.3 Reply templates

- Acknowledgement: "Thank you for sharing that. You do not need to provide more detail than you are comfortable with."
- Choice: "Would you prefer to continue, take a break, or end this demo session?"
- Review requested: "You requested a demo counsellor review. This creates a simulated case in the project dashboard; no real counsellor is monitoring it."
- Failure: "The demo could not assess this message. That does not mean there is no concern."

Avoid wording that implies the system knows exactly how someone feels, promises confidentiality beyond the real policy, or claims help is on the way.

---

## 10. Two independent state machines

Never store both concepts in one `status` column.

### 10.1 Case workflow (`cases.case_status`)

```text
NEW → IN_REVIEW → ACTION_RECORDED → CLOSED
  ├──────────────→ DUPLICATE   (requires canonical_case_id)
  └──────────────→ CANCELLED   (requires reason)
```

| State | Meaning |
|---|---|
| `NEW` | Created, waiting in the simulated queue |
| `IN_REVIEW` | Counsellor opened or acknowledged it |
| `ACTION_RECORDED` | Counsellor saved a review note or next step |
| `CLOSED` | Closed with a reason |
| `DUPLICATE` | Marked duplicate of a canonical case |
| `CANCELLED` | Cancelled with an explicit reason |

A system-wide pause is a configuration flag, not a case state.

### 10.2 Delivery workflow (`alert_outbox.delivery_status`)

```text
CREATED → QUEUED → DELIVERED_TO_DEMO_QUEUE
   └──────────────→ DELIVERY_FAILED → RETRY_PENDING → QUEUED
```

| State | Meaning |
|---|---|
| `CREATED` | Outbox row committed with the case |
| `QUEUED` | Worker accepted it for internal processing |
| `DELIVERED_TO_DEMO_QUEUE` | Visible in the local simulated queue |
| `DELIVERY_FAILED` | Internal queue operation failed; no delivery claim may be shown |
| `RETRY_PENDING` | Retry scheduled |

`IN_REVIEW` is a case state, not a delivery state. The demo never uses `SENT` to mean an external message went out.

### 10.3 Transaction and idempotency rules

- Create the case row and outbox row in one transaction.
- Idempotency keys on message submission and case creation.
- Worker delivery is idempotent. Retry only internal queue delivery.
- Every transition records actor, time, prior state, new state, and reason (audit rules in Section 11.5).

---

## 11. Data model, deletion, and audit

### 11.1 Tables (13)

| Table | Key fields | Purpose |
|---|---|---|
| `users` | `id`, `role`, `password_hash`, `created_at`, `disabled_at` | Seeded counsellor account |
| `participants` | `id`, `created_at`, `deleted_at`, `data_key_id` | Pseudonymous participant |
| `consent_records` | `id`, `participant_id`, `version`, `choice`, `age_attested`, `created_at` | Consent history |
| `sessions` | `id`, `participant_id`, `started_at`, `ended_at` | Conversation session |
| `messages` | `id`, `session_id`, `speaker`, `body_ciphertext`, `created_at`, `idempotency_key` | Source messages |
| `checkins` | `id`, `participant_id`, `value` (nullable), `skipped`, `scale_version`, `created_at` | Self-reported observations |
| `message_analyses` | `id`, `message_id`, `analysis_kind`, `version`, `output_json`, `analysis_status` | Separate rows for rules and research ML; never merged |
| `cases` | `id`, `participant_id`, `case_status`, `category`, `trigger_message_ids`, `dedupe_key`, `canonical_case_id`, `created_at` | Review workflow and evidence pointers |
| `case_summaries` | `id`, `case_id`, `ai_draft_json`, `human_version_json`, `source_message_ids`, `generator_version`, `review_status` | Draft and human version kept separate |
| `case_reviews` | `id`, `case_id`, `counsellor_id`, `note`, `action`, `created_at` | Human review record |
| `alert_outbox` | `id`, `case_id`, `delivery_status`, `attempt_count`, `last_error_code` | Internal simulated delivery |
| `deletion_requests` | `id`, `status`, `requested_at`, `completed_at` | Deletion tracking; participant reference nulled on completion |
| `audit_events` | `id`, `sequence`, `event_type`, `actor_role`, `metadata_json`, `previous_hash`, `event_hash`, `created_at` | Append-only hash-chained audit |

### 11.2 Data separation

- No raw messages in audit rows, application logs, URLs, or analytics.
- Rule outputs and classifier outputs live in separate rows.
- A summary references source message IDs and never replaces the source.
- No identity vault.

### 11.3 Encryption

Envelope encryption: a master key (from environment or secret store, never committed) wraps one data key per participant; `messages.body_ciphertext` uses that data key. Deleting the wrapped key is the "cryptographic erase" step. Backups taken before deletion may still hold ciphertext and the wrapped key; document this limit honestly.

### 11.4 Deletion workflow

1. `POST /me/deletion-request` inserts a `deletion_requests` row (`PENDING`) and immediately sets `participants.deleted_at`. All participant endpoints then return `404`/`410`, and no new derived writes are accepted.
2. A worker deletes messages, check-ins, analyses, summaries, reviews/notes, cases, outbox rows, and sessions for that participant, then destroys the wrapped data key.
3. Every background writer (summary, outbox, analysis) re-checks `deleted_at` inside its own transaction before writing.
4. Pending summary and outbox jobs for that participant are cancelled.
5. Append one audit event `DELETION_COMPLETED` with event type, timestamp, and system actor only.
6. Null the participant reference on the request row and mark it `COMPLETED`.
7. Document backup expiry separately; do not promise instant physical erasure from backups.

### 11.5 Audit design

A hash-chained append-only table cannot have old rows redacted without breaking verification, so linkable personal data is never written to it.

- **Allowed** in `metadata_json`: `event_type`, `actor_role`, `case_id` (opaque UUID), `from_state`, `to_state`, `rule_set_version`, `request_id`.
- **Forbidden:** participant ID, message IDs, session IDs, any text or summary content, IP addresses.
- After deletion, surviving `case_id` values point at rows that no longer exist. They are non-identifying; document this in `docs/privacy-and-threat-model.md`.
- Chain: canonicalise metadata JSON (stable key order, UTF-8); `event_hash = SHA256(previous_hash || canonical_payload)`.
- Revoke UPDATE/DELETE for the application role and add a trigger rejecting them.
- `scripts/verify_audit_chain.py` verifies order and hashes. Optionally export periodic chain-head checkpoints to a repo file.
- State the limit: a privileged database owner who rewrites the whole table can defeat the chain. Call it tamper-evident, never immutable or tamper-proof.

---

## 12. API

Base path `/api/v1`. JSON only. UTC ISO-8601 timestamps. UUID identifiers.

### 12.1 Conventions

- Participant auth: server-issued opaque session token in an HttpOnly, Secure, SameSite=Strict cookie. The server maps it to the participant; the client never supplies a trusted participant ID.
- Counsellor auth: seeded account, argon2id or bcrypt hash, short-lived session cookie, rate-limited login.
- Retryable writes carry an `Idempotency-Key` header. Same key and same payload returns the original response; same key and different payload returns `409`.
- No message text, participant IDs, or case content in URLs or query strings. Path IDs are opaque UUIDs and always ownership-checked.
- One error envelope: `{"error": {"code": "...", "message": "<generic>", "request_id": "..."}}`. No stack traces; never echo user text.
- Return `404`, not `403`, for another participant's resources, and record a denied-access audit event with metadata only.

### 12.2 Public and bootstrap

| Method | Route | Purpose | Notes |
|---|---|---|---|
| `GET` | `/health` | Liveness and DB reachability | No version strings |
| `GET` | `/consent/current` | Consent text, version, demo disclaimer | Cacheable, no personal data |
| `POST` | `/participants` | Create pseudonymous participant and issue session cookie | Rate-limited by IP; empty body; no PII accepted |

### 12.3 Participant

| Method | Route | Purpose | Notes |
|---|---|---|---|
| `POST` | `/consent` | Record decision | `{version, choice: "granted"\|"declined", age_attested}`; `granted` requires `age_attested: true`; `declined` blocks further writes. Idempotent |
| `POST` | `/consent/withdraw` | Withdraw consent | Blocks new storage immediately; does not auto-delete; explains deletion option |
| `POST` | `/sessions` | Start session | Requires active consent |
| `POST` | `/sessions/{session_id}/messages` | Submit message | `Idempotency-Key` required; runs pipeline in 6.1 |
| `GET` | `/sessions/{session_id}/messages` | Read own messages | Session owner; paginated |
| `POST` | `/sessions/{session_id}/review-requests` | Request simulated counsellor review | Always creates a case (`PARTICIPANT_REQUESTED_REVIEW`) regardless of analysis; response says it is simulated |
| `POST` | `/sessions/{session_id}/end` | End session | Idempotent |
| `POST` | `/checkins` | Submit or skip check-in | `{value: 1-5 \| null, skipped, scale_version}`; `skipped: true` requires `value: null`; stored as NULL |
| `GET` | `/checkins` | Read own check-ins | Observations plus missing intervals |
| `POST` | `/me/deletion-request` | Delete all own demo data | Starts workflow 11.4 |
| `GET` | `/me/deletion-request/{id}` | Poll status | `PENDING` → `COMPLETED` |

### 12.4 Counsellor

| Method | Route | Purpose | Notes |
|---|---|---|---|
| `POST` | `/auth/login` | Login | Rate-limited, generic failure message, metadata-only audit event |
| `POST` | `/auth/logout` | Logout | Server-side session revoked |
| `GET` | `/counsellor/cases` | List cases | Filters: `case_status`, `delivery_status`, `category`; rows contain no message text |
| `GET` | `/counsellor/cases/{case_id}` | Case detail | Rule signals, rule-set version, triggering messages only, check-ins, summary draft; writes `CASE_VIEWED` audit; **no classifier output** |
| `POST` | `/counsellor/cases/{case_id}/summary` | Generate or regenerate AI draft | Bounded window; schema-validated; labelled fallback if needed |
| `PUT` | `/counsellor/cases/{case_id}/summary` | Edit | Stores human version; AI draft retained |
| `POST` | `/counsellor/cases/{case_id}/summary/approve` | Approve or reject | `{decision, reason}` |
| `POST` | `/counsellor/cases/{case_id}/review` | Add review note or action | May move state to `ACTION_RECORDED` |
| `POST` | `/counsellor/cases/{case_id}/transition` | Change `case_status` | `{to, reason}`; server enforces 10.1; reason required for `CLOSED`, `DUPLICATE`, `CANCELLED`; `DUPLICATE` requires `canonical_case_id` |
| `GET` | `/counsellor/cases/{case_id}/audit` | Case audit timeline | IDs and event types only |

### 12.5 Research (separate from case review)

| Method | Route | Purpose | Access |
|---|---|---|---|
| `GET` | `/research/model-info` | Model card metadata and headline metrics | Counsellor session |
| `POST` | `/research/classify` | Classify a pasted **synthetic** sample | Counsellor session; rate-limited (e.g. 30/min); max 2,000 characters; never stored in `messages`; never linked to a participant or case |

### 12.6 Authorisation matrix

| Resource | Participant (own) | Participant (other) | Counsellor | Anonymous |
|---|---|---|---|---|
| Consent, sessions, messages, check-ins | read/write | 404 | only messages cited by a case | none |
| Case list, detail, summary | none | none | read/write | none |
| Research endpoints | none | none | read | none |
| Audit timeline | none | none | read (case-scoped) | none |

### 12.7 API acceptance tests

| Test | Expectation |
|---|---|
| Message POST without consent | `409`, zero rows in `messages` |
| Message POST after withdrawal | `409`, zero new rows |
| Consent `granted` without age attestation | Rejected |
| Participant A requests B's session | `404`, audit event recorded |
| Retry with same idempotency key | One message row, same response |
| Same key, different body | `409` |
| Review request with no rule match | Case created, category `PARTICIPANT_REQUESTED_REVIEW` |
| Classifier raises exception | Message stored, rules ran, case outcome unchanged |
| Safety rules raise exception | `analysis_status = FAILED`, failure template, no "no concern" text |
| Check-in skip | NULL row, excluded from chart, shown as a gap |
| Case detail response | Contains no classifier output |
| Deletion during running summary job | No summary row exists afterwards |
| Audit tamper | Verification script fails after an edit, delete, or reorder |
| Case list response | No message body in any row |

---

## 13. Edge-case register

The 62-case catalogue is kept as a test catalogue. Implement the P0 set in the five-week build; keep the rest as documented exclusions. The app is English-only and adult-only. "Expected behaviour" means application behaviour to verify, not a clinical conclusion.

**P0 automated fixtures:** EC-01, 05, 06, 09, 10, 11, 12, 13, 14, 17, 18, 19, 20, 23, 24, 26, 27, 28, 29, 30, 31, 32, 34, 35, 36, 39, 40, 41, 42, 43, 44, 45, 46, 47, 49, 50, 51, 54, 55, 57, 58, 61, 62.

**P1 fixtures:** EC-07, 15, 16, 21, 22, 25.

**Documented exclusions** (state the limitation honestly and never pretend the situation was assessed): EC-02, 03, 04 (non-English or code-mixed input; mark as unsupported/uncertain), EC-08 (speech), EC-33 (no supervisor process), EC-37, 38 (no verified resource directory or location policy), EC-48 (no revocation infrastructure beyond the seeded login), EC-52 (no production backups), EC-53 (no load hardening), EC-56, 59, 60 (need a separately reviewed deployment context).

### 13.1 Language and meaning

| ID | Condition | Naive-system risk | Expected behaviour |
|---|---|---|---|
| EC-01 | Unsupported language | Wrongly "low risk" | Mark unsupported/uncertain; do not claim it was assessed; ask to continue in English or exit |
| EC-02 | Code-switching | Missed context | Mark as unsupported/uncertain in this English-only MVP |
| EC-03 | Transliteration, phonetic text | Keywords missed | Excluded; mark uncertain |
| EC-04 | Slang, idiom, cultural metaphor | False alarm or miss | Excluded; do not assume literal meaning |
| EC-05 | Sarcasm or dark humour | Joke read as intent | Use context and uncertainty; sentiment alone must not trigger or dismiss a safety event |
| EC-06 | Very short message ("help", "stop", "no") | Not enough context | Ask a simple clarifying question or offer the demo review request; do not invent context |
| EC-07 | Long, fragmented message | Truncation loses content | Safe size limits; chunk with context boundaries; preserve exact source references |
| EC-08 | Speech-to-text artefacts | Bad transcription | Out of scope |

### 13.2 Temporal, speaker, and narrative context

| ID | Condition | Naive-system risk | Expected behaviour |
|---|---|---|---|
| EC-09 | "I wanted to die years ago" | Historical read as current | Label historical unless present context says otherwise; still respond compassionately |
| EC-10 | "I do not want to hurt myself" | Negation ignored | Parse negation; do not trigger on the keyword alone |
| EC-11 | Quoting another person's threat | Quote read as intent | Identify the quotation; distinguish threat to participant from participant intent |
| EC-12 | Fiction, lyrics, news, homework | Content attributed to participant | Treat pasted material as untrusted/quoted; clarify who it describes |
| EC-13 | Third party in danger | Wrong person assigned risk | Record subject as third party; do not attribute to participant |
| EC-14 | Threat from someone nearby | Only self-harm checked | Show the generic demo limitation message; create a simulated case only under the documented rule; never claim real help was contacted |
| EC-15 | Contradictory statements across sessions | One ignored | Preserve chronology; show contradiction and uncertainty to the reviewer |
| EC-16 | Signal no longer current | Stale alert stays active | Keep history; counsellor closes with a reason; never silently erase |

### 13.3 Emotional and conversational cases

| ID | Condition | Naive-system risk | Expected behaviour |
|---|---|---|---|
| EC-17 | Negative sentiment without danger | False positives | Negative sentiment alone is never crisis |
| EC-18 | Positive tone with explicit danger | False negative | Evaluate meaning, not sentiment |
| EC-19 | Person won't disclose details | Coercive questioning | Respect the boundary; continue generally or end |
| EC-20 | Person goes silent | Silence read as recovery | Infer nothing; no repeated intrusive prompts |
| EC-21 | Returns after a long gap | Old context treated as current | Confirm context gently; show date gaps |
| EC-22 | Repeated reassurance seeking | Dependency | Avoid "only I understand you"; encourage human/community support without pressure |
| EC-23 | Asks for diagnosis | Overclaim | Explain limits; suggest qualified professional assessment |
| EC-24 | Asks for medication or dosage | Unsafe advice | Do not prescribe; direct to a qualified professional or emergency help when urgent |
| EC-25 | Angry at system or reviewer | Defensive response | Acknowledge frustration; offer stop or correction |

### 13.4 Crisis and escalation cases

| ID | Condition | Naive-system risk | Expected behaviour |
|---|---|---|---|
| EC-26 | Direct immediate self-harm intent | Delay or miss | Fixed demo limitation/safety screen; simulated case under the rule; never claim a real person was alerted |
| EC-27 | Self-harm thoughts, imminence unclear | Over/under-escalation | Preserve uncertainty and evidence; do not infer imminence; reviewed wording and simulated path only |
| EC-28 | Explicit threat to another person | Ignored or misattributed | Distinguish speaker and subject; demo limitation message; no external contact or real-world escalation claim |
| EC-29 | Possible overdose or serious injury | Chat delays emergency care | Do not manage in chat; fixed message that the demo is unmonitored and immediate local emergency help must be sought |
| EC-30 | Asks for a counsellor, no risk words | Request missed | Create a simulated case regardless of any analysis; say clearly no live counsellor is monitoring |
| EC-31 | No counsellor on duty | False promise of monitoring | State no real counsellor monitors the demo; label the case simulated; no unverified resource details |
| EC-32 | Internal queue down | Alert silently lost | Store the outbox event transactionally; retry idempotently; show pending/failed; never claim receipt |
| EC-33 | Reviewer never acknowledges | Case unseen | Show as awaiting review; no supervisor exists in this MVP |
| EC-34 | Duplicate alerts from repeated messages | Flooding | Dedupe by participant, category, window; keep all triggering evidence |
| EC-35 | False positive | Unnecessary distress | Counsellor can reject with a reason |
| EC-36 | False negative | Dangerous confidence in "normal" | Classifier is never safety clearance; evaluate missed benchmark cases; participant-requested review is independent of any model |
| EC-37 | Cannot safely call anyone | Impractical generic advice | Do not provide unverified local instructions or imply support exists |
| EC-38 | Location unknown | Wrong emergency number | Do not infer location; do not display an unverified number |

### 13.5 Product, data, and infrastructure

| ID | Condition | Naive-system risk | Expected behaviour |
|---|---|---|---|
| EC-39 | Consent missing or expired | Processing without permission | Reject storage/analysis; request consent again |
| EC-40 | Consent withdrawn mid-session | Messages still analysed | Stop new storage/analysis; explain next steps; deletion per policy |
| EC-41 | Two tabs send at once | Duplicates | Idempotency keys and transaction-safe writes |
| EC-42 | Network drops after send | Unknown save state | Show pending/sent/failed; retry idempotently |
| EC-43 | LLM timeout | Hang or invented reply | Safe fallback message; safety path independent; log failure without raw content |
| EC-44 | Malformed model JSON | Bad data enters workflow | Validate schema; reject; mark failed/uncertain; fallback |
| EC-45 | Summary invents a fact | Misleads counsellor | Require evidence IDs; factuality checks; reviewer sees sources; reject unsupported summary |
| EC-46 | Prompt injection in user text | Role break or leak | Treat text as untrusted; no tools; schema validation and isolation |
| EC-47 | Participant ID guessed or changed | Cross-user leak | Server-side ownership checks on every request |
| EC-48 | Reviewer account revoked mid-case | Continued access | Excluded beyond the seeded login |
| EC-49 | Database unavailable | Corruption or false claims | Fail visibly; do not claim saved or delivered |
| EC-50 | Clock or timezone mismatch | Wrong timeline | Store UTC; render local time clearly; test boundaries |
| EC-51 | Deletion arrives during summary job | Data reappears | Re-check deletion state before each derived write; cancel pending jobs |
| EC-52 | Backup restore reintroduces data | Broken promise | Excluded; documented limit |
| EC-53 | Traffic spike or abuse | Outage | Basic rate limits only; heavier hardening excluded |
| EC-54 | Logs contain raw text or secrets | Breach | Structured redacted logs; secret/PII scanning |
| EC-55 | Back button or shared cache shows prior case | Exposure | Clear sensitive state on logout/timeout; no case content in URLs or persistent cache |
| EC-56 | Rule or model changes mid-case | Unreproducible results | Version every analysis (full change control excluded) |

### 13.6 Safeguarding and vulnerable-user cases

| ID | Condition | Naive-system risk | Expected behaviour |
|---|---|---|---|
| EC-57 | May be under 18 | Adult workflow inappropriate | Block the demo, store nothing further, do not improvise a child workflow |
| EC-58 | Coerced to use the app | Consent not free | Safe exit; continued use is not consent; no compulsory monitoring |
| EC-59 | Fears the counsellor or institution | Alert raises danger | Excluded beyond explaining who can see data and allowing the person to stop |
| EC-60 | Interpreter or worker present | Private disclosure exposed | Excluded |
| EC-61 | Disability or low literacy | Interface excludes user | Keyboard and screen-reader support, plain language, scalable text, low-bandwidth layout, tested |
| EC-62 | Monitored or unsafe environment | Notifications or chat expose them | Discreet mode, no sensitive notifications, quick exit, shared-device warning |

---

## 14. Evaluation and test plan

### 14.1 ML evaluation

Section 8 is the required ML evidence. Do not evaluate the classifier only on hand-written cases created by the same developer.

### 14.2 Summary factuality test (P1 if you fall back to extractive summaries)

Create 30 synthetic case fixtures with known source messages and manually authored expected facts. For each generated claim verify: (1) it has at least one valid source ID, (2) the source is in the selected case window, (3) the source text supports the claim, (4) it adds no diagnosis, intent, date, identity, or event not in the source. Report claim-to-evidence validity rate, unsupported claim count, invalid or missing ID count, and human edit/reject count. A reference ID is necessary but not sufficient; check support manually. If you ship only extractive summaries, this test is nearly trivial, so reword any "AI-generated summaries" claim in your CV accordingly.

### 14.3 Safety-rule evaluation

- Use an independently reviewed fixture set where possible: a second person writes or labels at least a subset.
- Report per-category true positives, false positives, false negatives, and uncertain cases.
- Add the external benchmark characterisation from Section 8.10.
- Do not claim clinical sensitivity or safety.

### 14.4 Testing layers

| Layer | Required tests |
|---|---|
| Unit | Rule precedence, negation, quote/historical markers, evidence offsets, state transitions, hash chain |
| API | Section 12.7 |
| Integration | Message → rules → case/outbox → queue; summary → evidence validation; deletion → derived-data cleanup |
| ML | Dataset audit, training reproducibility, locked-test metrics, classifier-outage isolation |
| Browser | Consent, chat, stop, review request, counsellor review, summary edit, close case |
| Failure | LLM timeout, malformed JSON, DB outage, outbox failure, duplicate requests, concurrent deletion |
| Security | IDOR, XSS, CSRF where applicable, rate limits, secret scanning, log redaction, audit tamper |

### 14.5 Release and demo gates

- [ ] No critical cross-participant access defect.
- [ ] Declined or withdrawn consent blocks stored chat.
- [ ] Classifier cannot alter safety outcomes, and case detail shows no classifier output.
- [ ] Safety-analysis failure never renders "no concern detected".
- [ ] Every case has traceable evidence.
- [ ] Summary claims reference valid messages.
- [ ] Case and delivery state machines are independent.
- [ ] Deletion covers pending summary and outbox jobs.
- [ ] Audit chain verification passes and detects tampering.
- [ ] Synthetic-only mode is visible on participant and counsellor screens.
- [ ] Dataset gate and overlap audit are documented.
- [ ] README documents dataset licences, attribution, and limitations.

---

## 15. Frontend

### 15.1 Participant

1. **Welcome and disclaimer:** obvious academic-demo warning.
2. **Consent and 18+ attestation:** short plain-language statement.
3. **Chat:** stop control, demo status label, no sensitive notifications, "Request demo counsellor review" button.
4. **Check-in:** one optional 1–5 response with skip.
5. **Privacy:** withdraw consent, delete demo data.

### 15.2 Counsellor

1. **Login** (seeded account).
2. **Queue:** simulated status, category, created time; no narrative in rows.
3. **Case detail:** rule flag and version, source messages, check-ins, summary draft.
4. **Review:** edit, approve, reject summary; add note; transition state.
5. **Audit timeline:** metadata only.
6. **Research page:** model card metadata, headline metrics, and the synthetic-sample classify tool, with the banner "Experimental NLP output — not used for safety decisions."

### 15.3 UX requirements

- Responsive desktop and mobile; keyboard navigation; visible focus; readable contrast.
- Do not rely on red/green alone; no panic-inducing colours, countdowns, flashing, or auto-play.
- Quick exit clears the visible conversation panel only; never claim it deletes backend data unless the deletion endpoint ran.

---

## 16. Repository structure

```text
mental-health-monitoring/
├── README.md
├── PROJECT_PLAN_V3_FINAL.md
├── .env.example
├── .gitignore
├── docker-compose.yml
├── frontend/
│   └── src/
│       ├── app/
│       ├── components/
│       └── features/
│           ├── consent/
│           ├── chat/
│           ├── checkins/
│           ├── counsellor-queue/
│           ├── case-review/
│           └── research/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── auth/
│   │   ├── db/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── rules/
│   │   └── services/
│   │       ├── conversation_templates.py
│   │       ├── safety_rules.py
│   │       ├── research_classifier.py
│   │       ├── summary_service.py
│   │       ├── case_service.py
│   │       ├── outbox_worker.py
│   │       ├── deletion_service.py
│   │       └── audit_service.py
│   └── tests/
├── ml/
│   ├── data/                  # gitignored raw and processed data
│   ├── splits/                # row-ID split files (committed, no text)
│   ├── notebooks/
│   ├── src/
│   │   ├── prepare_data.py
│   │   ├── audit_overlap.py
│   │   ├── train.py
│   │   ├── evaluate.py
│   │   ├── predict.py
│   │   └── rules_benchmark.py
│   └── metrics/
├── docs/
│   ├── architecture.md
│   ├── dataset-card.md
│   ├── model-card.md
│   ├── ml-evaluation-report.md
│   ├── ml-error-analysis.md
│   ├── privacy-and-threat-model.md
│   ├── test-plan.md
│   └── limitations.md
├── scripts/
│   ├── seed_demo_data.py
│   ├── reset_demo_db.py
│   └── verify_audit_chain.py
└── tests/
    └── e2e/
```

Never commit dataset files, secrets, `.env`, local databases, or model artefacts with unclear licences.

---

## 17. Five-week roadmap

The critical path is one usable vertical slice plus the cross-dataset ML evaluation. Write each module's fixture tests as you build it, not at the end.

### Week 1: foundation, consent, identity

- [ ] Repo, React/Vite frontend, FastAPI backend, PostgreSQL, Docker Compose, `.env.example`, `.gitignore`, linting, basic CI.
- [ ] Migrations for users, participants (with `data_key_id`), consent (with `age_attested`), sessions, messages.
- [ ] `POST /participants`, cookie sessions, `/auth/login` and `/auth/logout` for the seeded counsellor.
- [ ] Disclaimer and consent screens; backend consent checks; cross-user access tests.
- [ ] Envelope encryption with an environment-based master key.

**Deliverable:** consent and pseudonymous sessions work; nothing is stored before consent.

### Week 2: chat, check-ins, safety rules

- [ ] Chat UI and reviewed reply templates; no free-form LLM chat.
- [ ] Optional check-in with skip and NULL handling.
- [ ] Versioned rule engine with evidence spans, uncertainty, and failure handling.
- [ ] `review-requests` endpoint and its test.
- [ ] First 20–25 P0 edge-case fixtures; verify rules run with the ML service disabled.

**Deliverable:** participant flow works end to end; rule outputs are explainable and traceable.

### Week 3: ML evaluation (P0 milestone)

- [ ] Days 1–2: dataset gate and overlap audit for A and B; record licences exactly as seen; fix the thresholds before any test result.
- [ ] M0–M2 on E1 and E1b; then E2, E3, E4.
- [ ] Start M3 (DistilBERT) on the same splits.
- [ ] Bootstrap CIs, per-class false negatives, error analysis, dataset card and model card.
- [ ] Research adapter and Research page; the isolation test (classifier on/off/error → identical case outcomes; case detail has no classifier field).

**Deliverable:** reproducible benchmark with an honest evaluation report.

### Week 4: cases, summaries, deletion, audit

- [ ] Cases, case evidence, outbox, reviews, and the two state machines; case + outbox in one transaction.
- [ ] Counsellor queue and case detail.
- [ ] Summary generate / edit / approve endpoints, schema validation, deterministic fallback.
- [ ] **Deletion workflow and hash-chained audit with verification script** (moved up from Week 5).

**Deliverable:** a simulated case is created, reviewed with source evidence, and closed; deletion and audit tamper tests pass.

### Week 5: hardening, rule benchmark, demo

- [ ] Rule-engine benchmark on external data (Section 8.10).
- [ ] Expand tests to all applicable P0 edge cases; run API, integration, E2E, security, and failure tests.
- [ ] P1 longitudinal chart only if P0 is stable.
- [ ] README, architecture diagram, dataset and model cards, evaluation report, limitations.
- [ ] Record the 6–8 minute demo (synthetic data only).

**Deliverable:** reproducible portfolio project with documented ML results and a defensible limitations section.

### 17.1 Priority matrix

| Module | Priority | Week | Completion evidence |
|---|---|---:|---|
| Consent, identity, 18+ attestation | P0 | 1 | API and browser tests |
| Chat and templates | P0 | 2 | Synthetic flow works |
| Check-ins | P0 | 2 | NULL and skip stored correctly |
| Deterministic safety rules | P0 | 2 | Fixtures and traceable outputs |
| Review-request endpoint | P0 | 2 | EC-30 test passes |
| Dataset gate and overlap audit | P0 | 3 | `overlap_report.json`, dataset card |
| E1–E4 with CIs (M0–M2) | P0 | 3 | Evaluation report |
| DistilBERT comparison (M3) | P0-lite | 3 | Paired comparison vs M2 |
| Classifier isolation | P0 | 3 | Integration test |
| Cases, outbox, two state machines | P0 | 4 | Lifecycle tests |
| Counsellor review and summaries | P0 | 4 | Evidence visible, review audited |
| Deletion and audit chain | P0 | 4 | Deletion and tamper tests |
| Rule-engine external benchmark | P0 | 5 | `rules_benchmark.json` |
| Longitudinal chart | P1 | 5 | Gaps and sample count visible |
| E5 and calibration | P1 | if time | Report section |
| Public deployment | P1 | if time | Synthetic-only demo and reset |

### 17.2 What to cut, in order

1. Public deployment.
2. Longitudinal chart beyond a plain plot.
3. E5 and calibration.
4. LLM summary generation (keep the extractive evidence-linked summary).
5. Last of all, the DistilBERT comparison.

**Never cut:** the dataset gate, the overlap audit, E1–E4 with confidence intervals, classifier isolation tests, consent, evidence links, separate case and delivery state, and the synthetic-only boundary.

---

## 18. Definition of done

### Product

- [ ] Consent and 18+ attestation are required before message storage.
- [ ] Participant ID is pseudonymous and server-generated.
- [ ] Replies come from reviewed templates.
- [ ] Check-ins support skip and NULL.
- [ ] Safety rules run independently of the classifier.
- [ ] Participant can request a simulated counsellor review.
- [ ] Counsellor can inspect evidence, review, and close a case.
- [ ] Summaries are labelled AI-generated drafts until approved.
- [ ] Alerts and queue are visibly simulated.

### ML

- [ ] Licence text, provenance, and attribution documented for each dataset.
- [ ] Dataset gate and overlap audit recorded.
- [ ] E1, E1b, E2, E3, E4 evaluated with M0–M2 and, if feasible, M3.
- [ ] Macro-F1 with bootstrap CIs, per-class precision/recall/F1, and false negatives reported.
- [ ] Generalisation gap reported.
- [ ] Error analysis and limitations written.
- [ ] Rule-engine benchmark on external data recorded.
- [ ] Model output cannot change case creation or status; case detail shows no classifier output.
- [ ] Everything reproducible from documented commands.

### State, privacy, security

- [ ] Case and delivery workflows have separate columns and tests.
- [ ] Case and outbox creation is transactional and idempotent.
- [ ] Audit events follow the allow-list and contain no linkable personal data.
- [ ] Hash-chain verification detects a modified row.
- [ ] Deletion removes conversation content and derived artefacts and cannot be undone by pending jobs.
- [ ] No cross-user access defect remains.
- [ ] Secrets and raw datasets are not committed.

### Documentation

- [ ] README with one-command local setup and reset.
- [ ] Architecture diagram and API outline up to date.
- [ ] Dataset card, model card, evaluation report, error analysis.
- [ ] Safety and test report with edge-case coverage.
- [ ] Limitations state that this is not clinical, diagnostic, predictive, or emergency software.

---

## 19. Six-to-eight-minute demo

Use only synthetic examples. Never use a real survivor's narrative.

| Time | Show | Message |
|---:|---|---|
| 0:00–0:40 | Problem, scope, disclaimer | A support-workflow prototype, not clinical software |
| 0:40–1:30 | Consent, attestation, pseudonymous session | Consent and data minimisation are built in |
| 1:30–2:30 | Chat and optional check-in | User-controlled input; constrained replies |
| 2:30–3:20 | Safety rule result | Transparent rule creates an explainable simulated signal |
| 3:20–4:30 | Counsellor queue and case summary | Claims link to source messages and need human review |
| 4:30–5:50 | ML results | Datasets and gate, in-domain vs cross-dataset macro-F1 with CIs, per-class recall, false negatives, limitations |
| 5:50–6:40 | One failure case | Unsupported language or model failure never becomes "safe" |
| 6:40–7:30 | Architecture and limits | Classifier isolated; no real counsellor alerted |

Do not demonstrate all 62 edge cases live. Show two or three and report automated coverage.

---

## 20. Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Dataset labels noisy or ambiguous | Invalid conclusions | Inspect labels; error analysis; benchmark labels only |
| Dataset provenance or licence unclear | Legal/ethical uncertainty | Dataset gate; record licence text as seen; stop if terms conflict |
| Datasets overlap or one is derivative of the other | Inflated cross-dataset results | Overlap audit; `B_clean`; downgrade the claim if overlap is high |
| Domain differs from target population | Poor transfer | State domain shift; no claim about atrocity-affected adults |
| Classifier false negatives | Unsafe reliance | Never gates safety; report per-class false negatives |
| Classifier label anchors a reviewer | Biased human review | Classifier output only on the Research page |
| Rules miss contextual meaning | False negatives or positives | Uncertainty, evidence, independent fixtures, external benchmark, no safety guarantee |
| Summary invents facts | Misleading note | Evidence IDs, validation, human approval |
| Audit blocks deletion promise | Privacy mismatch | Allow-listed, non-linkable audit payloads |
| Scope expands | Unfinished prototype | Priority matrix and cut order |
| Audit described too strongly | Misleading claim | Say tamper-evident, document owner limitation |
| User mistakes demo for a live service | Harm or confusion | Persistent synthetic-only label |

---

## 21. First ten tasks

1. Create the repository and commit this plan as `PROJECT_PLAN_V3_FINAL.md`.
2. Add a README with the synthetic-only warning and local setup target.
3. Start React/Vite, FastAPI, and PostgreSQL with Docker Compose.
4. Create migrations for participants, consent, sessions, messages, users.
5. Implement `POST /participants`, consent with age attestation, and cookie sessions with server-side checks.
6. Build the smallest chat UI with curated replies.
7. Add check-ins with NULL and skip support.
8. Implement the versioned rule service with fixture tests and the review-request endpoint.
9. Download both datasets, complete the dataset gate and overlap audit, then build M0–M2.
10. Only after the classifier and rules are proven isolated, build cases, outbox, and counsellor review.

---

## 22. CV and portfolio positioning

**Title:** AI-Assisted Longitudinal Distress Signal Monitoring and Human Case Review (Research Prototype)

**Description:** Built a privacy-first support-workflow prototype with pseudonymous sessions, self-reported check-ins, explainable safety rules, and simulated counsellor review with evidence-linked summaries. Evaluated five-class NLP text classifiers (TF-IDF + logistic regression, DistilBERT) in-domain and across two independently packaged benchmark datasets, reporting macro-F1 with bootstrap confidence intervals, per-class false negatives, overlap and leakage audits, and error analysis. Kept ML outputs isolated from all safety decisions. Synthetic data only; not clinically validated.

Do not claim clinical validation, suicide prediction, real-time crisis detection, atrocity-specific data, or deployment with real people. Only mention DistilBERT or cross-dataset results if you actually ran them.

---

## 23. Sources

### Datasets (verify on the live records and the downloaded files)

- *MentalDistress*, Mendeley Data v1: https://data.mendeley.com/datasets/twbypxgzym (DOI `10.17632/twbypxgzym.1`)
- *MentalDistress*, Mendeley Data v2: https://data.mendeley.com/datasets/b42wr437hg (DOI `10.17632/b42wr437hg.2`)
- Licence: read it on each record; do not assume.

### Engineering and safety references

- WHO, *Ethics and governance of artificial intelligence for health*: https://www.who.int/publications/i/item/9789240029200
- NIST, *AI Risk Management Framework*: https://www.nist.gov/itl/ai-risk-management-framework
- OWASP, *Top 10 for Large Language Model Applications*: https://owasp.org/www-project-top-10-for-large-language-model-applications/
- W3C, *WCAG*: https://www.w3.org/WAI/standards-guidelines/wcag/
- OWASP, *Application Security Verification Standard*: https://owasp.org/www-project-application-security-verification-standard/

---

## Final build principle

Build one complete, inspectable vertical slice and one reproducible, honestly evaluated ML experiment. The application demonstrates consent, privacy, explainable signals, evidence-linked summaries, and human review. The classifiers demonstrate applied NLP evaluation, including how well they hold up on data they were not trained on. Neither component is allowed to claim more than the evidence supports.
