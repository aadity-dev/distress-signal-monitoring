# System Limitations & Safety Disclaimers

## 1. Academic Research Prototype Notice

This application is an academic demonstration engineered to study privacy-preserving architectures, explainable distress signal monitoring, evidence-linked summaries, and cross-dataset NLP evaluation.

It is **NOT**:
- A clinical triage or emergency dispatch system.
- A medical diagnostic or prognostic software.
- A replacement for human clinical care or psychiatric evaluation.
- Clinically validated on real patient or survivor populations.

## 2. Technical and Operational Limitations

1. **Synthetic Data Only:** The live demonstration is tested and configured exclusively for synthetic, non-traumatic text inputs.
2. **Language Coverage:** The system currently evaluates English text only (`en-IN` formatting). Non-English or code-mixed inputs are marked `UNCERTAIN_OR_UNSUPPORTED` and are not assessed.
3. **Adults 18+ Only:** The workflow relies on self-attestation. No child-safeguarding or minor triage workflows are implemented.
4. **Simulated Alerts:** The alert outbox and case review queue are strictly local and simulated. No live external notifications (SMS, email, phone, emergency services) are dispatched.
5. **Backup Expiry:** While the active database deletes records and erases cryptographic keys immediately upon request, historical offline database backups (if configured in production environments) may retain ciphertext until standard backup retention schedules expire.
6. **Benchmark Annotations:** NLP dataset categories reflect external third-party crowd annotations. Categories such as `Suicidal` are benchmark statistical classes, not verified clinical danger scores.
