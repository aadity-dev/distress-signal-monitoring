import React, { useState, useEffect } from 'react';
import { Activity, ShieldAlert, Database, Cpu, Play, BarChart3, AlertCircle } from 'lucide-react';
import { api } from '../../api/client';
import { ModelInfo, ClassifyResult } from '../../types';

export const ResearchView: React.FC = () => {
  const [modelInfo, setModelInfo] = useState<ModelInfo | null>(null);
  const [sampleText, setSampleText] = useState<string>(
    'I feel overwhelmed by constant deadlines and feel on edge all the time.'
  );
  const [classifyResult, setClassifyResult] = useState<ClassifyResult | null>(null);
  const [classifyLoading, setClassifyLoading] = useState<boolean>(false);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    const fetchInfo = async () => {
      try {
        const info = await api.getModelInfo();
        setModelInfo(info);
      } catch (e: any) {
        setErr('Please sign in as a counsellor to view the research benchmark portal.');
      }
    };
    fetchInfo();
  }, []);

  const handleClassify = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!sampleText.trim() || classifyLoading) return;
    setClassifyLoading(true);
    try {
      const res = await api.classifySample(sampleText.trim());
      setClassifyResult(res);
    } catch (e: any) {
      alert(e.message || 'Classification failed.');
    } finally {
      setClassifyLoading(false);
    }
  };

  if (err) {
    return (
      <div className="max-w-2xl mx-auto my-12 p-8 bg-white border border-slate-200 rounded-xl shadow-sm text-center space-y-4">
        <ShieldAlert className="w-8 h-8 text-amber-500 mx-auto" />
        <h3 className="text-base font-bold text-slate-800">Counsellor Authentication Required</h3>
        <p className="text-xs text-slate-600">{err}</p>
        <p className="text-[11px] text-slate-500">
          The research page is restricted to authenticated evaluation sessions to avoid accidental public misuse.
        </p>
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto my-6 px-4 space-y-6">
      {/* Isolation Banner */}
      <div className="bg-purple-50 border border-purple-200 rounded-xl p-4 text-xs text-purple-900 flex items-start space-x-3">
        <Activity className="w-5 h-5 text-purple-600 flex-shrink-0 mt-0.5" />
        <div>
          <div className="font-bold text-purple-950 uppercase tracking-wider">
            Experimental NLP Research & Benchmark Evaluation
          </div>
          <p className="mt-0.5 leading-relaxed">
            Outputs shown here are trained strictly on public external benchmark datasets (Mendeley Data v1 & v2).
            This research classifier is <strong>completely isolated</strong> from live safety decisions, never creates or suppresses alerts,
            and is excluded from the case detail view to prevent human anchoring bias.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Model Card & Offline Metrics */}
        <div className="bg-white border border-slate-200 rounded-xl p-6 shadow-sm space-y-5">
          <div className="flex items-center space-x-2 border-b border-slate-100 pb-3">
            <Cpu className="w-5 h-5 text-indigo-600" />
            <h3 className="font-bold text-sm text-slate-900">Model Card & Benchmark Evaluation</h3>
          </div>

          {modelInfo && (
            <div className="space-y-4 text-xs">
              <div>
                <span className="font-semibold text-slate-700">Candidate Architecture:</span>
                <p className="text-slate-600 font-mono mt-0.5 bg-slate-50 p-2 rounded border border-slate-200">
                  {modelInfo.architecture}
                </p>
              </div>

              <div>
                <span className="font-semibold text-slate-700 flex items-center gap-1.5 mb-1">
                  <Database className="w-3.5 h-3.5 text-slate-500" />
                  Benchmark Datasets & Provenance:
                </span>
                <div className="space-y-2">
                  {modelInfo.datasets.map((d) => (
                    <div key={d.id} className="p-2.5 bg-slate-50 rounded border border-slate-200 space-y-0.5">
                      <div className="font-bold text-slate-800">
                        Dataset {d.id}: {d.name}
                      </div>
                      <div className="text-slate-500 font-mono text-[10px]">DOI: {d.doi} • {d.role}</div>
                      <div className="text-slate-600 text-[10px]">Classes: {d.classes}</div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Metrics Table */}
              <div>
                <span className="font-semibold text-slate-700 flex items-center gap-1.5 mb-1.5">
                  <BarChart3 className="w-3.5 h-3.5 text-slate-500" />
                  Headline Cross-Dataset Metrics (Section 8.8):
                </span>
                <div className="overflow-x-auto">
                  <table className="min-w-full divide-y divide-slate-200 text-left border border-slate-200 rounded">
                    <thead className="bg-slate-50 text-[11px] font-semibold text-slate-600">
                      <tr>
                        <th className="p-2">Metric</th>
                        <th className="p-2">Value</th>
                        <th className="p-2">95% Bootstrap CI</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 text-[11px] text-slate-700">
                      <tr>
                        <td className="p-2 font-medium">E1 In-Domain Macro-F1 (A→A)</td>
                        <td className="p-2 font-bold text-indigo-600">{modelInfo.metrics.E1_in_domain_macro_f1.toFixed(3)}</td>
                        <td className="p-2 font-mono text-slate-500">[{modelInfo.metrics.E1_macro_f1_95ci.join(' - ')}]</td>
                      </tr>
                      <tr>
                        <td className="p-2 font-medium">E2 Cross-Dataset Macro-F1 (A→B_clean)</td>
                        <td className="p-2 font-bold text-amber-600">{modelInfo.metrics.E2_cross_dataset_macro_f1.toFixed(3)}</td>
                        <td className="p-2 font-mono text-slate-500">[{modelInfo.metrics.E2_macro_f1_95ci.join(' - ')}]</td>
                      </tr>
                      <tr className="bg-slate-50 font-semibold">
                        <td className="p-2">Generalization Gap</td>
                        <td className="p-2 text-rose-600">{modelInfo.metrics.generalization_gap.toFixed(3)}</td>
                        <td className="p-2 font-mono text-slate-500">[{modelInfo.metrics.gap_95ci.join(' - ')}]</td>
                      </tr>
                      <tr>
                        <td className="p-2 font-medium">Inference Latency (p95)</td>
                        <td className="p-2 font-mono text-slate-700" colSpan={2}>
                          {modelInfo.metrics.inference_latency_p95_ms} ms / sample
                        </td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Interactive Synthetic Sample Classifier */}
        <div className="bg-white border border-slate-200 rounded-xl p-6 shadow-sm space-y-4">
          <div className="flex items-center space-x-2 border-b border-slate-100 pb-3">
            <Play className="w-5 h-5 text-purple-600" />
            <h3 className="font-bold text-sm text-slate-900">Synthetic Sample Text Classifier (Sandbox)</h3>
          </div>

          <p className="text-xs text-slate-500">
            Paste a synthetic text snippet below to evaluate against the trained five-class NLP model.
            Input is evaluated in memory only and is <strong>never stored in the database</strong>.
          </p>

          <form onSubmit={handleClassify} className="space-y-3">
            <textarea
              value={sampleText}
              onChange={(e) => setSampleText(e.target.value)}
              maxLength={2000}
              rows={4}
              placeholder="Paste synthetic sample here..."
              className="w-full p-3 text-xs bg-slate-50 border border-slate-300 rounded-lg focus:ring-2 focus:ring-purple-500 focus:bg-white focus:outline-none"
            />

            <div className="flex items-center justify-between">
              <span className="text-[10px] text-slate-400">{sampleText.length}/2000 chars</span>
              <button
                type="submit"
                disabled={classifyLoading || !sampleText.trim()}
                className="px-4 py-2 bg-purple-600 hover:bg-purple-700 text-white font-medium text-xs rounded-lg shadow-sm transition-colors flex items-center gap-1.5"
              >
                <Play className="w-3.5 h-3.5" />
                <span>{classifyLoading ? 'Estimating...' : 'Classify Synthetic Sample'}</span>
              </button>
            </div>
          </form>

          {/* Classification Output */}
          {classifyResult && (
            <div className="mt-4 p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-3 text-xs">
              <div className="flex items-center justify-between border-b border-slate-200 pb-2">
                <span className="text-slate-600 font-semibold">Dataset Label Estimate:</span>
                <span className="font-bold text-sm text-purple-700 bg-purple-100 px-2.5 py-0.5 rounded border border-purple-200">
                  {classifyResult.dataset_label_estimate}
                </span>
              </div>

              <div className="space-y-1.5">
                <div className="font-semibold text-slate-700">Confidence Estimates Across Benchmark Categories:</div>
                {Object.entries(classifyResult.confidence_estimates).map(([cat, score]) => {
                  const percent = Math.round(score * 100);
                  const isTop = cat === classifyResult.dataset_label_estimate;
                  return (
                    <div key={cat} className="space-y-0.5">
                      <div className="flex justify-between text-[11px]">
                        <span className={isTop ? 'font-bold text-purple-900' : 'text-slate-600'}>{cat}</span>
                        <span className="font-mono text-slate-500">{percent}%</span>
                      </div>
                      <div className="w-full bg-slate-200 rounded-full h-1.5 overflow-hidden">
                        <div
                          style={{ width: `${percent}%` }}
                          className={`h-full rounded-full ${isTop ? 'bg-purple-600' : 'bg-slate-400'}`}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>

              <div className="pt-2 text-[10px] text-slate-500 border-t border-slate-200 flex items-start gap-1">
                <AlertCircle className="w-3.5 h-3.5 text-slate-400 flex-shrink-0 mt-0.5" />
                <span>
                  Inference latency: {classifyResult.latency_ms} ms. Note: Dataset labels represent external benchmark categories only.
                </span>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
