import { useState, useEffect, useCallback } from 'react'
import { Sun, Moon } from 'lucide-react'
import CourseCard from './CourseCard'
import CourseModal from './CourseModal'
import ModelStatusBanner from './ModelStatusBanner'
import ThinkingTrace from './ThinkingTrace'

interface Section {
    section_code: string;
    semester: string;
    timing: string | null;
    instructor: string | null;
    instructor_details?: InstructorDetails;
    location: string | null;
    status: string | null;
    type: string | null;
}

interface InstructorDetails {
    id: number;
    name: string;
    title?: string;
    photo_url?: string;
    profile_url?: string;
    research_interests?: string;
}

interface Course {
    id: string;
    title: string;
    description: string;
    credits: number;
    sections: Section[];
}

interface FilterOptions {
    semesters: string[];
    levels: string[];
    schools: string[];
    subjects: Record<string, string[]>;
    all_subject_groups: string[];
}

interface ModelStatus {
    current_model: "lightweight" | "full";
    qwen3_available: boolean;
    qwen3_ready: boolean;
    model_info: Record<string, unknown>;
}

interface DashboardProps {
    user: { email: string };
    token: string;
    onLogout: () => void;
    darkMode: boolean;
    setDarkMode: (value: boolean) => void;
}

export default function Dashboard({ user, token, onLogout, darkMode, setDarkMode }: DashboardProps) {
    const [courses, setCourses] = useState<Course[]>([]);
    const [searchTerm, setSearchTerm] = useState('');
    const [isSemantic, setIsSemantic] = useState(false);
    const [page, setPage] = useState(1);
    const limit = 100;

    // Advanced Filters (State)
    const [selectedSemester, setSelectedSemester] = useState<string>(localStorage.getItem('filter_semester') || '');
    const [selectedSchools, setSelectedSchools] = useState<string[]>(JSON.parse(localStorage.getItem('filter_schools') || '[]'));
    const [selectedSubjects, setSelectedSubjects] = useState<string[]>(JSON.parse(localStorage.getItem('filter_subjects') || '[]'));
    const [selectedLevel, setSelectedLevel] = useState<string>(localStorage.getItem('filter_level') || '');

    const [isFiltersPanelOpen, setIsFiltersPanelOpen] = useState(false);
    const [isPinned, setIsPinned] = useState(false);

    // Dynamic Options
    const [options, setOptions] = useState<FilterOptions>({
        semesters: [],
        levels: [],
        schools: [],
        subjects: {},
        all_subject_groups: []
    });

    // UI State
    const [selectedCourse, setSelectedCourse] = useState<Course | null>(null);
    const [loading, setLoading] = useState(false);

    const [favorites, setFavorites] = useState<string[]>(JSON.parse(localStorage.getItem('favorites') || '[]'));
    const [showOnlyFavorites, setShowOnlyFavorites] = useState(false);

    // Thinking Trace
    const [isThinking, setIsThinking] = useState(false);
    const [thinkingSteps, setThinkingSteps] = useState<string[]>([]);
    const [thinkingComplete, setThinkingComplete] = useState(false);

    // Model Status
    const [modelStatus] = useState<ModelStatus>({
        current_model: "lightweight",
        qwen3_available: false,
        qwen3_ready: false,
        model_info: {}
    });

    useEffect(() => {
        localStorage.setItem('favorites', JSON.stringify(favorites));
    }, [favorites]);

    const toggleFavorite = (courseId: string) => {
        if (favorites.includes(courseId)) {
            setFavorites(favorites.filter(id => id !== courseId));
        } else {
            setFavorites([...favorites, courseId]);
        }
    };

    // Fetch Options dynamically based on filters
    useEffect(() => {
        const params = new URLSearchParams();
        if (selectedSemester) params.append('semester', selectedSemester);
        if (selectedLevel) params.append('level', selectedLevel);
        selectedSchools.forEach(s => params.append('school', s));

        fetch(`http://localhost:8005/options?${params.toString()}`, {
            headers: { 'Authorization': `Bearer ${token}` }
        })
            .then(res => res.json())
            .then((data: FilterOptions) => {
                const isInitialLoad = !selectedSemester;
                setOptions(prevOptions => ({
                    ...data,
                    semesters: isInitialLoad ? data.semesters : (prevOptions.semesters.length ? prevOptions.semesters : data.semesters)
                }));

                if (isInitialLoad && data.semesters.length > 0) {
                    setSelectedSemester(data.semesters[0]);
                }
            })
            .catch(console.error);
    }, [selectedSemester, selectedSchools, selectedLevel]);

    const fetchCourses = useCallback(async (
        term: string,
        semester: string,
        semantic: boolean,
        onlyFavorites: boolean,
        level: string,
        schools: string[],

        subjects: string[],
        pageNum: number
    ) => {
        setLoading(true);
        setIsThinking(false);
        setThinkingSteps([]);
        setThinkingComplete(false);

        try {
            const params = new URLSearchParams();
            if (term) params.append('query', term);
            if (semester) params.append('semester', semester);
            if (level) params.append('level', level);
            schools.forEach(s => params.append('school', s));

            subjects.forEach(s => params.append('subject', s));
            params.append('page', pageNum.toString());
            params.append('limit', limit.toString());

            if (semantic && term) {
                params.append('use_semantic', 'true');
                setIsThinking(true);
                params.append('token', token);
                const eventSource = new EventSource(`http://localhost:8005/courses/stream?${params.toString()}`);

                eventSource.onmessage = (event) => {
                    const data = JSON.parse(event.data);
                    if (data.type === 'thought') {
                        setThinkingSteps(prev => [...prev, data.content]);
                    } else if (data.type === 'result') {
                        setCourses(data.content);
                        setThinkingComplete(true);
                        eventSource.close();
                        setLoading(false);
                    } else if (data.type === 'error') {
                        console.error(data.content);
                        eventSource.close();
                        setLoading(false);
                    }
                };

                eventSource.onerror = () => {
                    eventSource.close();
                    setLoading(false);
                };
            } else {
                const res = await fetch(`http://localhost:8005/courses?${params.toString()}`, {
                    headers: { 'Authorization': `Bearer ${token}` }
                });
                const data = await res.json();

                let filteredCourses = data;
                if (onlyFavorites) {
                    filteredCourses = data.filter((c: Course) => favorites.includes(c.id));
                }
                setCourses(filteredCourses);
                setLoading(false);
            }
        } catch (error) {
            console.error('Failed to fetch courses:', error);
            setLoading(false);
        }
    }, [favorites]);

    useEffect(() => {
        const delayDebounceFn = setTimeout(() => {
            fetchCourses(searchTerm, selectedSemester, isSemantic, showOnlyFavorites, selectedLevel, selectedSchools, selectedSubjects, page);
        }, 500);

        return () => clearTimeout(delayDebounceFn);
    }, [searchTerm, selectedSemester, isSemantic, showOnlyFavorites, selectedLevel, selectedSchools, selectedSubjects, page, fetchCourses]);

    const resetFilters = () => {
        setSelectedLevel('');
        setSelectedSchools([]);
        setSelectedSubjects([]);
        setSelectedSemester('');
        setSearchTerm('');
        setPage(1);
    };

    const toggleSchool = (school: string) => {
        if (selectedSchools.includes(school)) {
            setSelectedSchools(selectedSchools.filter(s => s !== school));
        } else {
            setSelectedSchools([...selectedSchools, school]);
        }
        setPage(1);
    };

    const toggleSubject = (subject: string) => {
        if (selectedSubjects.includes(subject)) {
            setSelectedSubjects(selectedSubjects.filter(s => s !== subject));
        } else {
            setSelectedSubjects([...selectedSubjects, subject]);
        }
        setPage(1);
    };

    const toggleSubjectGroup = (prefixes: string[]) => {
        const allSelected = prefixes.every(p => selectedSubjects.includes(p));
        if (allSelected) {
            setSelectedSubjects(selectedSubjects.filter(p => !prefixes.includes(p)));
        } else {
            setSelectedSubjects(Array.from(new Set([...selectedSubjects, ...prefixes])));
        }
        setPage(1);
    };

    return (
        <div className="w-full p-6 lg:p-10">
            <header className="mb-12 flex flex-col lg:flex-row lg:items-center justify-between gap-8 border-b border-slate-200 dark:border-zinc-900 pb-10">
                <div className="animate-in slide-in-from-left duration-500">
                    <h1 className="text-6xl font-black text-violet-950 dark:text-white tracking-tighter">
                        NYU <span className="text-transparent bg-clip-text bg-gradient-to-r from-violet-600 to-purple-600">Navigator</span>
                    </h1>
                    <p className="text-xl text-slate-400 dark:text-zinc-600 font-bold mt-2 uppercase tracking-widest text-sm">Every course. Every school. One search.</p>
                </div>

                <div className="flex flex-wrap items-center gap-4">
                    <button
                        onClick={() => setDarkMode(!darkMode)}
                        className="p-4 rounded-2xl bg-white dark:bg-zinc-950 border-2 border-slate-100 dark:border-zinc-900 text-slate-600 dark:text-slate-400 hover:border-violet-500 dark:hover:border-violet-500 transition-all shadow-xl shadow-violet-500/5"
                    >
                        {darkMode ? <Sun className="w-6 h-6" /> : <Moon className="w-6 h-6" />}
                    </button>

                    <div className="flex items-center gap-4 bg-white dark:bg-zinc-950 p-2 pr-6 rounded-full shadow-xl shadow-violet-500/5 border border-slate-100 dark:border-zinc-900">
                        <div className="w-10 h-10 bg-violet-600 rounded-full flex items-center justify-center text-white font-black">
                            {user.email[0].toUpperCase()}
                        </div>
                        <div className="flex flex-col">
                            <span className="text-[10px] font-black text-slate-400 uppercase tracking-widest">Signed In</span>
                            <span className="text-sm font-bold text-slate-700 dark:text-slate-300">{user.email}</span>
                        </div>
                        <button
                            onClick={onLogout}
                            className="ml-4 p-2 text-slate-300 dark:text-zinc-700 hover:text-red-500 transition-colors"
                        >
                            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1"></path></svg>
                        </button>
                    </div>
                </div>
            </header>

            <main className="flex flex-col lg:flex-row gap-12 relative">
                {!isFiltersPanelOpen && !isPinned && (
                    <div
                        className="fixed left-0 top-0 bottom-0 w-8 z-30 hidden lg:block"
                        onMouseEnter={() => setIsFiltersPanelOpen(true)}
                    />
                )}

                <button
                    onMouseEnter={() => setIsFiltersPanelOpen(true)}
                    onClick={() => {
                        const nextState = !isPinned;
                        setIsPinned(nextState);
                        setIsFiltersPanelOpen(nextState);
                    }}
                    className={`fixed z-40 bg-white dark:bg-zinc-900 border border-slate-200 dark:border-zinc-800 text-slate-400 dark:text-zinc-600 p-3 rounded-xl shadow-2xl hover:text-violet-500 transition-all focus:outline-none hidden lg:flex items-center justify-center top-1/2 -translate-y-1/2 ${isFiltersPanelOpen ? 'left-[calc(20rem+1.5rem)]' : 'left-6'}`}
                    title={isPinned ? "Unpin Sidebar" : "Pin Sidebar"}
                >
                    {isPinned ? (
                        <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M11 19l-7-7 7-7m8 14l-7-7 7-7"></path></svg>
                    ) : (
                        <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 5l7 7-7 7M5 5l7 7-7 7"></path></svg>
                    )}
                </button>

                <aside
                    onMouseLeave={() => {
                        if (!isPinned) setIsFiltersPanelOpen(false);
                    }}
                    className={`transition-all duration-500 ease-in-out origin-left ${isFiltersPanelOpen ? 'lg:w-80 opacity-100' : 'lg:w-0 opacity-0 lg:overflow-hidden'}`}
                >
                    <div className="bg-white dark:bg-black p-8 rounded-[32px] shadow-xl shadow-violet-500/5 border border-slate-100 dark:border-zinc-900 space-y-8 sticky top-10 max-h-[calc(100vh-10rem)] overflow-y-auto custom-scrollbar">
                        <div className="flex items-center justify-between">
                            <h2 className="text-xl font-black text-violet-950 dark:text-white">Catalog Filters</h2>
                            <button
                                onClick={resetFilters}
                                className="text-xs font-black text-violet-600 dark:text-violet-400 uppercase tracking-widest hover:text-indigo-800 transition-colors"
                            >
                                Reset
                            </button>
                        </div>

                        {/* Semester Filter */}
                        <div className="space-y-4">
                            <span className="text-xs font-black text-slate-400 dark:text-zinc-700 uppercase tracking-widest">Semester</span>
                            <select
                                value={selectedSemester}
                                onChange={(e) => {
                                    setSelectedSemester(e.target.value);
                                    setSelectedSchools([]);
                                    setSelectedSubjects([]);
                                    setSelectedLevel('');
                                    setPage(1);
                                }}
                                className="w-full p-4 bg-slate-50 dark:bg-zinc-950 dark:text-white border-none rounded-2xl font-bold text-sm outline-none focus:ring-4 focus:ring-violet-500/20 appearance-none"
                            >
                                <option value="">All Semesters</option>
                                {options.semesters.map(s => <option key={s} value={s}>{s}</option>)}
                            </select>
                        </div>

                        {/* Level Filter */}
                        <div className="space-y-4">
                            <span className="text-xs font-black text-slate-400 dark:text-zinc-700 uppercase tracking-widest">Academic Level</span>
                            <div className="flex flex-col gap-2">
                                {[
                                    { label: 'Undergraduate', val: 'undergraduate' },
                                    { label: 'Graduate', val: 'graduate' },
                                    { label: 'PhD/Doctoral', val: 'phd_doctoral' },
                                    { label: 'Other Graduate/Professional', val: 'other_graduate_professional' }
                                ].map(level => {
                                    const isDisabled = !options.levels.includes(level.val) && selectedLevel !== level.val;
                                    return (
                                        <button
                                            key={level.val}
                                            disabled={isDisabled && options.levels.length > 0}
                                            onClick={() => {
                                                setSelectedLevel(selectedLevel === level.val ? '' : level.val);
                                                setPage(1);
                                            }}
                                            className={`w-full text-left px-4 py-3 rounded-2xl font-bold text-sm transition-all ${selectedLevel === level.val ? 'bg-violet-600 text-white shadow-lg shadow-violet-500/30' : 'bg-slate-50 dark:bg-zinc-950 text-slate-600 dark:text-zinc-500 hover:bg-slate-100 dark:hover:bg-zinc-900'} ${isDisabled ? 'opacity-20 cursor-not-allowed' : ''}`}
                                        >
                                            {level.label}
                                        </button>
                                    );
                                })}
                            </div>
                        </div>

                        {/* School Filter - Multi-select */}
                        <div className="space-y-4">
                            <span className="text-xs font-black text-slate-400 dark:text-zinc-700 uppercase tracking-widest">Schools ({selectedSchools.length})</span>
                            <div className="bg-slate-50 dark:bg-zinc-950 rounded-2xl p-4 max-h-48 overflow-y-auto space-y-2 custom-scrollbar border border-transparent dark:border-zinc-900">
                                {options.schools.map(s => (
                                    <label key={s} className="flex items-center gap-3 cursor-pointer group">
                                        <input
                                            type="checkbox"
                                            checked={selectedSchools.includes(s)}
                                            onChange={() => toggleSchool(s)}
                                            className="w-5 h-5 rounded-md border-slate-200 dark:border-zinc-800 bg-white dark:bg-black text-violet-600 focus:ring-violet-500"
                                        />
                                        <span className={`text-[11px] font-bold transition-colors ${selectedSchools.includes(s) ? 'text-violet-600 dark:text-violet-400' : 'text-slate-600 dark:text-zinc-500 group-hover:text-violet-400'}`}>{s}</span>
                                    </label>
                                ))}
                            </div>
                        </div>

                        {/* Subject Grouped Filter */}
                        <div className="space-y-4">
                            <span className="text-xs font-black text-slate-400 dark:text-zinc-700 uppercase tracking-widest">Subject Areas</span>
                            <div className="space-y-4">
                                {options.all_subject_groups && options.all_subject_groups.map((group) => {
                                    const availablePrefixes = options.subjects[group] || [];
                                    const isAvailable = availablePrefixes.length > 0;
                                    const allSelected = isAvailable && availablePrefixes.every(p => selectedSubjects.includes(p));
                                    const someSelected = isAvailable && availablePrefixes.some(p => selectedSubjects.includes(p));

                                    return (
                                        <div key={group} className={`space-y-2 transition-opacity duration-300 ${isAvailable ? 'opacity-100' : 'opacity-40 grayscale pointer-events-none'}`}>
                                            <button
                                                onClick={() => isAvailable && toggleSubjectGroup(availablePrefixes)}
                                                disabled={!isAvailable}
                                                className={`w-full flex items-center justify-between p-3 rounded-xl transition-all ${allSelected ? 'bg-violet-600 text-white' : someSelected ? 'bg-violet-500/10 text-violet-600' : 'bg-slate-50 dark:bg-zinc-950 text-slate-500 dark:text-zinc-500 hover:bg-slate-100 dark:hover:bg-zinc-900 border border-transparent dark:border-zinc-900'}`}
                                            >
                                                <span className="text-[10px] font-black uppercase tracking-tight text-left">{group}</span>
                                                {isAvailable && <span className="text-[9px] font-black opacity-50">{availablePrefixes.length}</span>}
                                            </button>

                                            {isAvailable && (
                                                <div className="grid grid-cols-2 gap-1 px-1">
                                                    {availablePrefixes.map(p => (
                                                        <label key={p} className="flex items-center gap-2 cursor-pointer group">
                                                            <input
                                                                type="checkbox"
                                                                checked={selectedSubjects.includes(p)}
                                                                onChange={() => toggleSubject(p)}
                                                                className="w-3 h-3 rounded border-slate-200 dark:border-zinc-800 bg-white dark:bg-black text-violet-600 focus:ring-violet-500"
                                                            />
                                                            <span className={`text-[9px] font-bold transition-colors ${selectedSubjects.includes(p) ? 'text-violet-600 dark:text-violet-400' : 'text-slate-400 dark:text-zinc-600 group-hover:text-violet-400'}`}>{p}</span>
                                                        </label>
                                                    ))}
                                                </div>
                                            )}
                                        </div>
                                    );
                                })}
                            </div>
                        </div>
                    </div>
                </aside>

                <div className={`transition-all duration-500 ease-in-out ${isFiltersPanelOpen ? 'lg:flex-1' : 'lg:w-full'}`}>
                    <div className="mb-12 space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-700 delay-100">
                        <div className="flex flex-col md:flex-row gap-4 items-center">
                            <div className="flex-1 w-full relative group">
                                <input
                                    type="text"
                                    placeholder={isSemantic ? "Describe your interests (e.g. 'machine learning and ethics')..." : "Search 17,000+ courses by ID, Title, or Topic..."}
                                    value={searchTerm}
                                    onChange={(e) => {
                                        setSearchTerm(e.target.value);
                                        setPage(1);
                                    }}
                                    className="w-full p-6 pl-16 text-xl bg-white dark:bg-black text-slate-900 dark:text-white border-2 border-slate-100 dark:border-zinc-900 rounded-[32px] shadow-xl shadow-violet-500/5 focus:border-violet-500 focus:ring-8 focus:ring-violet-500/10 transition-all outline-none font-bold"
                                />
                                <svg className="absolute left-6 top-1/2 -translate-y-1/2 h-8 w-8 text-slate-200 dark:text-zinc-800 group-focus-within:text-violet-500 transition-colors" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"></path></svg>
                            </div>

                            <div className="flex gap-2 p-2 bg-white rounded-3xl shadow-lg border border-slate-100 dark:border-zinc-900 dark:bg-black">
                                <button
                                    onClick={() => { setIsSemantic(false); setPage(1); }}
                                    className={`px-6 py-3 rounded-2xl font-black text-sm uppercase tracking-widest transition-all ${!isSemantic ? 'bg-violet-600 text-white shadow-lg shadow-violet-500/30' : 'text-slate-400 dark:text-zinc-600 hover:bg-slate-50 dark:hover:bg-zinc-950'}`}
                                >
                                    Keyword
                                </button>
                                <button
                                    onClick={() => { setIsSemantic(true); setPage(1); }}
                                    className={`px-6 py-3 rounded-2xl font-black text-sm uppercase tracking-widest transition-all ${isSemantic ? 'bg-violet-600 text-white shadow-lg shadow-violet-500/30' : 'text-slate-400 dark:text-zinc-600 hover:bg-slate-50 dark:hover:bg-zinc-950'}`}
                                >
                                    AI Semantic
                                </button>
                            </div>
                        </div>

                        <div className="flex flex-col lg:flex-row justify-between items-center gap-6">
                            <div className="flex items-center gap-3">
                                <span className="text-sm font-black text-violet-900 dark:text-violet-400 bg-violet-50 dark:bg-violet-500/10 px-4 py-2 rounded-full">
                                    {courses.length >= 100 ? 'Showing 100+ Results' : `${courses.length} Courses Found`}
                                </span>
                                {searchTerm && (
                                    <span className="text-sm font-bold text-slate-400 dark:text-zinc-600 italic">
                                        Results for "{searchTerm}"
                                    </span>
                                )}
                            </div>

                            <div className="flex items-center gap-4">
                                <button
                                    onClick={() => { setShowOnlyFavorites(!showOnlyFavorites); setPage(1); }}
                                    className={`flex items-center gap-3 px-6 py-3 rounded-full font-black text-sm uppercase tracking-widest transition-all ${showOnlyFavorites ? 'bg-yellow-400 text-yellow-950 shadow-lg shadow-yellow-500/30' : 'bg-white dark:bg-black text-slate-400 dark:text-zinc-600 border border-slate-100 dark:border-zinc-900 hover:border-yellow-200'}`}
                                >
                                    <svg className="w-5 h-5" fill={showOnlyFavorites ? "currentColor" : "none"} stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M11.049 2.927c.3-.921 1.603-.921 1.902 0l1.519 4.674a1 1 0 00.95.69h4.915c.969 0 1.371 1.24.588 1.81l-3.976 2.888a1 1 0 00-.363 1.118l1.518 4.674c.3.922-.755 1.688-1.538 1.118l-3.976-2.888a1 1 0 00-1.176 0l-3.976 2.888c-.783.57-1.838-.197-1.539-1.118l1.518-4.674a1 1 0 00-.363-1.117l-3.976-2.888c-.783-.57-.38-1.81.588-1.81h4.914a1 1 0 00.951-.69l1.519-4.674z"></path></svg>
                                    {showOnlyFavorites ? 'Showing Favorites' : 'Shortlist'}
                                </button>
                            </div>
                        </div>
                    </div>

                    <ThinkingTrace
                        isVisible={isThinking}
                        steps={thinkingSteps}
                        isComplete={thinkingComplete}
                    />

                    {loading && !isThinking ? (
                        <div className="flex flex-col items-center justify-center py-32 space-y-6">
                            <div className="w-16 h-16 border-[6px] border-violet-100 dark:border-zinc-900 border-t-violet-600 rounded-full animate-spin"></div>
                            <div className="text-center">
                                <p className="text-slate-900 dark:text-white font-black tracking-[0.2em] uppercase text-sm">Querying NYU Catalog</p>
                                <p className="text-slate-400 dark:text-zinc-600 font-medium mt-1">Sifting through 17,000+ courses...</p>
                            </div>
                        </div>
                    ) : (
                        <div className="grid gap-10 md:grid-cols-1 xl:grid-cols-2 2xl:grid-cols-3 3xl:grid-cols-4 animate-in fade-in duration-1000 delay-200">
                            {courses.length === 0 ? (
                                <div className="col-span-full py-32 text-center bg-white dark:bg-black rounded-[48px] border-4 border-dashed border-slate-100 dark:border-zinc-900">
                                    <div className="bg-slate-50 dark:bg-zinc-950 w-24 h-24 rounded-full flex items-center justify-center mx-auto mb-8">
                                        <svg className="w-12 h-12 text-slate-300 dark:text-zinc-800" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9.172 9.172a4 4 0 015.656 0M9 10h.01M15 10h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path></svg>
                                    </div>
                                    <h3 className="text-3xl font-black text-slate-900 dark:text-white mb-2">No Courses Found</h3>
                                    <p className="text-xl font-bold text-slate-400 dark:text-zinc-600">Try adjusting your filters or search term.</p>
                                    <button
                                        onClick={resetFilters}
                                        className="mt-8 bg-slate-100 dark:bg-zinc-900 text-slate-600 dark:text-zinc-400 font-black px-8 py-4 rounded-2xl hover:bg-violet-600 hover:text-white transition-all uppercase tracking-widest text-sm"
                                    >
                                        Clear All Filters
                                    </button>
                                </div>
                            ) : (
                                courses.map((course) => (
                                    <CourseCard
                                        key={course.id}
                                        course={course}
                                        onClick={(c) => setSelectedCourse(c)}
                                        isFavorite={favorites.includes(course.id)}
                                        onFavoriteToggle={toggleFavorite}
                                    />
                                ))
                            )}
                        </div>
                    )}

                    {/* Pagination Controls */}
                    {courses.length > 0 && (
                        <div className="flex justify-center items-center gap-4 mt-12 pb-20">
                            <button
                                onClick={() => {
                                    setPage(p => Math.max(1, p - 1));
                                    window.scrollTo({ top: 0, behavior: 'smooth' });
                                }}
                                disabled={page === 1}
                                className={`px-6 py-3 rounded-2xl font-black text-sm uppercase tracking-widest transition-all ${page === 1 ? 'bg-slate-100 dark:bg-zinc-900 text-slate-300 dark:text-zinc-700 cursor-not-allowed' : 'bg-white dark:bg-black text-slate-600 dark:text-zinc-400 border border-slate-100 dark:border-zinc-900 hover:border-violet-500 dark:hover:border-violet-500 hover:text-violet-600 dark:hover:text-violet-400'}`}
                            >
                                Previous
                            </button>
                            <span className="text-sm font-black text-slate-400 dark:text-zinc-600">
                                Page {page}
                            </span>
                            <button
                                onClick={() => {
                                    setPage(p => p + 1);
                                    window.scrollTo({ top: 0, behavior: 'smooth' });
                                }}
                                disabled={courses.length < limit}
                                className={`px-6 py-3 rounded-2xl font-black text-sm uppercase tracking-widest transition-all ${courses.length < limit ? 'bg-slate-100 dark:bg-zinc-900 text-slate-300 dark:text-zinc-700 cursor-not-allowed' : 'bg-white dark:bg-black text-slate-600 dark:text-zinc-400 border border-slate-100 dark:border-zinc-900 hover:border-violet-500 dark:hover:border-violet-500 hover:text-violet-600 dark:hover:text-violet-400'}`}
                            >
                                Next
                            </button>
                        </div>
                    )}
                </div>
            </main>

            <footer className="mt-32 py-20 border-t border-slate-200 dark:border-zinc-900 text-center">
                <div className="flex flex-col items-center gap-6">
                    <div className="flex items-center gap-3">
                        <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
                        <span className="text-xs font-black text-slate-400 dark:text-zinc-600 uppercase tracking-[0.3em]">System Operational</span>
                    </div>
                    <p className="text-slate-400 dark:text-zinc-600 font-black tracking-[0.5em] text-xs">
                        ENGINEERED BY <span className="text-violet-900 dark:text-violet-400">THE APEX ARCHITECT</span>
                    </p>
                    <div className="flex justify-center gap-8 text-slate-400 dark:text-zinc-600 font-bold text-sm">
                        <span>V2.4.0-STABLE</span>
                        <span>•</span>
                        <span>OLED DARK MODE</span>
                        <span>•</span>
                        <span>OPEN-SOURCE</span>
                    </div>
                </div>
            </footer>

            <CourseModal
                course={selectedCourse}
                onClose={() => setSelectedCourse(null)}
                onCourseClick={(c) => setSelectedCourse(c)}
                isFavorite={selectedCourse ? favorites.includes(selectedCourse.id) : false}
                onFavoriteToggle={toggleFavorite}
            />

            <ModelStatusBanner status={modelStatus} />
        </div >
    )
}
