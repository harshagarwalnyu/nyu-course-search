import React from 'react';

interface ModelStatusBannerProps {
    status: {
        current_model: "lightweight" | "full";
        qwen3_available: boolean;
        qwen3_ready: boolean;
        model_info: Record<string, unknown>;
    } | null;
}

const ModelStatusBanner: React.FC<ModelStatusBannerProps> = ({ status }) => {
    if (!status || status.current_model === 'full' || !status.qwen3_ready) {
        return null;
    }

    return (
        <div className="fixed bottom-10 left-1/2 -translate-x-1/2 z-50 animate-in slide-in-from-bottom-10 duration-700">
            <div className="bg-gradient-to-r from-violet-600 to-purple-600 p-[2px] rounded-3xl shadow-2xl shadow-violet-500/40">
                <div className="bg-white dark:bg-black rounded-[22px] px-8 py-4 flex items-center gap-6">
                    <div className="w-12 h-12 bg-violet-600/10 rounded-2xl flex items-center justify-center">
                        <svg className="w-6 h-6 text-violet-600 animate-pulse" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 10V3L4 14h7v7l9-11h-7z" />
                        </svg>
                    </div>

                    <div className="flex flex-col">
                        <div className="flex items-center gap-2">
                            <span className="text-[10px] font-black text-violet-600 uppercase tracking-widest leading-none">Intelligence Upgrade Ready</span>
                            <span className="bg-violet-600 text-[8px] font-black text-white px-2 py-0.5 rounded-full uppercase tracking-tighter">SOTA</span>
                        </div>
                        <h3 className="text-sm font-bold text-slate-900 dark:text-white mt-1">
                            Qwen3-Embedding-8B is now available
                        </h3>
                        <p className="text-xs text-slate-500 dark:text-zinc-600 font-medium">
                            Experience 40% better search accuracy and semantic understanding.
                        </p>
                    </div>

                    <button
                        onClick={() => window.location.reload()}
                        className="bg-violet-600 hover:bg-violet-700 text-white font-black px-6 py-3 rounded-xl transition-all active:scale-95 shadow-lg shadow-violet-500/20 whitespace-nowrap text-sm"
                    >
                        Refresh to Apply
                    </button>
                </div>
            </div>
        </div>
    );
};

export default ModelStatusBanner;
