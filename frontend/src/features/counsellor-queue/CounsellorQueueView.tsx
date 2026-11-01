import React, { useState, useEffect } from 'react';
import { ClipboardList, Eye, AlertCircle, RefreshCw } from 'lucide-react';
import { api } from '../../api/client';
import { CaseListItem } from '../../types';

interface CounsellorQueueViewProps {
  isLoggedIn: boolean;
  onLoginSuccess: (email: string) => void;
  onSelectCase: (caseId: string) => void;
}

export const CounsellorQueueView: React.FC<CounsellorQueueViewProps> = ({
  isLoggedIn,
  onLoginSuccess,
  onSelectCase,
}) => {
  const [email, setEmail] = useState('counsellor@demo.local');
  const [password, setPassword] = useState('DemoCounsellorPass2026!');
  const [loginError, setLoginError] = useState<string | null>(null);
  const [loginLoading, setLoginLoading] = useState<boolean>(false);

  const [cases, setCases] = useState<CaseListItem[]>([]);
  const [selectedStatus, setSelectedStatus] = useState<string>('ALL');
  const [loadingCases, setLoadingCases] = useState<boolean>(false);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoginLoading(true);
    setLoginError(null);
    try {
      const res = await api.login(email, password);
      onLoginSuccess(res.email);
    } catch (err: any) {
      setLoginError(err.message || 'Login failed.');
    } finally {
      setLoginLoading(false);
    }
  };

  const loadCases = async () => {
    if (!isLoggedIn) return;
    setLoadingCases(true);
    try {
      const filter = selectedStatus === 'ALL' ? undefined : { case_status: selectedStatus };
      const data = await api.listCases(filter);
      setCases(data);
    } catch (err: any) {
      console.error('Failed to load cases:', err);
    } finally {
      setLoadingCases(false);
    }
  };

  useEffect(() => {
    if (isLoggedIn) {
      loadCases();
    }
  }, [isLoggedIn, selectedStatus]);

  if (!isLoggedIn) {
    return (
      <div className="max-w-md mx-auto my-12 bg-white border border-slate-200 rounded-xl p-6 sm:p-8 shadow-sm">
        <div className="flex items-center space-x-3 mb-6">
          <div className="w-10 h-10 rounded-full bg-indigo-100 text-indigo-700 flex items-center justify-center">
            <ClipboardList className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-lg font-bold text-slate-900">Counsellor Demonstration Login</h2>
            <p className="text-xs text-slate-500">Seeded demo reviewer account</p>
          </div>
        </div>

        {loginError && (
          <div className="mb-4 p-3 bg-rose-50 border border-rose-200 text-rose-700 text-xs rounded-md flex items-center gap-2">
            <AlertCircle className="w-4 h-4 flex-shrink-0" />
            <span>{loginError}</span>
          </div>
        )}

        <form onSubmit={handleLogin} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Email</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              className="w-full px-3 py-2 text-sm bg-slate-50 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:bg-white"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              className="w-full px-3 py-2 text-sm bg-slate-50 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:bg-white"
            />
          </div>

          <p className="text-[11px] text-slate-500 bg-slate-50 p-2 rounded">
            Pre-filled with seeded demo credentials. In production, rate limits and generic authentication errors apply.
          </p>

          <button
            type="submit"
            disabled={loginLoading}
            className="w-full py-2.5 px-4 bg-indigo-600 hover:bg-indigo-700 text-white font-medium text-sm rounded-lg shadow-sm transition-colors flex items-center justify-center space-x-2"
          >
            <span>{loginLoading ? 'Authenticating...' : 'Sign In to Review Queue'}</span>
          </button>
        </form>
      </div>
    );
  }

  const statusBadge = (status: string) => {
    switch (status) {
      case 'NEW':
        return 'bg-amber-100 text-amber-800 border-amber-200';
      case 'IN_REVIEW':
        return 'bg-indigo-100 text-indigo-800 border-indigo-200';
      case 'ACTION_RECORDED':
        return 'bg-blue-100 text-blue-800 border-blue-200';
      case 'CLOSED':
        return 'bg-emerald-100 text-emerald-800 border-emerald-200';
      case 'DUPLICATE':
        return 'bg-slate-100 text-slate-700 border-slate-200';
      case 'CANCELLED':
        return 'bg-rose-100 text-rose-800 border-rose-200';
      default:
        return 'bg-slate-100 text-slate-700';
    }
  };

  return (
    <div className="max-w-6xl mx-auto my-6 px-4 space-y-5">
      {/* Header */}
      <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <ClipboardList className="w-5 h-5 text-indigo-600" />
            <h2 className="text-lg font-bold text-slate-900">Simulated Case Review Queue</h2>
          </div>
          <p className="text-xs text-slate-500 mt-1">
            Minimal list view: contains non-identifying case pointers only (no message narratives per Section 12.4).
          </p>
        </div>

        <button
          onClick={loadCases}
          disabled={loadingCases}
          className="px-3 py-1.5 text-xs font-semibold bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg flex items-center gap-1.5 transition-colors"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loadingCases ? 'animate-spin' : ''}`} />
          <span>Refresh</span>
        </button>
      </div>

      {/* Filter Tabs */}
      <div className="flex items-center space-x-1 border-b border-slate-200 pb-2 overflow-x-auto text-xs font-medium">
        {['ALL', 'NEW', 'IN_REVIEW', 'ACTION_RECORDED', 'CLOSED'].map((st) => (
          <button
            key={st}
            onClick={() => setSelectedStatus(st)}
            className={`px-3 py-1.5 rounded-lg whitespace-nowrap transition-colors ${
              selectedStatus === st
                ? 'bg-indigo-600 text-white font-semibold'
                : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
            }`}
          >
            {st === 'ALL' ? 'All Cases' : st.replace('_', ' ')}
          </button>
        ))}
      </div>

      {/* Cases Table */}
      <div className="bg-white border border-slate-200 rounded-xl shadow-sm overflow-hidden">
        {cases.length === 0 ? (
          <div className="p-8 text-center text-slate-500 text-sm">
            {loadingCases ? 'Loading simulated queue...' : 'No cases found matching the selected filter.'}
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
              <thead className="bg-slate-50 text-slate-600 uppercase font-semibold tracking-wider">
                <tr>
                  <th className="px-4 py-3">Case ID</th>
                  <th className="px-4 py-3">Category</th>
                  <th className="px-4 py-3">Case Status</th>
                  <th className="px-4 py-3">Simulated Delivery</th>
                  <th className="px-4 py-3">Evidence Count</th>
                  <th className="px-4 py-3">Created</th>
                  <th className="px-4 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-slate-700">
                {cases.map((c) => (
                  <tr key={c.id} className="hover:bg-slate-50 transition-colors">
                    <td className="px-4 py-3 font-mono font-medium text-slate-900">
                      {c.id.slice(0, 8)}...
                    </td>
                    <td className="px-4 py-3 font-semibold text-slate-800">
                      {c.category.replace(/_/g, ' ')}
                    </td>
                    <td className="px-4 py-3">
                      <span className={`px-2 py-0.5 rounded text-[10px] font-bold border uppercase tracking-wider ${statusBadge(c.case_status)}`}>
                        {c.case_status.replace('_', ' ')}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <span className="text-[11px] font-mono text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded border border-emerald-200">
                        {c.delivery_status.replace(/_/g, ' ')}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-slate-600">
                      {c.trigger_message_count} source {c.trigger_message_count === 1 ? 'message' : 'messages'}
                    </td>
                    <td className="px-4 py-3 text-slate-500 whitespace-nowrap">
                      {new Date(c.created_at).toLocaleString([], { dateStyle: 'short', timeStyle: 'short' })}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <button
                        onClick={() => onSelectCase(c.id)}
                        className="px-2.5 py-1 text-xs font-semibold bg-indigo-50 text-indigo-700 hover:bg-indigo-100 rounded-md transition-colors inline-flex items-center gap-1"
                      >
                        <Eye className="w-3.5 h-3.5" />
                        <span>Review</span>
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
