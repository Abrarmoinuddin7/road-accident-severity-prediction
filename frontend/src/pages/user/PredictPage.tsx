import { Activity, AlertTriangle, FileDown, Hospital, MapPin } from 'lucide-react';
import { useEffect, useMemo, useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { HospitalMap } from '../../components/HospitalMap';
import { PlotlyChart } from '../../components/PlotlyChart';
import {
  ErrorAlert,
  FlagBadge,
  InfoBanner,
  LoadingState,
  SeverityBadge,
} from '../../components/States';
import { predictionApi, reportApi } from '../../services/api';
import type {
  CoreFeatureInput,
  FormFeatureDefinition,
  FormSchemaResponse,
  NormalizedApiError,
  PredictionResponse,
} from '../../types/api';
import {
  deriveDateFeatures,
  HOSPITAL_DISCLAIMER,
  HYDERABAD_CENTER,
  isWithinPilotBounds,
  MODEL_DISCLAIMER,
  PILOT_BOUNDS,
  triggerBlobDownload,
} from '../../utils/constants';

const DAY_NAMES = ['', 'Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const MONTH_NAMES = [
  '',
  'Jan',
  'Feb',
  'Mar',
  'Apr',
  'May',
  'Jun',
  'Jul',
  'Aug',
  'Sep',
  'Oct',
  'Nov',
  'Dec',
];

const DEFAULT_VALUES: Record<string, number> = {
  weather_conditions: 1,
  road_surface_conditions: 1,
  road_type: 6,
  junction_detail_historic: 0,
  junction_control: -1,
  light_conditions: 1,
  speed_limit: 30,
  urban_or_rural_area: 1,
};

function todayIso(): string {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, '0');
  const d = String(now.getDate()).padStart(2, '0');
  return `${y}-${m}-${d}`;
}

function defaultTime(): string {
  const now = new Date();
  return `${String(now.getHours()).padStart(2, '0')}:00`;
}

