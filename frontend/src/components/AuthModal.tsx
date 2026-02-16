import { useState } from 'react';

interface AuthModalProps {
  isOpen: boolean;
  onClose: () => void;
  onLoginSuccess: (token: string, email: string) => void;
}

const AuthModal = ({ isOpen, onClose, onLoginSuccess }: AuthModalProps) => {
  const [email, setEmail] = useState('');
  const [otp, setOtp] = useState('');
  const [step, setStep] = useState<'email' | 'otp'>('email');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  if (!isOpen) return null;

  const handleRequestOtp = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      const res = await fetch('http://localhost:8005/auth/request-otp', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email }),
      });
      const data = await res.json();
      if (res.ok) {
        setStep('otp');
      } else {
        setError(data.detail || 'Failed to request OTP');
      }
    } catch {
      setError('Connection error');
    } finally {
      setLoading(false);
    }
  };

  const handleVerifyOtp = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      const res = await fetch('http://localhost:8005/auth/verify-otp', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, otp }),
      });
      const data = await res.json();
      if (res.ok) {
        onLoginSuccess(data.access_token, email);
        onClose();
      } else {
        setError(data.detail || 'Invalid OTP');
      }
    } catch {
      setError('Connection error');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 backdrop-blur-sm animate-in fade-in duration-300">
      <div className="bg-white dark:bg-slate-900 rounded-[40px] p-10 w-full max-w-md shadow-2xl relative animate-in zoom-in-95 duration-300 border border-white/10">
        <button
          onClick={onClose}
          className="absolute top-8 right-8 p-2 text-slate-400 dark:text-slate-600 hover:text-slate-600 dark:hover:text-slate-400 transition-colors"
        >
          <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M6 18L18 6M6 6l12 12"></path></svg>
        </button>

        <h2 className="text-4xl font-black text-indigo-950 dark:text-white mb-3 tracking-tight">
          {step === 'email' ? 'NYU Sign In' : 'Verify Identity'}
        </h2>
        <p className="text-slate-500 dark:text-slate-400 mb-10 font-bold uppercase tracking-widest text-[10px]">
          {step === 'email'
            ? 'Use your @nyu.edu credentials to access your shortlist.'
            : `6-digit security code sent to ${email}`}
        </p>

        <form onSubmit={step === 'email' ? handleRequestOtp : handleVerifyOtp} className="space-y-8">
          {step === 'email' ? (
            <div>
              <label className="block text-[10px] font-black text-slate-400 dark:text-slate-600 uppercase tracking-[0.2em] mb-3">NetID Email</label>
              <input
                type="email"
                required
                placeholder="netid@nyu.edu"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full p-5 bg-slate-50 dark:bg-slate-800 dark:text-white border-2 border-slate-100 dark:border-slate-800 rounded-2xl focus:border-indigo-500 focus:ring-8 focus:ring-indigo-500/10 outline-none transition-all font-bold text-lg"
              />
            </div>
          ) : (
            <div>
              <label className="block text-[10px] font-black text-slate-400 dark:text-slate-600 uppercase tracking-[0.2em] mb-3">Verification Code</label>
              <input
                type="text"
                required
                maxLength={6}
                placeholder="••••••"
                value={otp}
                onChange={(e) => setOtp(e.target.value)}
                className="w-full p-5 bg-slate-50 dark:bg-slate-800 dark:text-white border-2 border-slate-100 dark:border-slate-800 rounded-2xl focus:border-indigo-500 focus:ring-8 focus:ring-indigo-500/10 outline-none transition-all font-black tracking-[0.8em] text-center text-3xl"
              />
            </div>
          )}

          {error && <p className="text-red-500 font-black text-[10px] uppercase tracking-widest bg-red-500/10 p-4 rounded-xl border border-red-500/20">{error}</p>}

          <button
            type="submit"
            disabled={loading}
            className="w-full bg-indigo-600 text-white font-black py-5 rounded-2xl shadow-xl shadow-indigo-500/20 hover:bg-indigo-700 active:scale-[0.98] transition-all disabled:opacity-50 uppercase tracking-[0.2em] text-sm"
          >
            {loading ? 'Authenticating...' : step === 'email' ? 'Request Code' : 'Verify Code'}
          </button>

          {step === 'otp' && (
            <button
              type="button"
              onClick={() => setStep('email')}
              className="w-full text-indigo-600 dark:text-indigo-400 font-black uppercase tracking-widest text-[10px] hover:text-indigo-800 transition-colors"
            >
              ← Use a different email
            </button>
          )}
        </form>
      </div>
    </div>
  );
};

export default AuthModal;
