import React, { useState, useEffect, useRef } from 'react';
import { Send, User, Bot, ShieldAlert, Trash2, Power, HelpCircle } from 'lucide-react';
import { api } from '../../api/client';
import { MessageItem } from '../../types';
import { CheckinView } from '../checkins/CheckinView';

interface ChatViewProps {
  onSessionEnded: () => void;
  onDataDeleted: () => void;
}

export const ChatView: React.FC<ChatViewProps> = ({
  onSessionEnded,
  onDataDeleted,
}) => {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<MessageItem[]>([]);
  const [inputText, setInputText] = useState<string>('');
  const [loading, setLoading] = useState<boolean>(false);
  const [isDeleting, setIsDeleting] = useState<boolean>(false);
  const [showPrivacyModal, setShowPrivacyModal] = useState<boolean>(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const initSession = async () => {
    try {
      const sess = await api.createSession();
      setSessionId(sess.id);
      // Seed welcome prompt from system
      setMessages([
        {
          id: 'welcome-msg',
          speaker: 'system',
          text: 'Welcome to this demo session. You may share short reflections or synthetic check-ins. You do not need to provide more detail than you are comfortable with. All reviews are simulated.',
          created_at: new Date().toISOString(),
        },
      ]);
    } catch (err: any) {
      console.error('Session init error:', err);
    }
  };

  useEffect(() => {
    initSession();
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputText.trim() || !sessionId || loading) return;

    const currentText = inputText.trim();
    setInputText('');
    setLoading(true);

    const tempMsgId = `temp-${Date.now()}`;
    const optimMsg: MessageItem = {
      id: tempMsgId,
      speaker: 'participant',
      text: currentText,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, optimMsg]);

    try {
      const resp = await api.postMessage(sessionId, currentText);
      setMessages((prev) =>
        prev.map((m) => (m.id === tempMsgId ? resp.message : m)).concat([resp.reply])
      );
    } catch (err: any) {
      const errMsg: MessageItem = {
        id: `err-${Date.now()}`,
        speaker: 'system',
        text: 'The demo could not assess this message. That does not mean there is no concern.',
        created_at: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, errMsg]);
    } finally {
      setLoading(false);
    }
  };

  const handleRequestReview = async () => {
    if (!sessionId) return;
    setLoading(true);
    try {
      const res = await api.requestReview(sessionId);
      setMessages((prev) => [
        ...prev,
        {
          id: `req-${Date.now()}`,
          speaker: 'system',
          text: res.message,
          created_at: new Date().toISOString(),
        },
      ]);
    } catch (err: any) {
      alert('Could not submit simulated review request.');
    } finally {
      setLoading(false);
    }
  };

  const handleEndSession = async () => {
    if (sessionId) {
      await api.endSession(sessionId);
    }
    onSessionEnded();
  };

  const handleDeleteData = async () => {
    if (!window.confirm('Are you sure you want to delete all demo data? This immediately invalidates your session, cryptographically erases all stored messages, check-ins, and cases.')) {
      return;
    }
    setIsDeleting(true);
    try {
      await api.requestDeletion();
      alert('Your demo data has been completely erased.');
      onDataDeleted();
    } catch (err: any) {
      alert(err.message || 'Failed to complete deletion request.');
      setIsDeleting(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto my-6 px-4 space-y-6">
      {/* Top Banner & Status */}
      <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
            Pseudonymous Participant Session
            <span className="text-[11px] font-mono bg-slate-100 text-slate-700 px-2 py-0.5 rounded">
              Active • E2E Encrypted
            </span>
          </h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Messages are encrypted using an isolated AES-256 data key.
          </p>
        </div>

        <div className="flex items-center space-x-2">
          <button
            onClick={handleRequestReview}
            disabled={loading}
            className="px-3 py-1.5 text-xs font-semibold bg-amber-50 text-amber-800 border border-amber-300 rounded-lg hover:bg-amber-100 transition-colors flex items-center gap-1.5 shadow-sm"
          >
            <HelpCircle className="w-3.5 h-3.5 text-amber-600" />
            <span>Request Demo Counsellor Review</span>
          </button>

          <button
            onClick={handleEndSession}
            className="px-3 py-1.5 text-xs font-semibold bg-slate-100 text-slate-700 hover:bg-slate-200 rounded-lg transition-colors flex items-center gap-1.5"
            title="End session"
          >
            <Power className="w-3.5 h-3.5 text-slate-500" />
            <span>End Session</span>
          </button>

          <button
            onClick={() => setShowPrivacyModal(true)}
            className="px-3 py-1.5 text-xs font-semibold bg-rose-50 text-rose-700 border border-rose-200 hover:bg-rose-100 rounded-lg transition-colors flex items-center gap-1.5"
            title="Manage privacy & deletion"
          >
            <Trash2 className="w-3.5 h-3.5" />
            <span>Privacy / Delete</span>
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: Chat Conversation */}
        <div className="lg:col-span-2 bg-white border border-slate-200 rounded-xl shadow-sm flex flex-col h-[520px]">
          <div className="p-3 border-b border-slate-100 bg-slate-50 rounded-t-xl text-xs text-slate-500 flex items-center justify-between">
            <span>Participant Chat Console</span>
            <span className="font-mono text-[10px]">Session: {sessionId ? sessionId.slice(0, 8) : '...'}</span>
          </div>

          <div className="flex-1 p-4 overflow-y-auto space-y-3.5 text-sm">
            {messages.map((m) => {
              const isUser = m.speaker === 'participant';
              return (
                <div
                  key={m.id}
                  className={`flex items-start space-x-2.5 ${isUser ? 'justify-end' : 'justify-start'}`}
                >
                  {!isUser && (
                    <div className="w-7 h-7 rounded-full bg-emerald-100 text-emerald-700 flex items-center justify-center flex-shrink-0 mt-0.5">
                      <Bot className="w-4 h-4" />
                    </div>
                  )}

                  <div
                    className={`max-w-[80%] rounded-2xl px-4 py-2.5 leading-relaxed text-sm shadow-sm ${
                      isUser
                        ? 'bg-emerald-600 text-white rounded-br-none'
                        : 'bg-slate-100 text-slate-800 rounded-bl-none border border-slate-200'
                    }`}
                  >
                    <div>{m.text}</div>
                    <div
                      className={`text-[9px] mt-1 ${isUser ? 'text-emerald-200 text-right' : 'text-slate-400'}`}
                    >
                      {new Date(m.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                    </div>
                  </div>

                  {isUser && (
                    <div className="w-7 h-7 rounded-full bg-slate-200 text-slate-700 flex items-center justify-center flex-shrink-0 mt-0.5">
                      <User className="w-4 h-4" />
                    </div>
                  )}
                </div>
              );
            })}
            <div ref={messagesEndRef} />
          </div>

          {/* Chat Input */}
          <form onSubmit={handleSendMessage} className="p-3 border-t border-slate-200 bg-white rounded-b-xl">
            <div className="relative">
              <input
                type="text"
                value={inputText}
                onChange={(e) => setInputText(e.target.value)}
                placeholder="Share a thought or synthetic check-in message..."
                maxLength={2000}
                disabled={loading}
                className="w-full pl-3 pr-20 py-2.5 text-sm bg-slate-50 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-emerald-500 focus:bg-white"
              />
              <div className="absolute right-2 top-2 flex items-center space-x-2">
                <span className="text-[10px] text-slate-400">{inputText.length}/2000</span>
                <button
                  type="submit"
                  disabled={loading || !inputText.trim()}
                  className={`p-1.5 rounded-md text-white transition-colors ${
                    inputText.trim() && !loading
                      ? 'bg-emerald-600 hover:bg-emerald-700'
                      : 'bg-slate-300 cursor-not-allowed'
                  }`}
                >
                  <Send className="w-4 h-4" />
                </button>
              </div>
            </div>
          </form>
        </div>

        {/* Right Column: Check-in widget & Safety Info */}
        <div className="space-y-4">
          <CheckinView />

          <div className="bg-slate-50 border border-slate-200 rounded-xl p-4 text-xs text-slate-600 space-y-2">
            <div className="font-semibold text-slate-800 flex items-center gap-1.5">
              <ShieldAlert className="w-4 h-4 text-slate-600" />
              <span>Safety & Transparency Invariants</span>
            </div>
            <p>
              • Transparent, deterministic safety rules check for distress patterns without using opaque generative AI.
            </p>
            <p>
              • If distress language is identified, a simulated case is created in the dashboard for human review.
            </p>
            <p>
              • No diagnostic labels are ever inferred from your input.
            </p>
          </div>
        </div>
      </div>

      {/* Privacy & Deletion Modal */}
      {showPrivacyModal && (
        <div className="fixed inset-0 bg-slate-900/50 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-xl max-w-md w-full p-6 shadow-xl space-y-4">
            <div className="flex items-center space-x-3 text-rose-600">
              <ShieldAlert className="w-6 h-6" />
              <h3 className="text-lg font-bold text-slate-900">Privacy & Cryptographic Erasure</h3>
            </div>
            <p className="text-xs text-slate-600 leading-relaxed">
              When you delete your demo data, the server:
            </p>
            <ul className="text-xs text-slate-600 list-disc pl-5 space-y-1">
              <li>Destroys the participant AES-256 data key (cryptographic erase).</li>
              <li>Purges all messages, check-ins, case reviews, and summaries.</li>
              <li>Cancels any pending background jobs for this session.</li>
              <li>Appends one non-identifying completion event to the tamper-evident audit chain.</li>
            </ul>

            <div className="pt-2 flex items-center justify-end space-x-3">
              <button
                onClick={() => setShowPrivacyModal(false)}
                className="px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100 rounded-lg"
              >
                Cancel
              </button>
              <button
                onClick={handleDeleteData}
                disabled={isDeleting}
                className="px-4 py-2 text-xs font-semibold bg-rose-600 hover:bg-rose-700 text-white rounded-lg shadow-sm"
              >
                {isDeleting ? 'Erasing...' : 'Confirm Complete Erasure'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
