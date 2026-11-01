/**
 * Date and Time Formatting Utilities
 * Ensures backend UTC timestamps are parsed as UTC and rendered in the user's local timezone (EC-50).
 */

export function formatLocalDate(dateStr: string | null | undefined): string {
  if (!dateStr) return '';
  let cleanStr = dateStr.trim();
  if (!cleanStr.endsWith('Z') && !cleanStr.includes('+') && !/[+-]\d{2}:\d{2}$/.test(cleanStr)) {
    cleanStr = cleanStr.replace(' ', 'T') + 'Z';
  }
  const d = new Date(cleanStr);
  return isNaN(d.getTime())
    ? dateStr
    : d.toLocaleString([], { dateStyle: 'short', timeStyle: 'short' });
}

export function formatLocalTime(dateStr: string | null | undefined): string {
  if (!dateStr) return '';
  let cleanStr = dateStr.trim();
  if (!cleanStr.endsWith('Z') && !cleanStr.includes('+') && !/[+-]\d{2}:\d{2}$/.test(cleanStr)) {
    cleanStr = cleanStr.replace(' ', 'T') + 'Z';
  }
  const d = new Date(cleanStr);
  return isNaN(d.getTime())
    ? dateStr
    : d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}
