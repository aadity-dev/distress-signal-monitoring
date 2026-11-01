# Privacy Architecture and Threat Model

## 1. Threat Model & Assets

### Protected Assets
1. **Participant Pseudonymity:** Participant identities must remain anonymous. No legal names, phone numbers, email addresses, or physical locations are collected.
2. **Message Confidentiality:** Stored messages must not be readable in plaintext from database dumps or unauthorized participant sessions.
3. **Audit Trail Integrity:** System actions must be tamper-evident without leaking personal or identifying information.

### Threat Scenarios & Mitigations
- **Threat T1: Insecure Direct Object Reference (IDOR) / Cross-Participant Read/Write**
  - *Mitigation:* Strict server-side ownership checks on every route using `Participant.session_token`. Querying another participant's session ID returns `404 Not Found` (never 403), preventing user enumeration.
- **Threat T2: Database Compromise or Backup Leak**
  - *Mitigation:* Envelope encryption via AES-256-GCM. Each participant has a unique random 256-bit data key encrypted under the master key. Message bodies are stored strictly as ciphertext.
- **Threat T3: Audit Log Privacy Leakage**
  - *Mitigation:* Strict metadata allow-list for `audit_events.metadata_json`. Forbidden fields: participant IDs, message IDs, session IDs, plaintext message text, IP addresses.
- **Threat T4: Tampering with Historical Audit Records**
  - *Mitigation:* SHA-256 append-only hash chain ($H_i = \text{SHA256}(H_{i-1} \parallel \text{CanonicalJSON}(M_i))$). Verified via `scripts/verify_audit_chain.py`.
- **Threat T5: Anchoring Bias in Case Review**
  - *Mitigation:* Experimental ML outputs are excluded from case detail review views. Counsellors evaluate transparent deterministic rule spans and source evidence without automated probabilistic bias.

## 2. Deletion & Cryptographic Erasure Workflow (Section 11.4)

When a participant issues a deletion request:
1. `participants.deleted_at` is set immediately.
2. The wrapped AES-256 data key is set to `NULL` (cryptographic erase).
3. All messages, check-ins, analyses, summaries, case reviews, cases, outbox records, and sessions are cascade-deleted.
4. Background jobs re-verify `deleted_at is None` before executing any write operations, preventing resurrection of deleted state.
5. A non-identifying `DELETION_COMPLETED` audit event is recorded.
