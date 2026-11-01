import React, { useState, useEffect } from 'react';
import {
  ArrowLeft,
  ShieldAlert,
  FileText,
  CheckCircle,
  XCircle,
  Edit3,
  Send,
  History,
  Lock,
  MessageSquare,
} from 'lucide-react';
import { api } from '../../api/client';
import { CaseDetail, CaseAuditEntry } from '../../types';
import { formatLocalDate } from '../../utils/date';

interface CaseDetailViewProps {
  caseId: string;
  onBack: () => void;
}

const getAllowedTransitions = (status: string) => {
  switch (status) {
    case 'NEW':
      return [
        { value: 'IN_REVIEW', label: 'IN_REVIEW (Acknowledge Review)' },
        { value: 'ACTION_RECORDED', label: 'ACTION_RECORDED' },
        { value: 'DUPLICATE', label: 'DUPLICATE (requires canonical ID)' },
        { value: 'CANCELLED', label: 'CANCELLED (requires reason)' },
      ];
    case 'IN_REVIEW':
      return [
        { value: 'ACTION_RECORDED', label: 'ACTION_RECORDED' },
        { value: 'CLOSED', label: 'CLOSED (requires reason)' },
        { value: 'DUPLICATE', label: 'DUPLICATE (requires canonical ID)' },
        { value: 'CANCELLED', label: 'CANCELLED (requires reason)' },
      ];
    case 'ACTION_RECORDED':
      return [
        { value: 'CLOSED', label: 'CLOSED (requires reason)' },
        { value: 'CANCELLED', label: 'CANCELLED (requires reason)' },
      ];
    default:
      return [];
  }
};

