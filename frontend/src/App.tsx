import React, { useState, useEffect } from 'react';
import { DisclaimerBanner } from './components/DisclaimerBanner';
import { Navbar } from './components/Navbar';
import { ConsentView } from './features/consent/ConsentView';
import { ChatView } from './features/chat/ChatView';
import { CounsellorQueueView } from './features/counsellor-queue/CounsellorQueueView';
import { CaseDetailView } from './features/case-review/CaseDetailView';
import { ResearchView } from './features/research/ResearchView';
import { api } from './api/client';
import { ShieldCheck, EyeOff, RotateCcw } from 'lucide-react';

export const App: React.FC = () => {
  const [currentTab, setCurrentTab] = useState<'participant' | 'counsellor' | 'research'>('participant');
  const [participantState, setParticipantState] = useState<'no_consent' | 'consented' | 'declined'>('no_consent');
  const [isCounsellorLoggedIn, setIsCounsellorLoggedIn] = useState<boolean>(false);
  const [selectedCaseId, setSelectedCaseId] = useState<string | null>(null);
  const [quickExitActive, setQuickExitActive] = useState<boolean>(false);

  // Initialize participant session on load
  useEffect(() => {
    const bootstrapParticipant = async () => {
      try {
        await api.createParticipant();
      } catch (_) {}
    };
    bootstrapParticipant();
  }, []);

  const handleQuickExit = () => {
    setQuickExitActive(true);
  };

  const handleRestoreFromQuickExit = () => {
    setQuickExitActive(false);
  };

  if (quickExitActive) {
    return (
      <div className="min-h-screen bg-slate-100 flex flex-col items-center justify-center p-6 text-slate-800">
        <div className="max-w-md w-full bg-white p-6 rounded-xl border border-slate-200 shadow-sm text-center space-y-4">
          <EyeOff className="w-10 h-10 text-slate-400 mx-auto" />
          <h2 className="text-lg font-bold text-slate-900">Screen Hidden (Quick Exit)</h2>
          <p className="text-xs text-slate-500 leading-relaxed">
            The demonstration interface was immediately cleared from view. Your backend data was not deleted by this action.
          </p>
          <button
            onClick={handleRestoreFromQuickExit}
            className="px-4 py-2 bg-slate-800 hover:bg-slate-900 text-white text-xs font-semibold rounded-lg shadow-sm flex items-center justify-center gap-1.5 mx-auto"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            <span>Return to Demonstration</span>
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col">
      <DisclaimerBanner />
      <Navbar
        currentTab={currentTab}
        setCurrentTab={(tab) => {
          setSelectedCaseId(null);
          setCurrentTab(tab);
        }}
        isCounsellorLoggedIn={isCounsellorLoggedIn}
        onCounsellorLogout={async () => {
          try {
            await api.logout();
          } catch (_) {}
          setIsCounsellorLoggedIn(false);
          setSelectedCaseId(null);
        }}
        onQuickExit={handleQuickExit}
      />

      <main className="flex-1 pb-12">
        {currentTab === 'participant' && (
          <div>
            {participantState === 'no_consent' && (
              <ConsentView
                onConsentGranted={() => setParticipantState('consented')}
                onConsentDeclined={() => setParticipantState('declined')}
              />
            )}

            {participantState === 'declined' && (
              <div className="max-w-md mx-auto my-12 p-8 bg-white border border-slate-200 rounded-xl shadow-sm text-center space-y-3">
                <ShieldCheck className="w-8 h-8 text-slate-400 mx-auto" />
                <h3 className="text-base font-bold text-slate-800">Participation Declined</h3>
                <p className="text-xs text-slate-600">
                  You chose not to consent to the demonstration. Zero message data will be processed or stored.
                </p>
                <button
                  onClick={() => setParticipantState('no_consent')}
                  className="px-4 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold rounded-lg"
                >
                  Review Consent Again
                </button>
              </div>
            )}

            {participantState === 'consented' && (
              <ChatView
                onSessionEnded={() => setParticipantState('no_consent')}
                onDataDeleted={() => setParticipantState('no_consent')}
              />
            )}
          </div>
        )}

        {currentTab === 'counsellor' && (
          <div>
            {selectedCaseId ? (
              <CaseDetailView
                caseId={selectedCaseId}
                onBack={() => setSelectedCaseId(null)}
              />
            ) : (
              <CounsellorQueueView
                isLoggedIn={isCounsellorLoggedIn}
                onLoginSuccess={() => {
                  setIsCounsellorLoggedIn(true);
                }}
                onSelectCase={(caseId) => setSelectedCaseId(caseId)}
              />
            )}
          </div>
        )}

        {currentTab === 'research' && <ResearchView />}
      </main>

      <footer className="border-t border-slate-200 bg-white py-4 text-center text-xs text-slate-500">
        AI-Assisted Longitudinal Distress Signal Monitoring and Human Case Review • Academic Research Prototype
      </footer>
    </div>
  );
};

export default App;
