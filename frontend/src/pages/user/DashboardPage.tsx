import { Activity, BarChart3, FileText, Hospital, History } from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { PlotlyChart } from '../../components/PlotlyChart';
import { EmptyState, ErrorAlert, InfoBanner, LoadingState, SeverityBadge } from '../../components/States';
import { useAuth } from '../../context/AuthContext';
import { analyticsApi, predictionApi } from '../../services/api';
import type { NormalizedApiError, PredictionResponse, UserSummary } from '../../types/api';
import { formatDateTime, MODEL_DISCLAIMER } from '../../utils/constants';

export function DashboardPage() {
  const { user } = useAuth();
  const [summary, setSummary] = useState<UserSummary | null>(null);
  const [recent, setRecent] = useState<PredictionResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<NormalizedApiError | null>(null);

  useEffect(() => {
    let active = true;
    const load = async () => {
      setLoading(true);
      setError(null);
      try {
        const [sumRes, predRes] = await Promise.all([
          analyticsApi.userSummary(),
          predictionApi.list({ page: 1, page_size: 5 }),
        ]);
        if (!active) return;
        setSummary(sumRes);
        setRecent(predRes.items);
      } catch (err) {
        if (active) setError(err as NormalizedApiError);
      } finally {
        if (active) setLoading(false);
      }
    };
    void load();
    return () => {
      active = false;
    };
  }, []);

  if (loading) return <LoadingState message="Loading dashboard summary…" />;

  const counts = summary?.severity_counts ?? {};
  const fatalCount = counts.Fatal ?? 0;
  const seriousCount = counts.Serious ?? 0;
  const slightCount = counts.Slight ?? 0;
  const hasAnyPredictions = (summary?.total_predictions ?? 0) > 0;

  return (
    <div className="stack">
      <div className="page-header">
        <div>
          <h1>Welcome, {user?.full_name ?? 'User'}</h1>
          <p className="page-subtitle">
            Personal overview driven directly by live FastAPI analytics and prediction history.
          </p>
        </div>
        <div className="row">
          <Link to="/predict" className="btn btn-primary">
            <Activity size={16} /> New Prediction
          </Link>
          <Link to="/hospitals" className="btn btn-outline">
            <Hospital size={16} /> Find Hospitals
          </Link>
        </div>
      </div>

      <InfoBanner variant="warning">
        <strong>Academic Prototype Scope:</strong> {MODEL_DISCLAIMER}
      </InfoBanner>

      <ErrorAlert error={error} />

      <div className="grid grid-4">
        <div className="stat-card">
          <div className="stat-label">Total Predictions</div>
          <div className="stat-value">{summary?.total_predictions ?? 0}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Fatal Predictions</div>
          <div className="stat-value" style={{ color: 'var(--danger)' }}>{fatalCount}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Serious Predictions</div>
          <div className="stat-value" style={{ color: 'var(--warning)' }}>{seriousCount}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Reports Generated</div>
          <div className="stat-value">{summary?.total_reports ?? 0}</div>
        </div>
      </div>

      <div className="grid grid-2">
        <section className="card">
          <div className="card-header">
            <h3>Severity Distribution</h3>
            <Link to="/analytics" className="text-sm row" style={{ gap: '0.25rem' }}>
              <BarChart3 size={14} /> Full Analytics
            </Link>
          </div>
          {hasAnyPredictions ? (
            <PlotlyChart
              data={[
                {
                  type: 'bar',
                  x: ['Fatal', 'Serious', 'Slight'],
                  y: [fatalCount, seriousCount, slightCount],
                  marker: { color: ['#dc2626', '#d97706', '#0284c7'] },
                },
              ]}
              layout={{
                yaxis: { title: { text: 'Count' }, dtick: 1 },
                margin: { t: 20, r: 16, b: 40, l: 46 },
              }}
              height={260}
            />
          ) : (
            <EmptyState
              title="No predictions yet"
              description="Run a prediction once an active ML model is enabled to populate your severity chart."
              action={
                <Link to="/predict" className="btn btn-outline btn-sm">
                  Go to Prediction Form
                </Link>
              }
            />
          )}
        </section>

        <section className="card">
          <div className="card-header">
            <h3>Quick Actions</h3>
          </div>
          <div className="stack">
            <Link to="/predict" className="hospital-item row" style={{ color: 'var(--text)', textDecoration: 'none' }}>
              <Activity size={18} color="var(--primary)" />
              <div>
                <div style={{ fontWeight: 600 }}>Accident Severity Prediction</div>
                <div className="text-sm text-muted">12 core UK STATS19 features + Hyderabad location picker</div>
              </div>
            </Link>
            <Link to="/hospitals" className="hospital-item row" style={{ color: 'var(--text)', textDecoration: 'none' }}>
              <Hospital size={18} color="var(--success)" />
              <div>
                <div style={{ fontWeight: 600 }}>Hyderabad Hospital Finder</div>
                <div className="text-sm text-muted">Verified static directory · distance-first Haversine ranking</div>
              </div>
            </Link>
            <Link to="/history" className="hospital-item row" style={{ color: 'var(--text)', textDecoration: 'none' }}>
              <History size={18} color="var(--info)" />
              <div>
                <div style={{ fontWeight: 600 }}>Prediction History</div>
                <div className="text-sm text-muted">Inspect past predictions, download PDFs, or delete records</div>
              </div>
            </Link>
            <Link to="/reports" className="hospital-item row" style={{ color: 'var(--text)', textDecoration: 'none' }}>
              <FileText size={18} color="var(--warning)" />
              <div>
                <div style={{ fontWeight: 600 }}>Reports &amp; Exports</div>
                <div className="text-sm text-muted">Download formula-safe CSV exports and inspect report audit trail</div>
              </div>
            </Link>
          </div>
        </section>
      </div>

      <section className="card">
        <div className="card-header">
          <h3>Recent Predictions</h3>
          <Link to="/history" className="text-sm">View all</Link>
        </div>
        {recent.length === 0 ? (
          <EmptyState
            title="No prediction history found"
            description="Your five most recent severity predictions will appear here."
          />
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Severity</th>
                  <th>Location</th>
                  <th>Pilot Bounds</th>
                  <th>Model Run</th>
                </tr>
              </thead>
              <tbody>
                {recent.map((p) => (
                  <tr key={p.id}>
                    <td>{formatDateTime(p.created_at)}</td>
                    <td><SeverityBadge severity={p.predicted_severity} /></td>
                    <td>{p.location_label ?? `${p.latitude.toFixed(4)}, ${p.longitude.toFixed(4)}`}</td>
                    <td>
                      <span className={`badge ${p.within_pilot_bounds ? 'badge-success' : 'badge-warning'}`}>
                        {p.within_pilot_bounds ? 'Inside OD-08' : 'Outside OD-08'}
                      </span>
                    </td>
                    <td><code>{p.model_run_id.slice(0, 8)}</code></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
