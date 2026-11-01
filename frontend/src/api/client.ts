import {
  Participant,
  ConsentRecord,
  MessageItem,
  Checkin,
  CheckinHistory,
  CaseListItem,
  CaseDetail,
  CaseAuditEntry,
  ModelInfo,
  ClassifyResult,
} from '../types';

const BASE_URL = '/api/v1';

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    ...options,
    credentials: 'include',
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
  });

  if (!res.ok) {
    let errorDetail = { code: 'HTTP_ERROR', message: `Request failed with status ${res.status}` };
    try {
      const data = await res.json();
      if (data.detail) {
        errorDetail = data.detail;
      } else if (data.error) {
        errorDetail = data.error;
      }
    } catch (_) {}
    throw errorDetail;
  }

  return res.json() as Promise<T>;
}

export const api = {
  // Public
  getHealth: () => request<{ status: string }>('/health'),
  getCurrentConsent: () =>
    request<{ version: string; text: string; disclaimer: string }>('/consent/current'),
  createParticipant: () => request<Participant>('/participants', { method: 'POST' }),

  // Participant
  recordConsent: (version: string, choice: 'granted' | 'declined', age_attested: boolean) =>
    request<ConsentRecord>('/consent', {
      method: 'POST',
      body: JSON.stringify({ version, choice, age_attested }),
    }),
  withdrawConsent: () => request<{ status: string; message: string }>('/consent/withdraw', { method: 'POST' }),
  createSession: () => request<{ id: string; participant_id: string; started_at: string }>('/sessions', { method: 'POST' }),
  postMessage: (sessionId: string, text: string, idempotencyKey?: string) =>
    request<{ message: MessageItem; reply: MessageItem; safety_status: string }>(
      `/sessions/${sessionId}/messages`,
      {
        method: 'POST',
        headers: idempotencyKey ? { 'Idempotency-Key': idempotencyKey } : {},
        body: JSON.stringify({ text }),
      }
    ),
  getSessionMessages: (sessionId: string) => request<MessageItem[]>(`/sessions/${sessionId}/messages`),
  requestReview: (sessionId: string) =>
    request<{ case_id: string; category: string; status: string; message: string }>(
      `/sessions/${sessionId}/review-requests`,
      { method: 'POST' }
    ),
  endSession: (sessionId: string) =>
    request<{ status: string; session_id: string }>(`/sessions/${sessionId}/end`, { method: 'POST' }),
  submitCheckin: (value: number | null, skipped: boolean) =>
    request<Checkin>('/checkins', {
      method: 'POST',
      body: JSON.stringify({ value, skipped, scale_version: 'checkin-v1' }),
    }),
  getCheckins: () => request<CheckinHistory>('/checkins'),
  requestDeletion: () => request<{ id: string; status: string }>('/me/deletion-request', { method: 'POST' }),

  // Counsellor Auth
  login: (email: string, password: string) =>
    request<{ token: string; role: string; email: string }>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    }),
  logout: () => request<{ status: string }>('/auth/logout', { method: 'POST' }),

  // Counsellor Case Operations
  listCases: (params?: { case_status?: string; delivery_status?: string; category?: string }) => {
    const q = new URLSearchParams();
    if (params?.case_status) q.append('case_status', params.case_status);
    if (params?.delivery_status) q.append('delivery_status', params.delivery_status);
    if (params?.category) q.append('category', params.category);
    const queryStr = q.toString() ? `?${q.toString()}` : '';
    return request<CaseListItem[]>(`/counsellor/cases${queryStr}`);
  },
  getCaseDetail: (caseId: string) => request<CaseDetail>(`/counsellor/cases/${caseId}`),
  generateSummary: (caseId: string) =>
    request<{ status: string; draft: any }>(`/counsellor/cases/${caseId}/summary`, { method: 'POST' }),
  editSummary: (caseId: string, humanVersion: any) =>
    request<{ status: string; human_version: any }>(`/counsellor/cases/${caseId}/summary`, {
      method: 'PUT',
      body: JSON.stringify({ human_version: humanVersion }),
    }),
  approveSummary: (caseId: string, decision: 'approve' | 'reject', reason?: string) =>
    request<{ status: string }>(`/counsellor/cases/${caseId}/summary/approve`, {
      method: 'POST',
      body: JSON.stringify({ decision, reason }),
    }),
  recordReviewNote: (caseId: string, note: string, action?: string) =>
    request<{ status: string; action: string }>(`/counsellor/cases/${caseId}/review`, {
      method: 'POST',
      body: JSON.stringify({ note, action: action || 'REVIEW_RECORDED' }),
    }),
  transitionCase: (caseId: string, to: string, reason?: string, canonicalCaseId?: string) =>
    request<{ status: string; new_case_status: string }>(`/counsellor/cases/${caseId}/transition`, {
      method: 'POST',
      body: JSON.stringify({ to, reason, canonical_case_id: canonicalCaseId }),
    }),
  getCaseAudit: (caseId: string) => request<CaseAuditEntry[]>(`/counsellor/cases/${caseId}/audit`),

  // Research
  getModelInfo: () => request<ModelInfo>('/research/model-info'),
  classifySample: (text: string) =>
    request<ClassifyResult>('/research/classify', {
      method: 'POST',
      body: JSON.stringify({ text }),
    }),
};
