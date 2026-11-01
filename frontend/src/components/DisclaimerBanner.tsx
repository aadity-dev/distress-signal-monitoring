import React from 'react';
import { AlertTriangle, ShieldCheck } from 'lucide-react';

export const DisclaimerBanner: React.FC = () => {
  return (
    <div className="bg-amber-50 border-b border-amber-200 px-4 py-2.5 text-xs text-amber-900 flex items-center justify-between">
      <div className="flex items-center space-x-2 max-w-5xl mx-auto w-full">
        <AlertTriangle className="w-4 h-4 text-amber-600 flex-shrink-0" />
        <div className="leading-snug">
          <span className="font-bold uppercase tracking-wider text-amber-800 mr-2">Academic Research Prototype:</span>
          <span>
            Synthetic demonstration data only. All counsellor alerts and case queues are <strong>strictly simulated</strong>.
            This system does not provide medical diagnosis, clinical triage, or emergency dispatch.
            If in crisis, please contact local emergency services immediately.
          </span>
        </div>
      </div>
      <div className="hidden md:flex items-center space-x-1.5 text-amber-700 font-medium whitespace-nowrap pl-4">
        <ShieldCheck className="w-4 h-4 text-emerald-600" />
        <span>Adults 18+ Only</span>
      </div>
    </div>
  );
};
