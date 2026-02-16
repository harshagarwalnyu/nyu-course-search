export interface TimeSlot {
  days: string[];
  startTime: string;
  endTime: string;
}

export function parseTiming(timing: string | null): TimeSlot | null {
  if (!timing || timing === 'TBA') return null;

  // Pattern: [Days] [StartTime]-[EndTime]
  // e.g., "TR 11:10a-1:15p" or "MWF 9:00am-10:00am"
  const regex = /([MTWRF]+)\s+(\d{1,2}(?::\d{2})?[ap]?m?)-(\d{1,2}(?::\d{2})?[ap]?m?)/i;
  const match = timing.match(regex);

  if (match) {
    const dayStr = match[1].toUpperCase();
    const days = [];
    if (dayStr.includes('M')) days.push('Mon');
    if (dayStr.includes('T')) days.push('Tue');
    if (dayStr.includes('W')) days.push('Wed');
    if (dayStr.includes('R')) days.push('Thu');
    if (dayStr.includes('F')) days.push('Fri');

    return {
      days,
      startTime: match[2],
      endTime: match[3]
    };
  }

  return null;
}