export function PredictPage() {
  const [schema, setSchema] = useState<FormSchemaResponse | null>(null);
  const [schemaLoading, setSchemaLoading] = useState(true);
  const [schemaError, setSchemaError] = useState<NormalizedApiError | null>(null);

  const [incidentDate, setIncidentDate] = useState<string>(todayIso);
  const [incidentTime, setIncidentTime] = useState<string>(defaultTime);
  const [featureValues, setFeatureValues] = useState<Record<string, number>>({ ...DEFAULT_VALUES });

  const [latitude, setLatitude] = useState<number>(HYDERABAD_CENTER[0]);
  const [longitude, setLongitude] = useState<number>(HYDERABAD_CENTER[1]);
  const [locationLabel, setLocationLabel] = useState<string>('');
  const [maxRadiusKm, setMaxRadiusKm] = useState<number>(15);
  const [hospitalType, setHospitalType] = useState<string>('');
  const [requireEmergency, setRequireEmergency] = useState(false);
  const [requireTrauma, setRequireTrauma] = useState(false);
  const [hospitalLimit, setHospitalLimit] = useState<number>(5);

  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<NormalizedApiError | string | null>(null);
  const [modelNotReadyMsg, setModelNotReadyMsg] = useState<string | null>(null);
  const [result, setResult] = useState<PredictionResponse | null>(null);
  const [downloadingPdf, setDownloadingPdf] = useState(false);

  useEffect(() => {
    let active = true;
    const loadSchema = async () => {
      setSchemaLoading(true);
      setSchemaError(null);
      try {
        const res = await predictionApi.getFormSchema();
        if (!active) return;
        setSchema(res);
        setFeatureValues((prev) => {
          const next = { ...prev };
          for (const f of res.features) {
            if (f.derived_from) continue;
            if (next[f.name] === undefined) {
              if (f.options && f.options.length > 0) {
                next[f.name] = f.options[0].value;
              } else if (f.allowed_values && f.allowed_values.length > 0) {
                next[f.name] = f.allowed_values[0];
              }
            }
          }
          return next;
        });
      } catch (err) {
        if (active) setSchemaError(err as NormalizedApiError);
      } finally {
        if (active) setSchemaLoading(false);
      }
    };
    void loadSchema();
    return () => {
      active = false;
    };
  }, []);

  const derivedDate = useMemo(() => deriveDateFeatures(incidentDate), [incidentDate]);
  const derivedHour = useMemo(() => {
    const h = Number(incidentTime.split(':')[0]);
    return Number.isInteger(h) && h >= 0 && h <= 23 ? h : null;
  }, [incidentTime]);

  const inBounds = isWithinPilotBounds(latitude, longitude);
  const isNotAtJunction = featureValues.junction_detail_historic === 0;

  const setField = (name: string, rawVal: string) => {
    const num = Number(rawVal);
    setFeatureValues((prev) => {
      const next = { ...prev, [name]: num };
      // Automatically enforce STATS19 consistency: Not at junction => junction_control = -1
      if (name === 'junction_detail_historic' && num === 0) {
        next.junction_control = -1;
      }
      if (name === 'junction_detail_historic' && num !== 0 && prev.junction_control === -1) {
        next.junction_control = 4;
      }
      return next;
    });
  };

  const renderSchemaField = (f: FormFeatureDefinition) => {
    if (f.derived_from) return null;

    if (f.name === 'speed_limit') {
      const val = featureValues.speed_limit ?? 30;
      const options = f.allowed_values ?? [20, 30, 40, 50, 60, 70];
      return (
        <div className="form-field" key={f.name}>
          <label htmlFor={`feat-${f.name}`}>{f.label}</label>
          <select
            id={`feat-${f.name}`}
            value={val}
            onChange={(e) => setField(f.name, e.target.value)}
            required
          >
            {options.map((v) => (
              <option key={v} value={v}>
                {v} mph (~{Math.round(v * 1.60934)} km/h)
              </option>
            ))}
          </select>
          <span className="form-hint">
            Native UK STATS19 unit is strictly miles per hour (mph); km/h shown for reference only.
          </span>
        </div>
      );
    }

    if (f.name === 'junction_control') {
      const val = isNotAtJunction ? -1 : featureValues.junction_control ?? -1;
      return (
        <div className="form-field" key={f.name}>
          <label htmlFor={`feat-${f.name}`}>{f.label}</label>
          <select
            id={`feat-${f.name}`}
            value={val}
            onChange={(e) => setField(f.name, e.target.value)}
            disabled={isNotAtJunction}
            required
          >
            {(f.options ?? []).map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
          {isNotAtJunction && (
            <span className="form-hint">
              Locked to Not at junction / Not applicable (-1) because Junction Detail is Not at junction.
            </span>
          )}
        </div>
      );
    }

    return (
      <div className="form-field" key={f.name}>
        <label htmlFor={`feat-${f.name}`}>{f.label}</label>
        <select
          id={`feat-${f.name}`}
          value={featureValues[f.name] ?? ''}
          onChange={(e) => setField(f.name, e.target.value)}
          required
        >
          {(f.options ?? []).map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>
      </div>
    );
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSubmitError(null);
    setModelNotReadyMsg(null);
    setResult(null);

    if (!derivedDate) {
      setSubmitError('Please select a valid incident date.');
      return;
    }
    if (derivedHour === null) {
      setSubmitError('Please select a valid incident time (00:00–23:59).');
      return;
    }
    if (!Number.isFinite(latitude) || !Number.isFinite(longitude) || latitude < -90 || latitude > 90 || longitude < -180 || longitude > 180) {
      setSubmitError('Please provide valid latitude (-90 to 90) and longitude (-180 to 180).');
      return;
    }

    const features: CoreFeatureInput = {
      month: derivedDate.month,
      is_weekend: derivedDate.is_weekend,
      day_of_week: derivedDate.day_of_week,
      hour: derivedHour,
      weather_conditions: featureValues.weather_conditions,
      road_surface_conditions: featureValues.road_surface_conditions,
      road_type: featureValues.road_type,
      junction_detail_historic: featureValues.junction_detail_historic,
      junction_control: isNotAtJunction ? -1 : featureValues.junction_control,
      light_conditions: featureValues.light_conditions,
      speed_limit: featureValues.speed_limit,
      urban_or_rural_area: featureValues.urban_or_rural_area,
    };

    setSubmitting(true);
    try {
      const res = await predictionApi.create({
        features,
        location: {
          latitude,
          longitude,
          location_label: locationLabel.trim() || null,
        },
        hospital_filters: {
          max_radius_km: maxRadiusKm,
          hospital_type: hospitalType || null,
          require_emergency_flag: requireEmergency,
          require_trauma_flag: requireTrauma,
          limit: hospitalLimit,
        },
      });
      setResult(res);
    } catch (err) {
      const apiErr = err as NormalizedApiError;
      if (apiErr.status === 503 && apiErr.code === 'MODEL_NOT_READY') {
        setModelNotReadyMsg(apiErr.message);
      } else {
        setSubmitError(apiErr);
      }
    } finally {
      setSubmitting(false);
    }
  };

  const handleDownloadPdf = async () => {
    if (!result) return;
    setDownloadingPdf(true);
    try {
      const blob = await reportApi.downloadPredictionPdf(result.id);
      triggerBlobDownload(blob, `prediction_${result.id.slice(0, 8)}.pdf`);
    } catch (err) {
      setSubmitError(err as NormalizedApiError);
    } finally {
      setDownloadingPdf(false);
    }
  };

  if (schemaLoading) return <LoadingState message="Loading prediction form schema from backend…" />;

  if (schemaError || !schema) {
    return (
      <div className="stack">
        <div className="page-header">
          <h1>Accident Severity Prediction</h1>
        </div>
        <ErrorAlert error={schemaError ?? 'Could not load form schema.'} />
      </div>
    );
  }

  const nonDerivedFeatures = schema.features.filter((f) => !f.derived_from);

  return (
    <div className="stack">
      <div className="page-header">
        <div>
          <h1>Accident Severity Prediction</h1>
          <p className="page-subtitle">
            Form generated dynamically from <code>GET /predictions/form-schema</code> ({schema.schema_version}) · 12 approved UK STATS19 core features.
          </p>
        </div>
        <span className={`badge ${schema.active_model_ready ? 'badge-success' : 'badge-warning'}`}>
          {schema.active_model_ready ? 'Model Active' : 'Model Not Activated (503)'}
        </span>
      </div>

      <InfoBanner variant="warning">
        <strong>Geographical Limitation:</strong> {schema.model_disclaimer || MODEL_DISCLAIMER}
      </InfoBanner>

      {!schema.active_model_ready && (
        <div className="alert alert-warning" role="status">
          <AlertTriangle size={18} style={{ flexShrink: 0, marginTop: 2 }} />
          <div>
            <strong>Prediction Model Currently Offline:</strong> No ML model run is marked active in Supabase yet. Submitting this form will return an honest <code>503 MODEL_NOT_READY</code> response — no fake predictions are ever generated. You can still browse and rank verified Hyderabad hospitals anytime in the{' '}
            <Link to="/hospitals">Hospital Finder</Link>.
          </div>
        </div>
      )}

      {modelNotReadyMsg && (
        <div className="alert alert-warning" role="alert">
          <AlertTriangle size={18} style={{ flexShrink: 0, marginTop: 2 }} />
          <div>
            <strong>Service Unavailable (503 MODEL_NOT_READY):</strong> {modelNotReadyMsg}
            <div className="mt-1">
              <Link to="/hospitals" className="btn btn-outline btn-sm">
                <Hospital size={14} /> Open Hyderabad Hospital Finder
              </Link>
            </div>
          </div>
        </div>
      )}

      <ErrorAlert error={submitError} />

      <form onSubmit={handleSubmit} className="stack">
        <section className="card">
          <div className="card-header">
            <h3>1. Date &amp; Time (Derives 4 Core Features)</h3>
            <span className="badge badge-muted">month · day_of_week · is_weekend · hour</span>
          </div>
          <div className="form-grid">
            <div className="form-field">
              <label htmlFor="incident-date">Incident Date</label>
              <input
                id="incident-date"
                type="date"
                value={incidentDate}
                onChange={(e) => setIncidentDate(e.target.value)}
                required
              />
              {derivedDate && (
                <span className="form-hint">
                  Derived: {MONTH_NAMES[derivedDate.month]} (month={derivedDate.month}) · {DAY_NAMES[derivedDate.day_of_week]} (day_of_week={derivedDate.day_of_week}) · is_weekend={derivedDate.is_weekend}
                </span>
              )}
            </div>
            <div className="form-field">
              <label htmlFor="incident-time">Incident Time (24-hour)</label>
              <input
                id="incident-time"
                type="time"
                value={incidentTime}
                onChange={(e) => setIncidentTime(e.target.value)}
                required
              />
              {derivedHour !== null && (
                <span className="form-hint">Derived: hour={derivedHour} (0–23)</span>
              )}
            </div>
          </div>
        </section>

        <section className="card">
          <div className="card-header">
            <h3>2. Road, Junction &amp; Environment (8 Core Features)</h3>
            <span className="badge badge-muted">Target: {schema.target} ({schema.severity_classes.join(' / ')})</span>
          </div>
          <div className="form-grid">{nonDerivedFeatures.map(renderSchemaField)}</div>
        </section>

        <section className="card">
          <div className="card-header">
            <h3>3. Hyderabad Location &amp; Hospital Ranking Filters</h3>
            <span className={`badge ${inBounds ? 'badge-success' : 'badge-warning'}`}>
              <MapPin size={12} style={{ marginRight: 4 }} />
              {inBounds ? 'Inside OD-08 Pilot Rectangle' : 'Outside OD-08 Pilot Rectangle'}
            </span>
          </div>
          <p className="text-sm text-muted mb-2">
            Click anywhere on the map to pick coordinates for hospital recommendations (separate from the UK STATS19 severity features). OD-08 bounds: lat {PILOT_BOUNDS.min_latitude}–{PILOT_BOUNDS.max_latitude}, lng {PILOT_BOUNDS.min_longitude}–{PILOT_BOUNDS.max_longitude}.
          </p>

          <div className="grid grid-map">
            <HospitalMap
              hospitals={result?.recommended_hospitals.map((h) => ({
                id: h.hospital_id,
                name: h.name,
                latitude: h.latitude,
                longitude: h.longitude,
                hospital_type: h.hospital_type,
                locality: h.locality,
                has_emergency_flag: h.has_emergency_flag,
                has_trauma_flag: h.has_trauma_flag,
                distance_km: h.distance_km,
                rank_order: h.rank_order,
                phone: h.phone,
              })) ?? []}
              selectedLocation={{ latitude, longitude }}
              radiusKm={maxRadiusKm}
              height={340}
              onPickLocation={(lat, lng) => {
                setLatitude(lat);
                setLongitude(lng);
              }}
            />

            <div className="stack">
              <div className="form-grid">
                <div className="form-field">
                  <label htmlFor="pred-lat">Latitude</label>
                  <input
                    id="pred-lat"
                    type="number"
                    step="0.000001"
                    min={-90}
                    max={90}
                    value={latitude}
                    onChange={(e) => setLatitude(Number(e.target.value))}
                    required
                  />
                </div>
                <div className="form-field">
                  <label htmlFor="pred-lng">Longitude</label>
                  <input
                    id="pred-lng"
                    type="number"
                    step="0.000001"
                    min={-180}
                    max={180}
                    value={longitude}
                    onChange={(e) => setLongitude(Number(e.target.value))}
                    required
                  />
                </div>
              </div>
              <div className="form-field">
                <label htmlFor="pred-label">Location Label (Optional)</label>
                <input
                  id="pred-label"
                  type="text"
                  maxLength={120}
                  placeholder="e.g., Banjara Hills Road No. 12"
                  value={locationLabel}
                  onChange={(e) => setLocationLabel(e.target.value)}
                />
              </div>
              <div className="form-grid">
                <div className="form-field">
                  <label htmlFor="pred-radius">Max Radius: {maxRadiusKm} km</label>
                  <input
                    id="pred-radius"
                    type="range"
                    min={1}
                    max={50}
                    value={maxRadiusKm}
                    onChange={(e) => setMaxRadiusKm(Number(e.target.value))}
                  />
                </div>
                <div className="form-field">
                  <label htmlFor="pred-limit">Max Hospitals</label>
                  <input
                    id="pred-limit"
                    type="number"
                    min={1}
                    max={20}
                    value={hospitalLimit}
                    onChange={(e) => setHospitalLimit(Math.max(1, Math.min(20, Number(e.target.value))))}
                  />
                </div>
              </div>
              <div className="form-field">
                <label htmlFor="pred-type">Hospital Type Filter</label>
                <select
                  id="pred-type"
                  value={hospitalType}
                  onChange={(e) => setHospitalType(e.target.value)}
                >
                  <option value="">All types (Government &amp; Private)</option>
                  <option value="Government">Government only</option>
                  <option value="Private">Private only</option>
                </select>
              </div>
              <label className="checkbox-row">
                <input
                  type="checkbox"
                  checked={requireEmergency}
                  onChange={(e) => setRequireEmergency(e.target.checked)}
                />
                Verified Emergency Room only (excludes Unknown/NULL)
              </label>
              <label className="checkbox-row">
                <input
                  type="checkbox"
                  checked={requireTrauma}
                  onChange={(e) => setRequireTrauma(e.target.checked)}
                />
                Verified Trauma Center only (excludes Unknown/NULL)
              </label>
            </div>
          </div>

          <div className="row mt-2" style={{ justifyContent: 'flex-end' }}>
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              <Activity size={16} /> {submitting ? 'Submitting Prediction…' : 'Predict Severity & Rank Hospitals'}
            </button>
          </div>
        </section>
      </form>

      {result && (
        <section className="card stack">
          <div className="card-header">
            <div className="row">
              <h2 style={{ margin: 0 }}>Prediction Result</h2>
              <SeverityBadge severity={result.predicted_severity} />
            </div>
            <button
              type="button"
              className="btn btn-outline btn-sm"
              onClick={handleDownloadPdf}
              disabled={downloadingPdf}
            >
              <FileDown size={15} /> {downloadingPdf ? 'Generating PDF…' : 'Download PDF Report'}
            </button>
          </div>

          <InfoBanner variant="warning">{MODEL_DISCLAIMER}</InfoBanner>

          <div className="grid grid-2">
            <div>
              <h3>Class Probabilities</h3>
              {result.class_probabilities ? (
                <PlotlyChart
                  data={[
                    {
                      type: 'bar',
                      x: Object.keys(result.class_probabilities),
                      y: Object.values(result.class_probabilities).map((v) => Number((v * 100).toFixed(2))),
                      marker: { color: ['#dc2626', '#d97706', '#0284c7'] },
                    },
                  ]}
                  layout={{
                    yaxis: { title: { text: 'Probability (%)' }, range: [0, 100] },
                    margin: { t: 20, r: 16, b: 40, l: 50 },
                  }}
                  height={250}
                />
              ) : (
                <p className="text-muted text-sm">Probability breakdown not provided by this model run.</p>
              )}
            </div>
            <div>
              <h3>Explanation Summary</h3>
              <p className="text-sm">{result.explanation_summary ?? 'No explanation summary recorded.'}</p>
              <p className="text-sm text-muted">
                <strong>Model Run ID:</strong> <code>{result.model_run_id}</code>
              </p>
              <p className="text-sm text-muted">
                <strong>Prediction ID:</strong> <code>{result.id}</code>
              </p>
            </div>
          </div>

          <div>
            <h3>Recommended Hospitals ({result.recommended_hospitals.length})</h3>
            <InfoBanner variant="info">{HOSPITAL_DISCLAIMER}</InfoBanner>
            {result.recommended_hospitals.length === 0 ? (
              <p className="text-muted text-sm">No hospitals matched the selected radius/filters.</p>
            ) : (
              <div className="hospital-list">
                {result.recommended_hospitals.map((h) => (
                  <div key={h.hospital_id} className="hospital-item">
                    <div className="row" style={{ justifyContent: 'space-between' }}>
                      <strong>#{h.rank_order} · {h.name}</strong>
                      <span className="badge badge-primary">{h.distance_km.toFixed(2)} km</span>
                    </div>
                    <div className="text-sm text-muted">
                      {h.hospital_type ?? 'Type unknown'} · {h.locality ?? 'Hyderabad'}
                      {h.phone ? ` · Phone: ${h.phone}` : ''}
                    </div>
                    <div className="row mt-1">
                      <FlagBadge label="ER" value={h.has_emergency_flag} />
                      <FlagBadge label="Trauma" value={h.has_trauma_flag} />
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </section>
      )}
    </div>
  );
}
