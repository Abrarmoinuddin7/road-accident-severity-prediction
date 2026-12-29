import type { PilotBounds } from '../types/api';

/** Locked OD-08 Greater Hyderabad pilot rectangle (initial pilot only, NOT complete metro/ORR). */
export const PILOT_BOUNDS: PilotBounds = {
  min_latitude: 17.18,
  max_latitude: 17.62,
  min_longitude: 78.22,
  max_longitude: 78.68,
};

export const HYDERABAD_CENTER: [number, number] = [17.4065, 78.4772];

export const HOSPITAL_DISCLAIMER =
  'Hospital metadata is static and curated. It does NOT reflect live bed, ICU, doctor, or ambulance availability. Distances are approximate straight-line (Haversine) distances. In a real emergency, call 108 or 112.';

export const MODEL_DISCLAIMER =
  'Severity predictions are produced by an academic prototype trained on Great Britain police-reported personal-injury collision data (UK DfT STATS19 2022, OGL v3.0) and are NOT validated for India or Hyderabad.';

export function isWithinPilotBounds(lat: number, lng: number): boolean {
  return (
    lat >= PILOT_BOUNDS.min_latitude &&
    lat <= PILOT_BOUNDS.max_latitude &&
    lng >= PILOT_BOUNDS.min_longitude &&
    lng <= PILOT_BOUNDS.max_longitude
  );
}

/** Derive STATS19 month (1..12), day_of_week (1=Sun..7=Sat), and is_weekend (0/1) from YYYY-MM-DD. */
export function deriveDateFeatures(isoDate: string): {
  month: number;
  day_of_week: number;
  is_weekend: 0 | 1;
} | null {
  const parts = isoDate.split('-').map(Number);
  if (parts.length !== 3 || parts.some((n) => !Number.isFinite(n))) {
    return null;
  }
  const [y, m, d] = parts;
  const dt = new Date(Date.UTC(y, m - 1, d));
  if (dt.getUTCFullYear() !== y || dt.getUTCMonth() !== m - 1 || dt.getUTCDate() !== d) {
    return null;
  }
  // JS getUTCDay(): 0=Sun..6=Sat -> STATS19: 1=Sun..7=Sat
  const jsDay = dt.getUTCDay();
  const stats19Day = jsDay + 1;
  return {
    month: m,
    day_of_week: stats19Day,
    is_weekend: jsDay === 0 || jsDay === 6 ? 1 : 0,
  };
}

export function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return '—';
  const dt = new Date(iso);
  if (Number.isNaN(dt.getTime())) return iso;
  return dt.toLocaleString('en-IN', {
    dateStyle: 'medium',
    timeStyle: 'short',
  });
}

export function triggerBlobDownload(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}
