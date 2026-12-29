import { Activity, Hospital, ShieldCheck, BarChart3 } from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { HospitalMap } from '../../components/HospitalMap';
import { ErrorAlert, InfoBanner, LoadingState } from '../../components/States';
import { publicApi } from '../../services/api';
import type {
  NormalizedApiError,
  PublicHospitalPreviewItem,
  PublicOverviewResponse,
} from '../../types/api';

export function LandingPage() {
  const [overview, setOverview] = useState<PublicOverviewResponse | null>(null);
  const [preview, setPreview] = useState<PublicHospitalPreviewItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<NormalizedApiError | null>(null);

  useEffect(() => {
    let active = true;
    Promise.all([publicApi.getOverview(), publicApi.getHospitalsPreview(10)])
      .then(([ov, prev]) => {
        if (!active) return;
        setOverview(ov);
        setPreview(prev.items);
      })
      .catch((err: NormalizedApiError) => {
        if (active) setError(err);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="stack" style={{ gap: '1.75rem' }}>
      <section className="hero">
        <div>
          <span className="badge badge-primary mb-1">Academic Decision-Support Prototype</span>
          <h1>Road Accident Severity Prediction &amp; Hospital Recommendation</h1>
          <p className="text-muted">
            Combine transparent multi-model risk estimation (Scikit-learn &amp; TensorFlow/Keras
            on UK DfT STATS19 2022 data) with verified, static Hyderabad hospital distance
            lookup via OpenStreetMap &amp; Leaflet.
          </p>
          <div className="hero-actions">
            <Link to="/register" className="btn btn-primary">Get Started</Link>
            <Link to="/login" className="btn btn-outline">Sign In</Link>
            <Link to="/about" className="btn btn-outline">How It Works &amp; Limits</Link>
          </div>
        </div>
        <div className="card">
          <h3 className="mb-1">Pilot Scope Snapshot</h3>
          <div className="stack" style={{ gap: '0.5rem' }}>
            <div className="row" style={{ justifyContent: 'space-between' }}>
              <span className="text-muted">ML Dataset (OD-01)</span>
              <strong>UK STATS19 2022</strong>
            </div>
            <div className="row" style={{ justifyContent: 'space-between' }}>
              <span className="text-muted">Target Classes (OD-10)</span>
              <strong>Fatal · Serious · Slight</strong>
            </div>
            <div className="row" style={{ justifyContent: 'space-between' }}>
              <span className="text-muted">Hospital Pilot (OD-08)</span>
              <strong>Greater Hyderabad</strong>
            </div>
            <div className="row" style={{ justifyContent: 'space-between' }}>
              <span className="text-muted">Distance Method (OD-06)</span>
              <strong>Haversine (straight-line)</strong>
            </div>
            <div className="row" style={{ justifyContent: 'space-between' }}>
              <span className="text-muted">Live Bed / ICU Data</span>
              <span className="badge badge-muted">Not Tracked</span>
            </div>
          </div>
        </div>
      </section>

      <InfoBanner variant="warning">
        <strong>Important Limitation:</strong>{' '}
        {overview?.model_disclaimer ??
          'Severity model is trained on Great Britain police-reported personal-injury collisions (UK DfT STATS19 2022) and is NOT validated for India or Hyderabad.'}
      </InfoBanner>

      <section className="grid grid-4">
        <div className="card">
          <Activity size={22} color="var(--primary)" />
          <h3 className="mt-1">12 Core Pre-Event Inputs</h3>
          <p className="text-muted text-sm">
            Schema-driven prediction form excluding leakage fields and UK coordinates.
          </p>
        </div>
        <div className="card">
          <Hospital size={22} color="var(--success)" />
          <h3 className="mt-1">Verified Static Hospitals</h3>
          <p className="text-muted text-sm">
            Curated Hyderabad hospital directory ranked distance-first with explicit UNKNOWN flags.
          </p>
        </div>
        <div className="card">
          <BarChart3 size={22} color="var(--info)" />
          <h3 className="mt-1">Analytics &amp; Exports</h3>
          <p className="text-muted text-sm">
            Interactive Plotly charts plus on-demand streamed ReportLab PDF and formula-safe CSV exports.
          </p>
        </div>
        <div className="card">
          <ShieldCheck size={22} color="var(--warning)" />
          <h3 className="mt-1">Security &amp; Audit Logs</h3>
          <p className="text-muted text-sm">
            Argon2id hashing, JWT authentication, RBAC ownership guards, and Supabase default-deny RLS.
          </p>
        </div>
      </section>

      <section className="card">
        <div className="card-header">
          <div>
            <h2>Hyderabad Hospital Preview Map (OD-03)</h2>
            <p className="text-muted text-sm" style={{ margin: 0 }}>
              Limited static preview inside the approved Greater Hyderabad pilot rectangle (lat 17.18–17.62, lng 78.22–78.68). Sign in for full search and distance ranking.
            </p>
          </div>
          <Link to="/login" className="btn btn-outline btn-sm">Sign in for full finder</Link>
        </div>
        <ErrorAlert error={error} />
        {loading ? (
          <LoadingState message="Loading curated Hyderabad hospital preview…" />
        ) : preview.length === 0 ? (
          <p className="text-muted">No preview hospitals returned by the API.</p>
        ) : (
          <HospitalMap hospitals={preview} height={380} />
        )}
      </section>
    </div>
  );
}
