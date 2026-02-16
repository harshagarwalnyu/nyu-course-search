
// Mock implementation to avoid downloading models in this environment
// In a real browser, this would use the transformers.js library
// We export the same interface but with no-op logic that just returns the input

import { useState, useEffect, useCallback } from 'react';

// Define the Course interface to match the real hook
interface Course {
    id: string;
    title: string;
    description: string;
    relevance_score?: number;
}

export const useLocalReranker = () => {
    // Mock state
    const [isLoading, setIsLoading] = useState(true);
    const [status, setStatus] = useState<string>('Loading Privacy Engine...');

    // Mock effect to simulate loading
    useEffect(() => {
        const timer = setTimeout(() => {
            setIsLoading(false);
            setStatus('Privacy Engine Ready (Mock Mode)');
        }, 1000);
        return () => clearTimeout(timer);
    }, []);

    // Mock rerank function
    const rerankCourses = useCallback(async (query: string, courses: Course[], userInterests: string = "machine learning data science"): Promise<Course[]> => {
        setStatus(`Reranking ${courses.length} candidates locally...`);

        // Simulate processing delay
        await new Promise(resolve => setTimeout(resolve, 800));

        // Simple mock scoring based on string overlap to show some effect
        const scored = courses.map((course) => {
            const text = (course.title + " " + course.description).toLowerCase();
            const q = query.toLowerCase();
            const interests = userInterests.toLowerCase().split(" ");

            let score = 0;
            if (text.includes(q)) score += 0.5;
            interests.forEach(i => {
                if (text.includes(i)) score += 0.1;
            });

            // Add some randomness to simulate AI nuance
            score += Math.random() * 0.1;

            return { ...course, relevance_score: score };
        });

        const sorted = scored.sort((a, b) => (b.relevance_score || 0) - (a.relevance_score || 0));

        setStatus('Privacy Engine Ready (Mock Mode)');
        return sorted;
    }, [setStatus]);

    return { rerankCourses, isLoading, status };
};