export const CaseDetailView: React.FC<CaseDetailViewProps> = ({ caseId, onBack }) => {
  const [caseData, setCaseData] = useState<CaseDetail | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [auditEvents, setAuditEvents] = useState<CaseAuditEntry[]>([]);
  const [showAuditModal, setShowAuditModal] = useState<boolean>(false);

  // Summary generation & editing state
  const [summaryDraft, setSummaryDraft] = useState<any>(null);
  const [isEditingSummary, setIsEditingSummary] = useState<boolean>(false);
  const [editNotes, setEditNotes] = useState<string>('');
  const [summaryActionLoading, setSummaryActionLoading] = useState<boolean>(false);

  // Review & Transition state
  const [reviewNote, setReviewNote] = useState<string>('');
  const [targetState, setTargetState] = useState<string>('IN_REVIEW');
  const [transitionReason, setTransitionReason] = useState<string>('');
  const [canonicalCaseId, setCanonicalCaseId] = useState<string>('');
  const [actionMsg, setActionMsg] = useState<string | null>(null);

  useEffect(() => {
    if (caseData) {
      const allowed = getAllowedTransitions(caseData.case_status);
      if (allowed.length > 0 && !allowed.some((a) => a.value === targetState)) {
        setTargetState(allowed[0].value);
      }
    }
  }, [caseData?.case_status]);

  const loadCase = async () => {
    setLoading(true);
    try {
      const data = await api.getCaseDetail(caseId);
      setCaseData(data);
      if (data.summary) {
        setSummaryDraft(data.summary.ai_draft);
      }
    } catch (err: any) {
      alert(err.message || 'Error loading case detail.');
    } finally {
      setLoading(false);
    }
  };

  const loadAudit = async () => {
    try {
      const events = await api.getCaseAudit(caseId);
      setAuditEvents(events);
    } catch (_) {}
  };

  useEffect(() => {
    loadCase();
    loadAudit();
  }, [caseId]);

  const handleGenerateSummary = async () => {
    setSummaryActionLoading(true);
    try {
      const res = await api.generateSummary(caseId);
      setSummaryDraft(res.draft);
      await loadCase();
    } catch (err: any) {
      alert(err.message || 'Failed to generate summary.');
    } finally {
      setSummaryActionLoading(false);
    }
  };

  const handleSaveHumanEdit = async () => {
    if (!editNotes.trim()) return;
    setSummaryActionLoading(true);
    try {
      await api.editSummary(caseId, { verified_notes: editNotes });
      setIsEditingSummary(false);
      await loadCase();
    } catch (err: any) {
      alert(err.message || 'Failed to save edited summary.');
    } finally {
      setSummaryActionLoading(false);
    }
  };

  const handleApproveSummary = async (decision: 'approve' | 'reject') => {
    setSummaryActionLoading(true);
    try {
      await api.approveSummary(caseId, decision);
      await loadCase();
    } catch (err: any) {
      alert(err.message || 'Summary review failed.');
    } finally {
      setSummaryActionLoading(false);
    }
  };

  const handleRecordReviewNote = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!reviewNote.trim()) return;
    try {
      await api.recordReviewNote(caseId, reviewNote.trim());
      setReviewNote('');
      setActionMsg('Review note saved and status updated to ACTION_RECORDED.');
      await loadCase();
      await loadAudit();
    } catch (err: any) {
      alert(err.message || 'Failed to save review note.');
    }
  };

  const handleTransition = async () => {
    if (['CLOSED', 'CANCELLED'].includes(targetState) && !transitionReason.trim()) {
      alert(`Reason is mandatory when transitioning to ${targetState}.`);
      return;
    }
    if (targetState === 'DUPLICATE' && !canonicalCaseId.trim()) {
      alert('Canonical Case ID is mandatory for duplicate cases.');
      return;
    }

    try {
      await api.transitionCase(caseId, targetState, transitionReason, canonicalCaseId);
      setActionMsg(`Case status successfully updated to ${targetState}.`);
      setTransitionReason('');
      setCanonicalCaseId('');
      await loadCase();
      await loadAudit();
    } catch (err: any) {
      alert(err.message || 'Invalid state transition.');
    }
  };

  if (loading || !caseData) {
    return (
      <div className="max-w-4xl mx-auto my-12 p-8 text-center text-slate-500 text-sm">
        Loading case evidence and review record...
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto my-6 px-4 space-y-6">
      {/* Navigation Header */}
      <div className="flex items-center justify-between">
        <button
          onClick={onBack}
          className="text-xs font-semibold text-slate-600 hover:text-slate-900 flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 transition-colors shadow-sm"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Queue</span>
        </button>

        <button
          onClick={() => setShowAuditModal(true)}
          className="text-xs font-semibold text-indigo-700 bg-indigo-50 hover:bg-indigo-100 border border-indigo-200 px-3 py-1.5 rounded-lg transition-colors flex items-center gap-1.5 shadow-sm"
        >
          <History className="w-4 h-4 text-indigo-600" />
          <span>Case Audit Timeline ({auditEvents.length} events)</span>
        </button>
      </div>

      {actionMsg && (
        <div className="p-3 bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs rounded-lg flex items-center justify-between">
          <span>{actionMsg}</span>
          <button onClick={() => setActionMsg(null)} className="font-bold ml-2">✕</button>
        </div>
      )}

      {/* Case Header Card */}
      <div className="bg-white border border-slate-200 rounded-xl p-6 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-xl font-bold text-slate-900">Case {caseData.id.slice(0, 8)}</h2>
              <span className="text-xs font-mono bg-slate-100 text-slate-600 px-2 py-0.5 rounded">
                UUID: {caseData.id}
              </span>
            </div>
            <p className="text-xs text-slate-500 mt-1">
              Category: <strong className="text-slate-800">{caseData.category.replace(/_/g, ' ')}</strong>
            </p>
          </div>

          <div className="flex items-center space-x-2">
            <span className="text-xs font-bold px-2.5 py-1 rounded border uppercase tracking-wider bg-indigo-50 text-indigo-800 border-indigo-200">
              Case Status: {caseData.case_status.replace(/_/g, ' ')}
            </span>
            <span className="text-xs font-mono text-emerald-800 bg-emerald-50 border border-emerald-200 px-2.5 py-1 rounded">
              Outbox: {caseData.delivery_status.replace(/_/g, ' ')}
            </span>
          </div>
        </div>

        {/* Rule Signal Banner */}
        <div className="bg-slate-50 border border-slate-200 rounded-lg p-3.5 text-xs space-y-2">
          <div className="font-semibold text-slate-800 flex items-center gap-1.5">
            <ShieldAlert className="w-4 h-4 text-amber-600" />
            <span>Deterministic Safety Rule Analysis (Version: {caseData.rule_set_version})</span>
          </div>
          {caseData.rule_signals.length === 0 ? (
            <p className="text-slate-600">
              Simulated case opened via explicit participant review request (no automated trigger rule fired).
            </p>
          ) : (
            <div className="space-y-1">
              {caseData.rule_signals.map((sig, idx) => (
                <div key={idx} className="flex items-start gap-2 bg-white p-2 rounded border border-slate-200">
                  <span className="font-bold text-slate-800">{sig.category}:</span>
                  <span className="text-slate-600">
                    Evidence span: [{sig.evidence_start}:{sig.evidence_end}] • Uncertainty: {sig.uncertainty}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Left Column: Source Evidence & Check-ins */}
        <div className="space-y-6">
          {/* Triggering Messages */}
          <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm space-y-3">
            <h3 className="font-bold text-sm text-slate-900 flex items-center gap-2">
              <Lock className="w-4 h-4 text-emerald-600" />
              Triggering Source Evidence (Decrypted)
            </h3>
            <p className="text-xs text-slate-500">
              Only messages cited by safety triggers or review requests are presented to the reviewer.
            </p>

            <div className="space-y-2.5 pt-1">
              {caseData.trigger_messages.map((m) => (
                <div key={m.id} className="p-3 rounded-lg bg-slate-50 border border-slate-200 space-y-1.5">
                  <div className="flex items-center justify-between text-[11px] text-slate-500 font-mono">
                    <span>Message ID: {m.id.slice(0, 8)}...</span>
                    <span>{formatLocalDate(m.created_at)}</span>
                  </div>
                  <div className="text-sm font-medium text-slate-800 leading-relaxed bg-white p-2.5 rounded border border-slate-100">
                    "{m.text}"
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Participant Check-ins */}
          <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm space-y-3">
            <h3 className="font-bold text-sm text-slate-900">Check-in Observations in Case Window</h3>
            {caseData.checkins.length === 0 ? (
              <p className="text-xs text-slate-500">No self-reported check-ins recorded for this participant.</p>
            ) : (
              <div className="space-y-1.5">
                {caseData.checkins.map((chk) => (
                  <div key={chk.id} className="flex items-center justify-between text-xs p-2 rounded bg-slate-50 border border-slate-100">
                    <span className="text-slate-600 font-mono text-[11px]">
                      {formatLocalDate(chk.created_at)}
                    </span>
                    <span className="font-bold">
                      {chk.skipped || chk.value === null ? (
                        <span className="text-amber-600 bg-amber-50 px-2 py-0.5 rounded border border-amber-200">
                          Skipped (NULL)
                        </span>
                      ) : (
                        <span className="text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded border border-emerald-200">
                          Score: {chk.value}/5
                        </span>
                      )}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Right Column: Evidence-Linked Summary & Review Actions */}
        <div className="space-y-6">
          {/* Summary Panel */}
          <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm space-y-4">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <div className="flex items-center gap-2">
                <FileText className="w-5 h-5 text-indigo-600" />
                <h3 className="font-bold text-sm text-slate-900">Evidence-Linked Case Summary</h3>
              </div>
              {summaryDraft && (
                <span className="text-[10px] uppercase font-bold px-2 py-0.5 rounded bg-indigo-50 text-indigo-700 border border-indigo-200">
                  {caseData.summary?.review_status || 'DRAFT'}
                </span>
              )}
            </div>

            {!summaryDraft ? (
              <div className="text-center py-6 space-y-3">
                <p className="text-xs text-slate-500">No summary draft generated yet for this case window.</p>
                <button
                  onClick={handleGenerateSummary}
                  disabled={summaryActionLoading}
                  className="px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white font-medium text-xs rounded-lg shadow-sm transition-colors"
                >
                  {summaryActionLoading ? 'Generating...' : 'Generate Structured Summary Draft'}
                </button>
              </div>
            ) : (
              <div className="space-y-4 text-xs">
                {/* Points */}
                <div className="space-y-1.5">
                  <div className="font-semibold text-slate-700">Summary Points (Linked to Message IDs):</div>
                  {summaryDraft.summary_points?.map((pt: any, i: number) => (
                    <div key={i} className="p-2 bg-slate-50 rounded border border-slate-200 space-y-1">
                      <div className="text-slate-800 leading-snug">{pt.point}</div>
                      <div className="text-[10px] text-slate-400 font-mono">
                        Source Evidence IDs: {pt.source_message_ids?.join(', ')}
                      </div>
                    </div>
                  ))}
                </div>

                {/* Themes */}
                {summaryDraft.participant_reported_themes && (
                  <div>
                    <div className="font-semibold text-slate-700 mb-1">Observed Themes:</div>
                    <div className="flex flex-wrap gap-1">
                      {summaryDraft.participant_reported_themes.map((th: string, i: number) => (
                        <span key={i} className="bg-slate-100 text-slate-700 px-2 py-0.5 rounded text-[11px]">
                          {th}
                        </span>
                      ))}
                    </div>
                  </div>
                )}

                {/* Human Version if present */}
                {caseData.summary?.human_version && (
                  <div className="p-3 bg-emerald-50 border border-emerald-200 rounded-lg space-y-1">
                    <div className="font-bold text-emerald-900">Counsellor-Edited Verified Note:</div>
                    <div className="text-emerald-800">
                      {JSON.stringify(caseData.summary.human_version.verified_notes || caseData.summary.human_version)}
                    </div>
                  </div>
                )}

                {/* Summary Actions */}
                <div className="pt-2 border-t border-slate-100 flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center space-x-2">
                    <button
                      onClick={() => handleApproveSummary('approve')}
                      disabled={summaryActionLoading}
                      className="px-3 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded text-xs font-semibold flex items-center gap-1 shadow-sm"
                    >
                      <CheckCircle className="w-3.5 h-3.5" />
                      <span>Approve Summary</span>
                    </button>
                    <button
                      onClick={() => handleApproveSummary('reject')}
                      disabled={summaryActionLoading}
                      className="px-3 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded text-xs font-semibold flex items-center gap-1"
                    >
                      <XCircle className="w-3.5 h-3.5" />
                      <span>Reject</span>
                    </button>
                  </div>

                  <button
                    onClick={() => setIsEditingSummary(!isEditingSummary)}
                    className="px-2.5 py-1 text-xs font-medium text-slate-600 hover:text-slate-900 flex items-center gap-1"
                  >
                    <Edit3 className="w-3.5 h-3.5" />
                    <span>{isEditingSummary ? 'Cancel Edit' : 'Edit Note'}</span>
                  </button>
                </div>

                {isEditingSummary && (
                  <div className="pt-2 space-y-2 border-t border-slate-200">
                    <textarea
                      value={editNotes}
                      onChange={(e) => setEditNotes(e.target.value)}
                      placeholder="Add verified counsellor review notes (does not overwrite AI draft)..."
                      rows={3}
                      className="w-full p-2 text-xs border border-slate-300 rounded focus:ring-2 focus:ring-indigo-500 focus:outline-none"
                    />
                    <button
                      onClick={handleSaveHumanEdit}
                      disabled={summaryActionLoading || !editNotes.trim()}
                      className="px-3 py-1.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded text-xs font-semibold"
                    >
                      Save Human Note
                    </button>
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Counsellor Review Notes & Transition */}
          <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm space-y-4">
            <h3 className="font-bold text-sm text-slate-900">Case Review Actions & State Transition</h3>

            {/* Saved Review Notes History */}
            <div className="space-y-2">
              <label className="block text-xs font-semibold text-slate-700 flex items-center gap-1.5">
                <MessageSquare className="w-3.5 h-3.5 text-indigo-600" />
                <span>Recorded Review Notes ({caseData.reviews?.length || 0})</span>
              </label>

              {(!caseData.reviews || caseData.reviews.length === 0) ? (
                <p className="text-xs text-slate-400 italic bg-slate-50 p-2.5 rounded-lg border border-slate-200">
                  No review notes recorded yet for this case.
                </p>
              ) : (
                <div className="space-y-2 max-h-52 overflow-y-auto pr-1">
                  {caseData.reviews.map((rev) => (
                    <div key={rev.id} className="p-3 bg-slate-50 border border-slate-200 rounded-lg text-xs space-y-1.5 shadow-xs">
                      <div className="flex items-center justify-between text-[11px] text-slate-500 font-mono">
                        <span className="font-semibold text-indigo-700 bg-indigo-50 px-2 py-0.5 rounded border border-indigo-200 uppercase tracking-wider text-[10px]">
                          {rev.action}
                        </span>
                        <span>{formatLocalDate(rev.created_at)}</span>
                      </div>
                      <div className="text-slate-800 whitespace-pre-wrap font-medium leading-relaxed bg-white p-2.5 rounded border border-slate-100">
                        {rev.note}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Add Review Note Form */}
            <form onSubmit={handleRecordReviewNote} className="space-y-2 pt-2 border-t border-slate-100">
              <label className="block text-xs font-semibold text-slate-700">Add Case Review Note</label>
              <textarea
                value={reviewNote}
                onChange={(e) => setReviewNote(e.target.value)}
                placeholder="Document your simulated assessment and next steps..."
                rows={2}
                className="w-full p-2 text-xs bg-slate-50 border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:bg-white focus:outline-none"
              />
              <button
                type="submit"
                disabled={!reviewNote.trim()}
                className="px-3 py-1.5 bg-indigo-600 hover:bg-indigo-700 text-white font-medium text-xs rounded-lg shadow-sm flex items-center gap-1"
              >
                <Send className="w-3.5 h-3.5" />
                <span>Save Review Note</span>
              </button>
            </form>

            {/* Advance Case State Machine */}
            <div className="pt-4 border-t border-slate-100 space-y-3">
              <label className="block text-xs font-semibold text-slate-700">Advance Case State Machine</label>
              {getAllowedTransitions(caseData.case_status).length === 0 ? (
                <div className="text-xs text-slate-500 bg-slate-50 p-2.5 rounded-lg border border-slate-200">
                  Case is finalized in <strong className="text-slate-800 uppercase">{caseData.case_status}</strong> state. No further transitions allowed.
                </div>
              ) : (
                <>
                  <div className="flex flex-col sm:flex-row gap-2">
                    <select
                      value={targetState}
                      onChange={(e) => setTargetState(e.target.value)}
                      className="px-3 py-1.5 text-xs bg-slate-50 border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-none flex-1"
                    >
                      {getAllowedTransitions(caseData.case_status).map((opt) => (
                        <option key={opt.value} value={opt.value}>
                          {opt.label}
                        </option>
                      ))}
                    </select>

                    <button
                      onClick={handleTransition}
                      className="px-4 py-1.5 bg-slate-800 hover:bg-slate-900 text-white text-xs font-semibold rounded-lg shadow-sm transition-colors whitespace-nowrap"
                    >
                      Transition State
                    </button>
                  </div>

                  {['CLOSED', 'CANCELLED'].includes(targetState) && (
                    <input
                      type="text"
                      value={transitionReason}
                      onChange={(e) => setTransitionReason(e.target.value)}
                      placeholder={`Reason for setting state to ${targetState} (mandatory)...`}
                      className="w-full px-3 py-1.5 text-xs border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-none"
                    />
                  )}

                  {targetState === 'DUPLICATE' && (
                    <input
                      type="text"
                      value={canonicalCaseId}
                      onChange={(e) => setCanonicalCaseId(e.target.value)}
                      placeholder="Canonical Case UUID (mandatory)..."
                      className="w-full px-3 py-1.5 text-xs border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-none"
                    />
                  )}
                </>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Audit Timeline Modal */}
      {showAuditModal && (
        <div className="fixed inset-0 bg-slate-900/50 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-xl max-w-2xl w-full p-6 shadow-xl space-y-4 max-h-[80vh] flex flex-col">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <div className="flex items-center space-x-2 text-indigo-700">
                <History className="w-5 h-5" />
                <h3 className="font-bold text-base text-slate-900">Tamper-Evident SHA-256 Audit Trail</h3>
              </div>
              <button onClick={() => setShowAuditModal(false)} className="text-slate-400 hover:text-slate-600 font-bold">✕</button>
            </div>

            <div className="text-xs text-slate-500">
              Payloads follow the strict non-identifying allow-list. Each entry is cryptographically chained to its predecessor.
            </div>

            <div className="flex-1 overflow-y-auto space-y-2.5 text-xs">
              {auditEvents.map((ev) => (
                <div key={ev.sequence} className="p-3 bg-slate-50 border border-slate-200 rounded-lg space-y-1">
                  <div className="flex items-center justify-between font-semibold">
                    <span className="text-indigo-700">Seq #{ev.sequence} • {ev.event_type}</span>
                    <span className="text-slate-500 font-mono text-[10px]">Actor: {ev.actor_role}</span>
                  </div>
                  <div className="font-mono text-[10px] text-slate-600 bg-white p-1.5 rounded border border-slate-100 overflow-x-auto">
                    {JSON.stringify(ev.metadata)}
                  </div>
                  <div className="text-[9px] font-mono text-slate-400 truncate">
                    Hash: {ev.event_hash}
                  </div>
                </div>
              ))}
            </div>

            <div className="pt-2 border-t border-slate-100 flex justify-end">
              <button
                onClick={() => setShowAuditModal(false)}
                className="px-4 py-2 bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold rounded-lg"
              >
                Close Timeline
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
