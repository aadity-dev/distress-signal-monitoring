export interface Participant {
  id: string;
  created_at: string;
}

export interface ConsentRecord {
  status: string;
  version: string;
  choice: 'granted' | 'declined' | 'withdrawn';
  age_attested: boolean;
  created_at: string;
}

export interface MessageItem {
  id: string;
  speaker: 'participant' | 'system';
  text: string;
  created_at: string;
}

export interface Checkin {
  id: string;
  value: number | null;
  skipped: boolean;
  scale_version: string;
  created_at: string;
}

export interface CheckinHistory {
  observations: Checkin[];
  total_count: number;
  valid_count: number;
  change_indicator: string | null;
}

export interface CaseListItem {
  id: string;
  participant_id: string;
  case_status: 'NEW' | 'IN_REVIEW' | 'ACTION_RECORDED' | 'CLOSED' | 'DUPLICATE' | 'CANCELLED';
  delivery_status: 'CREATED' | 'QUEUED' | 'DELIVERED_TO_DEMO_QUEUE' | 'DELIVERY_FAILED' | 'RETRY_PENDING';
  category: string;
  trigger_message_count: number;
  created_at: string;
}

export interface TriggerMessage {
  id: string;
  text: string;
  created_at: string;
}

export interface RuleSignal {
  rule_id: string;
  category: string;
  evidence_start: number;
  evidence_end: number;
  uncertainty: string;
}

export interface SummaryPoint {
  point: string;
  source_message_ids: string[];
}

export interface TimelineEvent {
  timestamp: string;
  event: string;
  source_message_ids: string[];
}

export interface SummaryDraft {
  summary_points: SummaryPoint[];
  participant_reported_themes: string[];
  timeline: TimelineEvent[];
  uncertainties: string[];
  source_message_ids: string[];
  generated_at: string;
  generator_version: string;
  is_fallback: boolean;
}

export interface CaseReviewEntry {
  id: string;
  counsellor_id: string;
  note: string;
  action: string;
  created_at: string;
}

export interface CaseDetail {
  id: string;
  participant_id: string;
  case_status: string;
  delivery_status: string;
  category: string;
  created_at: string;
  updated_at: string;
  rule_signals: RuleSignal[];
  rule_set_version: string;
  trigger_messages: TriggerMessage[];
  checkins: Checkin[];
  summary: {
    id: string;
    ai_draft: SummaryDraft;
    human_version: Record<string, any> | null;
    review_status: 'DRAFT' | 'APPROVED' | 'REJECTED';
    generator_version: string;
    created_at: string;
  } | null;
  canonical_case_id: string | null;
  reviews?: CaseReviewEntry[];
}

export interface CaseAuditEntry {
  sequence: number;
  event_type: string;
  actor_role: string;
  metadata: Record<string, any>;
  event_hash: string;
  created_at: string;
}

export interface ModelInfo {
  model_id: string;
  architecture: string;
  datasets: Array<{
    id: string;
    name: string;
    doi: string;
    role: string;
    classes: string;
  }>;
  metrics: {
    E1_in_domain_macro_f1: number;
    E1_macro_f1_95ci: [number, number];
    E2_cross_dataset_macro_f1: number;
    E2_macro_f1_95ci: [number, number];
    generalization_gap: number;
    gap_95ci: [number, number];
    inference_latency_p95_ms: number;
  };
  disclaimer: string;
}

export interface ClassifyResult {
  dataset_label_estimate: string;
  confidence_estimates: Record<string, number>;
  latency_ms: number;
  notice: string;
}
