import { useState, useEffect } from 'react'
import Dashboard from './components/Dashboard'
import LandingPage from './components/LandingPage'

interface User {
    email: string;
}

function App() {
    const [user, setUser] = useState<User | null>(null);
    const [token, setToken] = useState<string | null>(localStorage.getItem('token'));
    const [loading, setLoading] = useState(true);
    const [darkMode, setDarkMode] = useState<boolean>(localStorage.getItem('theme') !== 'light');

    // Persist Theme
    useEffect(() => {
        if (darkMode) {
            document.documentElement.classList.add('dark');
            localStorage.setItem('theme', 'dark');
        } else {
            document.documentElement.classList.remove('dark');
            localStorage.setItem('theme', 'light');
        }
    }, [darkMode]);

    // Check Auth on Mount
    useEffect(() => {
        const verifyToken = async () => {
            if (!token) {
                setLoading(false);
                return;
            }

            try {
                const res = await fetch('http://localhost:8005/users/me', {
                    headers: { 'Authorization': `Bearer ${token}` }
                });

                if (res.ok) {
                    const userData = await res.json();
                    setUser(userData);
                } else {
                    handleLogout();
                }
            } catch {
                handleLogout();
            } finally {
                setLoading(false);
            }
        };

        verifyToken();
    }, [token]); // Add token dependency to re-verify if token changes (though mainly for initial load)

    const handleLoginSuccess = (newToken: string, email: string) => {
        localStorage.setItem('token', newToken);
        setToken(newToken);
        setUser({ email });
    };

    const handleLogout = () => {
        localStorage.removeItem('token');
        setToken(null);
        setUser(null);
    };

    if (loading) {
        return (
            <div className={`min-h-screen flex items-center justify-center transition-colors duration-300 ${darkMode ? 'bg-black' : 'bg-slate-50'}`}>
                <div className="flex flex-col items-center gap-4">
                    <div className="w-12 h-12 border-4 border-violet-600 border-t-transparent rounded-full animate-spin"></div>
                    <p className="text-violet-600 font-black tracking-[0.2em] text-xs uppercase animate-pulse">Initializing Secure Uplink...</p>
                </div>
            </div>
        );
    }

    return (
        <div className={darkMode ? 'dark' : ''}>
            {user && token ? (
                <div className={`min-h-screen transition-colors duration-300 ${darkMode ? 'bg-black text-slate-100 dark' : 'bg-slate-50 text-slate-900'} font-sans selection:bg-violet-500/30 overflow-x-hidden`}>
                    <Dashboard
                        user={user}
                        token={token}
                        onLogout={handleLogout}
                        darkMode={darkMode}
                        setDarkMode={setDarkMode}
                    />
                </div>
            ) : (
                <LandingPage
                    onLoginSuccess={handleLoginSuccess}
                    darkMode={darkMode}
                    setDarkMode={setDarkMode}
                />
            )}
        </div>
    )
}

export default App
