import React, { useEffect, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';

interface ThinkingTraceProps {
    isVisible: boolean;
    steps: string[];
    isComplete: boolean;
    modelName?: string;
}

const ThinkingTrace: React.FC<ThinkingTraceProps> = ({
    isVisible,
    steps,
    isComplete,
    modelName = "Llama 4 Maverick (Groq)"
}) => {
    const scrollRef = useRef<HTMLDivElement>(null);

    // Auto-scroll to bottom as new steps arrive
    useEffect(() => {
        if (scrollRef.current) {
            scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
        }
    }, [steps]);

    return (
        <AnimatePresence>
            {isVisible && (
                <motion.div
                    initial={{ opacity: 0, height: 0 }}
                    animate={{ opacity: 1, height: 'auto' }}
                    exit={{ opacity: 0, height: 0 }}
                    className="w-full max-w-4xl mx-auto mb-6 overflow-hidden rounded-lg border border-purple-500/30 bg-gray-900/50 backdrop-blur-sm shadow-lg shadow-purple-500/10"
                >
                    {/* Header */}
                    <div className="flex items-center justify-between px-4 py-2 bg-gradient-to-r from-purple-900/50 to-transparent border-b border-purple-500/20">
                        <div className="flex items-center space-x-2">
                            <span className="relative flex h-3 w-3">
                                {!isComplete && (
                                    <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-purple-400 opacity-75"></span>
                                )}
                                <span className={`relative inline-flex rounded-full h-3 w-3 ${isComplete ? 'bg-green-500' : 'bg-purple-500'}`}></span>
                            </span>
                            <span className="text-xs font-mono text-purple-200 font-bold uppercase tracking-wider">
                                {isComplete ? 'Reasoning Complete' : 'Reasoning Engine Active'}
                            </span>
                        </div>
                        <div className="text-xs text-gray-400 font-mono">
                            Powered by {modelName}
                        </div>
                    </div>

                    {/* Trace Content */}
                    <div
                        ref={scrollRef}
                        className="p-4 font-mono text-sm space-y-2 max-h-60 overflow-y-auto custom-scrollbar"
                    >
                        {steps.length === 0 ? (
                            <div className="text-gray-500 italic animate-pulse">Initializing cognitive graph...</div>
                        ) : (
                            steps.map((step, index) => (
                                <motion.div
                                    key={index}
                                    initial={{ opacity: 0, x: -10 }}
                                    animate={{ opacity: 1, x: 0 }}
                                    transition={{ duration: 0.2 }}
                                    className="flex items-start space-x-3 group"
                                >
                                    <span className="text-gray-600 mt-0.5 select-none">{String(index + 1).padStart(2, '0')}</span>
                                    <span className="text-gray-300 group-hover:text-purple-300 transition-colors">
                                        {step}
                                    </span>
                                </motion.div>
                            ))
                        )}

                        {!isComplete && (
                            <motion.div
                                initial={{ opacity: 0 }}
                                animate={{ opacity: 1 }}
                                className="flex items-center space-x-2 text-purple-400/50 pl-8 pt-1"
                            >
                                <div className="w-1.5 h-1.5 bg-current rounded-full animate-bounce [animation-delay:-0.3s]"></div>
                                <div className="w-1.5 h-1.5 bg-current rounded-full animate-bounce [animation-delay:-0.15s]"></div>
                                <div className="w-1.5 h-1.5 bg-current rounded-full animate-bounce"></div>
                            </motion.div>
                        )}
                    </div>
                </motion.div>
            )}
        </AnimatePresence>
    );
};

export default ThinkingTrace;
