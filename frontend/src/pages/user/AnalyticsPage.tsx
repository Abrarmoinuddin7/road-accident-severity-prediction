import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { PlotlyChart } from '../../components/PlotlyChart';
import { EmptyState, ErrorAlert, InfoBanner, LoadingState } from '../../components/States';
import { analyticsApi, predictionApi } from '../../services/api';
import type { NormalizedApiError, PredictionResponse, UserSummary } from '../../types/api';
import { MODEL_DISCLAIMER } from '../../utils/constants';

export function AnalyticsPage() {
  const [summary, setSummary] = useState<UserSummary | null>(null);
  const [predictions, setPredictions] = useState<PredictionResponse[]>([]);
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
          predictionApi.list({ page: 1, page_size: 100 }),
        ]);
        if (!active) return;
        setSummary(sumRes);
        setPredictions(predRes.items);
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

  const dailySeries = useMemo(() => {
    const map = new Map<string, number>();
    for (const p of predictions) {
      const day = p.created_at.slice(0, 10);
      map.set(day, (map.get(day) ?? 0) + 1);
    }
    const keys = Array.from(map.keys()).sort();
    return { x: keys, y: keys.map((k) => map.get(k) ?? 0) };
  }, [predictions]);

  if (loading) return <LoadingState message="Loading live analytics…" />;

  const counts = summary?.severity_counts ?? {};
  const labels = ['Fatal', 'Serious', 'Slight'];
  const values = labels.map((l) => counts[l] ?? 0);
  const hasData = (summary?.total_predictions ?? 0) > 0;

  return (
    <div className="stack">
      <div className="page-header">
        <div>
          <h1>Personal Analytics</h1>
          <p className="page-subtitle">
            Interactive Plotly.js 4.4.0 visualizations computed strictly from your real API prediction records.
          </p>
        </div>
      </div>

      <InfoBanner variant="warning">{MODEL_DISCLAIMER}</InfoBanner>
      <ErrorAlert error={error} />

      <div className="grid grid-3">
        <div className="stat-card">
          <div className="stat-label">Total Predictions</div>
          <div className="stat-value">{summary?.total_predictions ?? 0}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Total Reports</div>
          <div className="stat-value">{summary?.total_reports ?? 0}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Sample Loaded for Timeline</div>
          <div className="stat-value">{predictions.length}</div>
        </div>
      </div>

      {!hasData ? (
        <section className="card">
          <EmptyState
            title="No prediction data to visualize yet"
            description="No synthetic or placeholder chart points are displayed. Run predictions once an active model is enabled to populate these charts."
            action={
              <Link to="/predict" className="btn btn-primary btn-sm">
                Go to Predict Severity
              </Link>
            }
          />
        </section>
      ) : (
        <div className="grid grid-2">
          <section className="card">
            <h3>Severity Class Breakdown</h3>
            <PlotlyChart
              data={[
                {
                  type: 'bar',
                  x: labels,
                  y: values,
                  marker: { color: ['#dc2626', '#d97706', '#0284c7'] },
                },
              ]}
              layout={{
                yaxis: { title: { text: 'Predictions' }, dtick: 1 },
              }}
              height={320}
            />
          </section>

          <section className="card">
            <h3>Predictions Over Time (Up to Latest 100)</h3>
            <PlotlyChart
              data={[
                {
                  type: 'scatter',
                  mode: 'lines+markers',
                  x: dailySeries.x,
                  y: dailySeries.y,
                  line: { color: '#1d4ed8', width: 2.5 },
                  marker: { size: 7 },
                },
              ]}
              layout={{
                xaxis: { title: { text: 'Date (UTC)' }, type: 'category' },
                yaxis: { title: { text: 'Predictions' }, dtick: 1 },
              }}
              height={320}
            />
          </section>
        </div>
      )}
    </div>
  );
}
