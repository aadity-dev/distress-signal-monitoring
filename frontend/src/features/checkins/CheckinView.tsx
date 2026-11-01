import React, { useState, useEffect } from 'react';
import { Heart, SkipForward, BarChart2, Info } from 'lucide-react';
import { api } from '../../api/client';
import { CheckinHistory } from '../../types';

export const CheckinView: React.FC = () => {
  const [history, setHistory] = useState<CheckinHistory | null>(null);
  const [selectedValue, setSelectedValue] = useState<number | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  const loadHistory = async () => {
    try {
      const data = await api.getCheckins();
      setHistory(data);
    } catch (_) {}
  };

  useEffect(() => {
    loadHistory();
  }, []);

  const handleSubmit = async (val: number | null, skipped: boolean) => {
    setLoading(true);
    setStatusMsg(null);
    try {
      await api.submitCheckin(val, skipped);
      setSelectedValue(null);
      setStatusMsg(skipped ? 'Check-in skipped (recorded as NULL).' : `Recorded check-in score: ${val}/5.`);
      await loadHistory();
    } catch (err: any) {
      setStatusMsg(err.message || 'Error submitting check-in.');
    } finally {
      setLoading(false);
    }
  };

  const scaleLabels: Record<number, string> = {
    1: '1 - Very Low',
    2: '2 - Struggling',
    3: '3 - Moderate',
    4: '4 - Doing Okay',
    5: '5 - Feeling Good',
  };

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm space-y-4">
      <div className="flex items-center justify-between border-b border-slate-100 pb-3">
        <div className="flex items-center space-x-2">
          <Heart className="w-5 h-5 text-rose-500" />
          <h3 className="font-semibold text-slate-900 text-sm">Self-Reported Wellbeing Check-In</h3>
        </div>
        <span className="text-[11px] font-medium bg-slate-100 text-slate-600 px-2 py-0.5 rounded">
          Optional • 1 to 5 Scale
        </span>
      </div>

      <p className="text-xs text-slate-600">
        How would you describe your overall state right now? You are free to skip this question without penalty.
      </p>

      <div className="grid grid-cols-5 gap-2 pt-1">
        {[1, 2, 3, 4, 5].map((val) => (
          <button
            key={val}
            onClick={() => {
              setSelectedValue(val);
              handleSubmit(val, false);
            }}
            disabled={loading}
            className={`py-2 px-1 text-center rounded-lg border text-xs font-semibold transition-all ${
              selectedValue === val
                ? 'bg-emerald-600 text-white border-emerald-600 shadow-sm'
                : 'bg-slate-50 hover:bg-slate-100 text-slate-700 border-slate-200'
            }`}
          >
            <div className="text-base font-bold">{val}</div>
            <div className="text-[10px] hidden sm:block truncate mt-0.5 font-normal">
              {scaleLabels[val].split(' - ')[1]}
            </div>
          </button>
        ))}
      </div>

      <div className="flex items-center justify-between pt-1">
        <button
          onClick={() => handleSubmit(null, true)}
          disabled={loading}
          className="text-xs text-slate-500 hover:text-slate-800 flex items-center space-x-1 py-1 px-2 rounded hover:bg-slate-50 transition-colors"
        >
          <SkipForward className="w-3.5 h-3.5" />
          <span>Skip / Prefer not to answer</span>
        </button>

        {statusMsg && <span className="text-xs text-emerald-700 font-medium">{statusMsg}</span>}
      </div>

      {/* History & Longitudinal Observations */}
      {history && history.observations.length > 0 && (
        <div className="border-t border-slate-100 pt-3 mt-3">
          <div className="flex items-center justify-between text-xs text-slate-600 mb-2">
            <span className="font-semibold flex items-center gap-1.5">
              <BarChart2 className="w-3.5 h-3.5 text-indigo-500" />
              Check-in History ({history.valid_count} valid, {history.total_count - history.valid_count} skipped)
            </span>
          </div>

          <div className="flex items-end space-x-2 h-16 pt-2 pb-1 border-b border-slate-100">
            {history.observations.slice(-10).map((obs, idx) => {
              if (obs.skipped || obs.value === null) {
                return (
                  <div key={obs.id || idx} className="flex-1 flex flex-col items-center justify-end h-full group" title="Skipped (NULL)">
                    <span className="text-[9px] text-slate-400 font-mono">NULL</span>
                    <div className="w-full h-1 bg-amber-200 rounded mt-1 border-dashed border border-amber-300" />
                  </div>
                );
              }
              const heightPercent = (obs.value / 5) * 100;
              return (
                <div key={obs.id || idx} className="flex-1 flex flex-col items-center justify-end h-full group">
                  <span className="text-[10px] font-bold text-slate-700 mb-0.5">{obs.value}</span>
                  <div
                    style={{ height: `${heightPercent}%` }}
                    className="w-full bg-emerald-500 hover:bg-emerald-600 rounded-t transition-all"
                    title={`Score: ${obs.value}/5 on ${new Date(obs.created_at).toLocaleDateString()}`}
                  />
                </div>
              );
            })}
          </div>

          {history.change_indicator && (
            <div className="mt-2 text-[11px] text-slate-500 bg-slate-50 p-2 rounded flex items-center gap-1.5">
              <Info className="w-3.5 h-3.5 text-slate-400 flex-shrink-0" />
              <span>{history.change_indicator}</span>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
