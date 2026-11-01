import React from 'react';
import { Shield, MessageSquare, ClipboardList, Activity, LogOut, ExternalLink } from 'lucide-react';

interface NavbarProps {
  currentTab: 'participant' | 'counsellor' | 'research';
  setCurrentTab: (tab: 'participant' | 'counsellor' | 'research') => void;
  isCounsellorLoggedIn: boolean;
  onCounsellorLogout: () => void;
  onQuickExit: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  currentTab,
  setCurrentTab,
  isCounsellorLoggedIn,
  onCounsellorLogout,
  onQuickExit,
}) => {
  return (
    <header className="bg-white border-b border-slate-200 sticky top-0 z-30 shadow-sm">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between items-center h-16">
          <div className="flex items-center space-x-3 cursor-pointer" onClick={() => setCurrentTab('participant')}>
            <div className="w-9 h-9 rounded-lg bg-emerald-600 flex items-center justify-center text-white shadow">
              <Shield className="w-5 h-5" />
            </div>
            <div>
              <div className="font-bold text-slate-900 leading-tight flex items-center gap-2">
                Distress Signal Monitor
                <span className="text-[10px] uppercase font-semibold px-1.5 py-0.5 rounded bg-emerald-100 text-emerald-800">
                  Prototype v3.0
                </span>
              </div>
              <div className="text-xs text-slate-500">Privacy-First Human Case Review System</div>
            </div>
          </div>

          <nav className="flex items-center space-x-1 sm:space-x-2">
            <button
              onClick={() => setCurrentTab('participant')}
              className={`px-3 py-2 rounded-md text-sm font-medium transition-colors flex items-center space-x-1.5 ${
                currentTab === 'participant'
                  ? 'bg-slate-100 text-slate-900 border border-slate-300'
                  : 'text-slate-600 hover:text-slate-900 hover:bg-slate-50'
              }`}
            >
              <MessageSquare className="w-4 h-4 text-emerald-600" />
              <span>Participant Demo</span>
            </button>

            <button
              onClick={() => setCurrentTab('counsellor')}
              className={`px-3 py-2 rounded-md text-sm font-medium transition-colors flex items-center space-x-1.5 ${
                currentTab === 'counsellor'
                  ? 'bg-slate-100 text-slate-900 border border-slate-300'
                  : 'text-slate-600 hover:text-slate-900 hover:bg-slate-50'
              }`}
            >
              <ClipboardList className="w-4 h-4 text-indigo-600" />
              <span>Simulated Counsellor</span>
              {isCounsellorLoggedIn && (
                <span className="w-2 h-2 rounded-full bg-emerald-500" title="Signed In" />
              )}
            </button>

            <button
              onClick={() => setCurrentTab('research')}
              className={`px-3 py-2 rounded-md text-sm font-medium transition-colors flex items-center space-x-1.5 ${
                currentTab === 'research'
                  ? 'bg-slate-100 text-slate-900 border border-slate-300'
                  : 'text-slate-600 hover:text-slate-900 hover:bg-slate-50'
              }`}
            >
              <Activity className="w-4 h-4 text-purple-600" />
              <span>Research NLP</span>
            </button>
          </nav>

          <div className="flex items-center space-x-2">
            {isCounsellorLoggedIn && currentTab === 'counsellor' && (
              <button
                onClick={onCounsellorLogout}
                className="px-2.5 py-1.5 rounded text-xs text-slate-600 hover:bg-slate-100 transition-colors flex items-center space-x-1"
                title="Log out of counsellor demo session"
              >
                <LogOut className="w-3.5 h-3.5" />
                <span>Logout</span>
              </button>
            )}

            <button
              onClick={onQuickExit}
              className="px-3 py-1.5 rounded-md text-xs font-semibold bg-rose-50 text-rose-700 hover:bg-rose-100 border border-rose-200 transition-colors flex items-center space-x-1"
              title="Immediately hide conversation panel (does not delete data)"
            >
              <ExternalLink className="w-3.5 h-3.5" />
              <span>Quick Exit</span>
            </button>
          </div>
        </div>
      </div>
    </header>
  );
};
