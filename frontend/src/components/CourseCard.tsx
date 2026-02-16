import React from 'react';

interface Section {
  section_code: string;
  semester: string;
  timing: string | null;
  instructor: string | null;
  location: string | null;
  status: string | null;
  type: string | null;
}

interface Course {
  id: string;
  title: string;
  description: string;
  credits: number;
  sections: Section[];
}

interface CourseCardProps {
  course: Course;
  onClick: (course: Course) => void;
  isFavorite?: boolean;
  onFavoriteToggle?: (courseId: string) => void;
}

const CourseCard: React.FC<CourseCardProps> = ({ course, onClick, isFavorite, onFavoriteToggle }) => {
  return (
    <div
      onClick={() => onClick(course)}
      className="bg-white dark:bg-black border border-gray-100 dark:border-zinc-900 rounded-[32px] shadow-sm hover:shadow-2xl dark:hover:shadow-violet-500/10 hover:-translate-y-2 transition-all p-8 flex flex-col cursor-pointer group relative overflow-hidden"
    >
      <div className="flex justify-between items-start mb-6">
        <span className="bg-slate-100 dark:bg-zinc-900 text-slate-600 dark:text-zinc-400 text-xs font-black px-4 py-2 rounded-full uppercase tracking-widest group-hover:bg-violet-600 group-hover:text-white transition-colors">
          {course.id}
        </span>
        <div className="flex items-center gap-3">
          <span className="text-slate-400 dark:text-zinc-600 text-xs font-bold uppercase tracking-tighter">{course.credits} Units</span>
          {onFavoriteToggle && (
            <button
              onClick={(e) => {
                e.stopPropagation();
                onFavoriteToggle(course.id);
              }}
              className={`p-2 rounded-full transition-all ${isFavorite ? 'bg-yellow-50 dark:bg-yellow-500/10 text-yellow-500' : 'bg-slate-50 dark:bg-zinc-900 text-slate-300 dark:text-zinc-700 hover:text-yellow-500'}`}
            >
              <svg className="w-5 h-5" fill={isFavorite ? "currentColor" : "none"} stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M11.049 2.927c.3-.921 1.603-.921 1.902 0l1.519 4.674a1 1 0 00.95.69h4.915c.969 0 1.371 1.24.588 1.81l-3.976 2.888a1 1 0 00-.363 1.118l1.518 4.674c.3.922-.755 1.688-1.538 1.118l-3.976-2.888a1 1 0 00-1.176 0l-3.976 2.888c-.783.57-1.838-.197-1.539-1.118l1.518-4.674a1 1 0 00-.363-1.117l-3.976-2.888c-.783-.57-.38-1.81.588-1.81h4.914a1 1 0 00.951-.69l1.519-4.674z"></path></svg>
            </button>
          )}
        </div>
      </div>
      <h2 className="text-2xl font-black text-slate-900 dark:text-white mb-4 leading-tight group-hover:text-violet-600 dark:group-hover:text-violet-400 transition-colors">
        {course.title}
      </h2>
      <p className="text-slate-500 dark:text-zinc-500 text-sm leading-relaxed line-clamp-4 flex-grow font-medium">
        {course.description}
      </p>
      <div className="mt-8 pt-6 border-t border-slate-50 dark:border-zinc-900 flex justify-end">
        <span className="text-violet-600 dark:text-violet-400 font-black text-sm group-hover:translate-x-2 transition-transform uppercase tracking-widest">
          Explore Course →
        </span>
      </div>
    </div>
  );
};

export default CourseCard;
