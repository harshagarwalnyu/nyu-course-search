import { useState } from 'react';
import { Sun, Moon } from 'lucide-react';

interface LandingPageProps {
    onLoginSuccess: (token: string, email: string) => void;
    darkMode: boolean;
    setDarkMode: (value: boolean) => void;
}

export default function LandingPage({ onLoginSuccess, darkMode, setDarkMode }: LandingPageProps) {
    const [email, setEmail] = useState('');
    const [otp, setOtp] = useState('');
    const [step, setStep] = useState<'email' | 'otp'>('email');
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState('');

    const handleRequestOtp = async (e: React.FormEvent) => {
        e.preventDefault();
        setLoading(true);
        setError('');

        // Basic client-side validation
        if (!email.endsWith('@nyu.edu')) {
            setError('Please use a valid @nyu.edu email address.');
            setLoading(false);
            return;
        }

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
            setError('Connection error. Is the backend running?');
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
        <div className={`min-h-screen flex flex-col items-center justify-center p-6 transition-colors duration-500 ${darkMode ? 'bg-black text-white' : 'bg-slate-50 text-slate-900'}`}>
            
            {/* Theme Toggle (Absolute Top Right) */}
            <button
                onClick={() => setDarkMode(!darkMode)}
                className="absolute top-6 right-6 p-4 rounded-2xl bg-white dark:bg-zinc-950 border-2 border-slate-100 dark:border-zinc-900 text-slate-600 dark:text-slate-400 hover:border-violet-500 dark:hover:border-violet-500 transition-all shadow-xl shadow-violet-500/5"
            >
                {darkMode ? <Sun className="w-6 h-6" /> : <Moon className="w-6 h-6" />}
            </button>

            {/* Main Content */}
            <div className="w-full max-w-lg space-y-12 animate-in fade-in slide-in-from-bottom-8 duration-1000">
                
                {/* Header / Branding */}
                <div className="text-center space-y-4">
                    <h1 className="text-7xl font-black tracking-tighter text-violet-950 dark:text-white mb-2">
                        NYU <span className="text-transparent bg-clip-text bg-gradient-to-r from-violet-600 to-purple-600">Navigator</span>
                    </h1>
                    <p className="text-xl font-bold text-slate-400 dark:text-zinc-600 uppercase tracking-[0.2em]">
                        Private Access Portal
                    </p>
                </div>

                {/* Login Card */}
                <div className="bg-white dark:bg-zinc-950 p-10 rounded-[40px] shadow-2xl shadow-violet-500/10 border border-slate-100 dark:border-zinc-900 relative overflow-hidden">
                    
                    {/* Decorative Background Blob */}
                    <div className="absolute -top-20 -right-20 w-60 h-60 bg-violet-500/10 rounded-full blur-3xl pointer-events-none"></div>

                    <h2 className="text-3xl font-black text-slate-900 dark:text-white mb-2 tracking-tight relative z-10">
                        {step === 'email' ? 'Student Sign In' : 'Verify Identity'}
                    </h2>
                    <p className="text-slate-500 dark:text-slate-500 mb-8 font-bold text-xs uppercase tracking-widest relative z-10">
                        {step === 'email' 
                            ? 'Authorized NYU Personnel Only' 
                            : `Enter the code sent to ${email}`}
                    </p>

                    <form onSubmit={step === 'email' ? handleRequestOtp : handleVerifyOtp} className="space-y-8 relative z-10">
                        {step === 'email' ? (
                            <div className="space-y-3">
                                <label className="block text-[10px] font-black text-slate-400 dark:text-slate-600 uppercase tracking-[0.2em]">NetID Email</label>
                                <input
                                    type="email"
                                    required
                                    autoFocus
                                    placeholder="netid@nyu.edu"
                                    value={email}
                                    onChange={(e) => setEmail(e.target.value)}
                                    className="w-full p-5 bg-slate-50 dark:bg-black dark:text-white border-2 border-slate-100 dark:border-zinc-900 rounded-2xl focus:border-violet-500 focus:ring-8 focus:ring-violet-500/10 outline-none transition-all font-bold text-lg placeholder:text-slate-300 dark:placeholder:text-zinc-800"
                                />
                            </div>
                        ) : (
                            <div className="space-y-3">
                                <label className="block text-[10px] font-black text-slate-400 dark:text-slate-600 uppercase tracking-[0.2em]">Security Code</label>
                                <input
                                    type="text"
                                    required
                                    autoFocus
                                    maxLength={6}
                                    placeholder="••••••"
                                    value={otp}
                                    onChange={(e) => setOtp(e.target.value)}
                                    className="w-full p-5 bg-slate-50 dark:bg-black dark:text-white border-2 border-slate-100 dark:border-zinc-900 rounded-2xl focus:border-violet-500 focus:ring-8 focus:ring-violet-500/10 outline-none transition-all font-black tracking-[0.8em] text-center text-3xl placeholder:text-slate-300 dark:placeholder:text-zinc-800"
                                />
                            </div>
                        )}

                        {error && (
                            <div className="animate-in fade-in slide-in-from-top-2 duration-300">
                                <p className="text-red-500 font-black text-[10px] uppercase tracking-widest bg-red-50 dark:bg-red-500/10 p-4 rounded-xl border border-red-100 dark:border-red-500/20 text-center">
                                    {error}
                                </p>
                            </div>
                        )}

                        <button
                            type="submit"
                            disabled={loading}
                            className="w-full bg-violet-600 text-white font-black py-5 rounded-2xl shadow-xl shadow-violet-500/20 hover:bg-violet-700 hover:shadow-2xl hover:shadow-violet-500/30 active:scale-[0.98] transition-all disabled:opacity-50 disabled:cursor-not-allowed uppercase tracking-[0.2em] text-sm flex items-center justify-center gap-2"
                        >
                            {loading ? (
                                <>
                                    <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin"></div>
                                    <span>Processing...</span>
                                </>
                            ) : (
                                <span>{step === 'email' ? 'Request Access' : 'Authenticate'}</span>
                            )}
                        </button>

                        {step === 'otp' && (
                            <button
                                type="button"
                                onClick={() => {
                                    setStep('email');
                                    setError('');
                                    setOtp('');
                                }}
                                className="w-full text-violet-600 dark:text-violet-400 font-black uppercase tracking-widest text-[10px] hover:text-violet-800 dark:hover:text-violet-300 transition-colors"
                            >
                                ← Return to Email Entry
                            </button>
                        )}
                    </form>
                </div>

                {/* Footer Credits */}
                <div className="text-center space-y-2">
                    <p className="text-slate-400 dark:text-zinc-700 font-black tracking-[0.3em] text-[10px]">
                        SECURE ENVIRONMENT
                    </p>
                    <div className="flex justify-center gap-4 text-slate-300 dark:text-zinc-800 font-bold text-[10px] uppercase tracking-widest">
                        <span>New York University</span>
                        <span>•</span>
                        <span>Machine Learning</span>
                    </div>
                </div>

            </div>
        </div>
    );
}
