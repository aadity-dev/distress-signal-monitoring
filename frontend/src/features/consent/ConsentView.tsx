import React, { useState } from 'react';
import { Shield, CheckCircle2, XCircle, AlertCircle } from 'lucide-react';
import { api } from '../../api/client';

interface ConsentViewProps {
  onConsentGranted: () => void;
  onConsentDeclined: () => void;
}

export const ConsentView: React.FC<ConsentViewProps> = ({
  onConsentGranted,
  onConsentDeclined,
}) => {
  const [ageAttested, setAgeAttested] = useState<boolean>(false);
  const [loading, setLoading] = useState<boolean>(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const handleGrant = async () => {
    if (!ageAttested) {
      setErrorMsg('You must attest that you are 18 years of age or older to participate.');
      return;
    }
    setLoading(true);
    setErrorMsg(null);
    try {
      await api.recordConsent('consent-v1.0', 'granted', true);
      onConsentGranted();
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to record consent.');
    } finally {
      setLoading(false);
    }
  };

  const handleDecline = async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      await api.recordConsent('consent-v1.0', 'declined', false);
      onConsentDeclined();
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to record declined decision.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto my-8 bg-white border border-slate-200 rounded-xl shadow-sm p-6 sm:p-8">
      <div className="flex items-center space-x-3 mb-6">
        <div className="w-10 h-10 rounded-full bg-emerald-100 flex items-center justify-center text-emerald-700">
          <Shield className="w-5 h-5" />
        </div>
        <div>
          <h2 className="text-xl font-bold text-slate-900">Informed Consent & Age Attestation</h2>
          <p className="text-xs text-slate-500">Protocol Version consent-v1.0 (Academic Demonstration)</p>
        </div>
      </div>

      <div className="bg-slate-50 border border-slate-200 rounded-lg p-4 mb-6 text-sm text-slate-700 space-y-3 leading-relaxed">
        <p className="font-semibold text-slate-900">
          Please review the following principles before using this research prototype:
        </p>
        <ul className="list-disc pl-5 space-y-1.5 text-xs sm:text-sm text-slate-600">
          <li>
            <strong>Synthetic Data Only:</strong> Please do not enter real names, phone numbers, or actual personal traumatic details.
          </li>
          <li>
            <strong>Simulated Alerting:</strong> Any notification or counsellor review shown is strictly simulated for demonstration purposes. No live human is monitoring this queue.
          </li>
          <li>
            <strong>Envelope Encryption:</strong> Your messages are encrypted using an isolated AES-256 data key.
          </li>
          <li>
            <strong>Right to Withdraw & Erasure:</strong> You can withdraw consent or request complete cryptographic erasure of all your session data at any time.
          </li>
          <li>
            <strong>No Emergency Dispatch:</strong> In a real-world emergency, please reach out directly to local verified crisis lines or emergency responders.
          </li>
        </ul>
      </div>

      {errorMsg && (
        <div className="mb-5 p-3 rounded-md bg-rose-50 border border-rose-200 text-rose-700 text-xs flex items-center space-x-2">
          <AlertCircle className="w-4 h-4 flex-shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      <div className="border border-slate-200 rounded-lg p-4 mb-6 bg-white hover:bg-slate-50 transition-colors">
        <label className="flex items-start space-x-3 cursor-pointer">
          <input
            type="checkbox"
            checked={ageAttested}
            onChange={(e) => {
              setAgeAttested(e.target.checked);
              if (e.target.checked) setErrorMsg(null);
            }}
            className="mt-1 h-4 w-4 text-emerald-600 focus:ring-emerald-500 border-slate-300 rounded"
          />
          <div className="text-sm">
            <span className="font-medium text-slate-900">Age Attestation (18+ Only)</span>
            <p className="text-xs text-slate-500 mt-0.5">
              I self-attest that I am 18 years of age or older. No date of birth or legal identification is collected.
            </p>
          </div>
        </label>
      </div>

      <div className="flex flex-col sm:flex-row items-center justify-end space-y-3 sm:space-y-0 sm:space-x-3 pt-2">
        <button
          onClick={handleDecline}
          disabled={loading}
          className="w-full sm:w-auto px-4 py-2 border border-slate-300 text-slate-700 text-sm font-medium rounded-lg hover:bg-slate-100 transition-colors flex items-center justify-center space-x-1.5"
        >
          <XCircle className="w-4 h-4 text-slate-500" />
          <span>Decline & Exit</span>
        </button>

        <button
          onClick={handleGrant}
          disabled={loading || !ageAttested}
          className={`w-full sm:w-auto px-5 py-2 text-sm font-medium rounded-lg shadow-sm transition-colors flex items-center justify-center space-x-1.5 ${
            ageAttested && !loading
              ? 'bg-emerald-600 text-white hover:bg-emerald-700'
              : 'bg-slate-200 text-slate-400 cursor-not-allowed'
          }`}
        >
          <CheckCircle2 className="w-4 h-4" />
          <span>{loading ? 'Recording...' : 'Accept & Start Session'}</span>
        </button>
      </div>
    </div>
  );
};
