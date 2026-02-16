
import { parseTiming } from '../shared/timing';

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
  prerequisites?: string | null;
}

interface CourseModalProps {
  course: Course | null;
  onClose: () => void;
  onCourseClick?: (course: Course) => void;
  isFavorite?: boolean;
  onFavoriteToggle?: (courseId: string) => void;
}

const SchedulePreview: React.FC<{ timing: string | null }> = ({ timing }) => {
  const slot = parseTiming(timing);
  if (!slot) return null;

  const weekDays = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri'];

  return (
    <div className="mt-2 flex gap-1">
      {weekDays.map(day => (
        <div
          key={day}
          className={`text-[9px] font-black w-7 h-7 rounded flex items-center justify-center border transition-all ${slot.days.includes(day)
            ? 'bg-violet-600 border-violet-600 text-white shadow-sm scale-110'
            : 'bg-white dark:bg-zinc-900 border-slate-100 dark:border-zinc-800 text-slate-300 dark:text-zinc-700'
            }`}
          title={slot.days.includes(day) ? `${day}: ${slot.startTime} - ${slot.endTime}` : day}
        >
          {day[0]}
        </div>
      ))}
    </div>
  );
};

const CourseModal: React.FC<CourseModalProps> = ({ course, onClose, isFavorite, onFavoriteToggle }) => {
  if (!course) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/90 backdrop-blur-sm animate-in fade-in duration-200">
      <div
        className="bg-white dark:bg-black w-full max-w-4xl rounded-[40px] shadow-2xl overflow-hidden animate-in zoom-in-95 duration-200 max-h-[90vh] flex flex-col border border-white/10"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="bg-violet-600 p-10 text-white relative shrink-0">
          <button
            onClick={onClose}
            className="absolute top-8 right-8 text-white/60 hover:text-white transition-colors"
          >
            <svg className="w-8 h-8" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M6 18L18 6M6 6l12 12"></path></svg>
          </button>
          <span className="bg-white/20 text-white text-xs font-black px-4 py-1.5 rounded-full uppercase tracking-[0.2em] mb-4 inline-block">
            {course.id}
          </span>
          <h2 className="text-4xl font-black leading-tight tracking-tight">{course.title}</h2>
          <p className="mt-3 text-violet-100 font-bold text-lg uppercase tracking-widest">{course.credits} Credits</p>
        </div>

        <div className="p-10 overflow-y-auto custom-scrollbar flex flex-col md:flex-row gap-12">
          <div className="flex-1">
            <section className="mb-12">
              <h3 className="text-xs font-black text-slate-400 dark:text-zinc-600 uppercase tracking-[0.3em] mb-6">Course Description</h3>
              <p className="text-slate-700 dark:text-zinc-300 text-xl leading-relaxed font-medium">
                {course.description || "No detailed description available."}
              </p>
            </section>

            {course.prerequisites && (
              <section className="mb-12 bg-amber-50 dark:bg-amber-900/10 border border-amber-100 dark:border-amber-900/20 p-8 rounded-[32px]">
                <h3 className="text-[10px] font-black text-amber-600 dark:text-amber-500 uppercase tracking-[0.3em] mb-3 flex items-center gap-3">
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="3" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"></path></svg>
                  Requirements
                </h3>
                <p className="text-amber-900 dark:text-amber-200 font-bold text-lg">
                  {course.prerequisites}
                </p>
              </section>
            )}

            {course.sections && course.sections.length > 0 && (
              <section>
                <h3 className="text-xs font-black text-slate-400 dark:text-zinc-600 uppercase tracking-[0.3em] mb-8">Available Sections</h3>
                <div className="space-y-6">
                  {course.sections.map((section, idx) => (
                    <div key={idx} className="bg-slate-50 dark:bg-zinc-950 border border-slate-100 dark:border-zinc-900 rounded-[24px] p-6 flex flex-col md:flex-row md:items-center justify-between gap-6 hover:border-violet-500/30 transition-colors">
                      <div className="space-y-2">
                        <div className="flex items-center gap-4">
                          <span className="font-mono font-black text-violet-600 dark:text-violet-400 bg-violet-50 dark:bg-violet-500/10 px-3 py-1 rounded-lg text-sm">
                            #{section.section_code}
                          </span>
                          <span className="font-black text-slate-800 dark:text-slate-200 text-lg">
                            {section.timing || "TBA"}
                          </span>
                        </div>
                        <SchedulePreview timing={section.timing} />
                        <p className="text-slate-500 dark:text-zinc-500 font-bold text-sm">
                          {section.instructor || "Staff"} • {section.location || "Online"}
                        </p>
                      </div>
                      <div className="flex gap-3 shrink-0">
                        <span className={`px-4 py-2 rounded-full text-[10px] font-black uppercase tracking-widest ${section.status === 'Open' ? 'bg-green-100 dark:bg-green-500/10 text-green-700 dark:text-green-400' : 'bg-rose-100 dark:bg-rose-500/10 text-rose-700 dark:text-rose-400'
                          }`}>
                          {section.status}
                        </span>
                        <span className="bg-slate-200 dark:bg-zinc-800 text-slate-600 dark:text-zinc-400 px-4 py-2 rounded-full text-[10px] font-black uppercase tracking-widest">
                          {section.type}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </section>
            )}
          </div>

          <aside className="w-full md:w-72 shrink-0 border-t md:border-t-0 md:border-l border-slate-100 dark:border-zinc-900 pt-10 md:pt-0 md:pl-10">
            <h3 className="text-xs font-black text-slate-400 dark:text-zinc-600 uppercase tracking-[0.3em] mb-8">Instructors</h3>

            {(() => {
              // Collect unique instructors with their details
              const instructorMap = new Map();

              (course.sections || []).forEach(section => {
                if (section.instructor && section.instructor !== 'Staff') {
                  if (!instructorMap.has(section.instructor)) {
                    instructorMap.set(section.instructor, section.instructor_details);
                  }
                }
              });

              if (instructorMap.size === 0) {
                return <p className="text-sm text-slate-400 italic">No instructor information available.</p>;
              }

              return (
                <div className="space-y-6">
                  {Array.from(instructorMap.entries()).map(([instructorName, details]) => {
                    const initials = instructorName
                      .split(' ')
                      .map((n: string) => n[0])
                      .join('')
                      .toUpperCase()
                      .slice(0, 2);

                    // Generate a consistent color based on name
                    const colors = [
                      'bg-rose-500', 'bg-orange-500', 'bg-amber-500',
                      'bg-emerald-500', 'bg-teal-500', 'bg-cyan-500',
                      'bg-blue-500', 'bg-indigo-500', 'bg-violet-500',
                      'bg-fuchsia-500', 'bg-pink-500'
                    ];
                    const charCode = instructorName.charCodeAt(0) + instructorName.charCodeAt(instructorName.length - 1);
                    const colorClass = colors[charCode % colors.length];

                    // Check if we have photo details
                    const hasPhoto = details?.photo_url;
                    const photoUrl = hasPhoto ? `http://localhost:8005${details.photo_url}` : undefined;

                    return (
                      <div key={instructorName} className="flex items-center gap-4 group">
                        {hasPhoto ? (
                          <div className="relative w-12 h-12 rounded-full overflow-hidden shadow-md ring-4 ring-white dark:ring-black group-hover:scale-110 transition-transform">
                            <img
                              src={photoUrl}
                              alt={instructorName}
                              className="w-full h-full object-cover"
                              onError={(e) => {
                                // Fallback to initials on error
                                e.currentTarget.style.display = 'none';
                                const fallback = e.currentTarget.nextElementSibling;
                                if (fallback) {
                                  (fallback as HTMLElement).style.display = 'flex';
                                }
                              }}
                            />
                            <div
                              className={`hidden w-full h-full ${colorClass} text-white items-center justify-center font-black text-sm`}
                              style={{ position: 'absolute', top: 0, left: 0 }}
                            >
                              {initials}
                            </div>
                          </div>
                        ) : (
                          <div className={`w-12 h-12 rounded-full ${colorClass} text-white flex items-center justify-center font-black text-sm shadow-md ring-4 ring-white dark:ring-black group-hover:scale-110 transition-transform`}>
                            {initials}
                          </div>
                        )}
                        <div className="flex-1">
                          <p className="font-bold text-slate-700 dark:text-slate-200 text-sm">
                            {instructorName}
                          </p>
                          <p className="text-[10px] font-bold text-slate-400 dark:text-zinc-500 uppercase tracking-wider">
                            {details?.title || 'Faculty'}
                          </p>
                          {details?.research_interests && (
                            <p className="text-[9px] text-slate-400 dark:text-zinc-600 mt-1 line-clamp-2">
                              {details.research_interests}
                            </p>
                          )}
                        </div>
                      </div>
                    );
                  })}
                </div>
              );
            })()}
          </aside>
        </div>

        <div className="p-10 border-t dark:border-zinc-900 bg-slate-50/50 dark:bg-black/50 shrink-0 flex justify-between items-center">
          <button
            onClick={(e) => {
              e.stopPropagation();
              course && onFavoriteToggle?.(course.id);
            }}
            className={`flex items-center gap-4 px-10 py-4 rounded-2xl font-black text-sm uppercase tracking-widest transition-all shadow-xl ${isFavorite ? 'bg-yellow-400 text-yellow-950 shadow-yellow-500/20' : 'bg-white dark:bg-zinc-900 text-slate-400 dark:text-zinc-600 border border-slate-200 dark:border-zinc-800 hover:border-yellow-200 shadow-slate-500/5'}`}
          >
            <svg className="w-6 h-6" fill={isFavorite ? "currentColor" : "none"} stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M11.049 2.927c.3-.921 1.603-.921 1.902 0l1.519 4.674a1 1 0 00.95.69h4.915c.969 0 1.371 1.24.588 1.81l-3.976 2.888a1 1 0 00-.363 1.118l1.518 4.674c.3.922-.755 1.688-1.538 1.118l-3.976-2.888a1 1 0 00-1.176 0l-3.976 2.888c-.783.57-1.838-.197-1.539-1.118l1.518-4.674a1 1 0 00-.363-1.117l-3.976-2.888c-.783-.57-.38-1.81.588-1.81h4.914a1 1 0 00.951-.69l1.519-4.674z"></path></svg>
            {isFavorite ? 'Shortlisted' : 'Shortlist'}
          </button>

          <button
            onClick={onClose}
            className="px-12 py-4 bg-white dark:bg-zinc-900 border border-slate-200 dark:border-zinc-800 text-slate-600 dark:text-zinc-400 font-black rounded-2xl hover:bg-slate-50 dark:hover:bg-zinc-800 transition-all shadow-sm uppercase tracking-widest text-sm"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
};

export default CourseModal;
