import { MapPin, Search } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { HospitalMap, type MapHospitalMarker } from '../../components/HospitalMap';
import { EmptyState, ErrorAlert, FlagBadge, InfoBanner, LoadingState } from '../../components/States';
import { hospitalApi } from '../../services/api';
import type {
  HospitalRecommendResponse,
  HospitalResponse,
  NormalizedApiError,
} from '../../types/api';
import {
  HOSPITAL_DISCLAIMER,
  HYDERABAD_CENTER,
  isWithinPilotBounds,
  PILOT_BOUNDS,
} from '../../utils/constants';

export function HospitalsPage() {
  const [mode, setMode] = useState<'recommend' | 'directory'>('recommend');

  const [latitude, setLatitude] = useState<number>(HYDERABAD_CENTER[0]);
  const [longitude, setLongitude] = useState<number>(HYDERABAD_CENTER[1]);
  const [radiusKm, setRadiusKm] = useState<number>(15);
  const [limit, setLimit] = useState<number>(10);
  const [hospitalType, setHospitalType] = useState<string>('');
  const [requireEmergency, setRequireEmergency] = useState(false);
  const [requireTrauma, setRequireTrauma] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');

  const [recResult, setRecResult] = useState<HospitalRecommendResponse | null>(null);
  const [dirItems, setDirItems] = useState<HospitalResponse[]>([]);
  const [dirTotal, setDirTotal] = useState(0);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<NormalizedApiError | null>(null);

  const runRecommend = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await hospitalApi.recommend({
        latitude,
        longitude,
        max_radius_km: radiusKm,
        hospital_type: hospitalType || null,
        require_emergency_flag: requireEmergency,
        require_trauma_flag: requireTrauma,
        limit,
      });
      setRecResult(res);
    } catch (err) {
      setError(err as NormalizedApiError);
    } finally {
      setLoading(false);
    }
  }, [latitude, longitude, radiusKm, hospitalType, requireEmergency, requireTrauma, limit]);

  const runDirectory = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await hospitalApi.list({
        page: 1,
        page_size: 50,
        q: searchQuery.trim() || undefined,
        hospital_type: hospitalType || undefined,
        require_emergency_flag: requireEmergency || undefined,
        require_trauma_flag: requireTrauma || undefined,
      });
      setDirItems(res.items);
      setDirTotal(res.total);
    } catch (err) {
      setError(err as NormalizedApiError);
    } finally {
      setLoading(false);
    }
  }, [searchQuery, hospitalType, requireEmergency, requireTrauma]);

  useEffect(() => {
    if (mode === 'recommend') {
      void runRecommend();
    } else {
      void runDirectory();
    }
  }, [mode, runRecommend, runDirectory]);

  const inBounds = isWithinPilotBounds(latitude, longitude);

  const markers: MapHospitalMarker[] =
    mode === 'recommend'
      ? (recResult?.recommendations ?? []).map((h) => ({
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
        }))
      : dirItems.map((h) => ({
          id: h.id,
          name: h.name,
          latitude: h.latitude,
          longitude: h.longitude,
          hospital_type: h.hospital_type,
          locality: h.locality,
          has_emergency_flag: h.has_emergency_flag,
          has_trauma_flag: h.has_trauma_flag,
          phone: h.phone,
        }));

  return (
    <div className="stack">
      <div className="page-header">
        <div>
          <h1>Hyderabad Hospital Finder</h1>
          <p className="page-subtitle">
            Distance-first Haversine ranking over our curated static pilot directory (32 Group A hospitals, OD-08 rectangle).
          </p>
        </div>
        <div className="row">
          <button
            type="button"
            className={`btn btn-sm ${mode === 'recommend' ? 'btn-primary' : 'btn-outline'}`}
            onClick={() => setMode('recommend')}
          >
            <MapPin size={14} /> Rank by Distance
          </button>
          <button
            type="button"
            className={`btn btn-sm ${mode === 'directory' ? 'btn-primary' : 'btn-outline'}`}
            onClick={() => setMode('directory')}
          >
            <Search size={14} /> Browse Directory
          </button>
        </div>
      </div>

      <InfoBanner variant="warning">{HOSPITAL_DISCLAIMER}</InfoBanner>

      {mode === 'recommend' && !inBounds && (
        <InfoBanner variant="warning">
          Selected pin is outside the locked OD-08 Greater Hyderabad pilot rectangle (lat {PILOT_BOUNDS.min_latitude}–{PILOT_BOUNDS.max_latitude}, lng {PILOT_BOUNDS.min_longitude}–{PILOT_BOUNDS.max_longitude}). Results reflect only our pilot hospitals and are not full metro/ORR coverage.
        </InfoBanner>
      )}
      {recResult?.bounds_warning && <InfoBanner variant="warning">{recResult.bounds_warning}</InfoBanner>}
      <ErrorAlert error={error} />

      <section className="card">
        <div className="form-grid">
          {mode === 'recommend' ? (
            <>
              <div className="form-field">
                <label htmlFor="hosp-radius">Search Radius: {radiusKm} km</label>
                <input
                  id="hosp-radius"
                  type="range"
                  min={1}
                  max={50}
                  value={radiusKm}
                  onChange={(e) => setRadiusKm(Number(e.target.value))}
                />
                <span className="form-hint">Click the map below to reposition the incident pin.</span>
              </div>
              <div className="form-grid">
                <div className="form-field">
                  <label htmlFor="hosp-lat">Latitude</label>
                  <input
                    id="hosp-lat"
                    type="number"
                    step="0.0001"
                    value={latitude}
                    onChange={(e) => setLatitude(Number(e.target.value))}
                  />
                </div>
                <div className="form-field">
                  <label htmlFor="hosp-lng">Longitude</label>
                  <input
                    id="hosp-lng"
                    type="number"
                    step="0.0001"
                    value={longitude}
                    onChange={(e) => setLongitude(Number(e.target.value))}
                  />
                </div>
              </div>
            </>
          ) : (
            <div className="form-field">
              <label htmlFor="hosp-search">Search Name / Locality</label>
              <input
                id="hosp-search"
                type="search"
                placeholder="e.g., Osmania, Banjara Hills, Apollo"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
              />
            </div>
          )}

          <div className="form-grid">
            <div className="form-field">
              <label htmlFor="hosp-type">Hospital Type</label>
              <select
                id="hosp-type"
                value={hospitalType}
                onChange={(e) => setHospitalType(e.target.value)}
              >
                <option value="">All types</option>
                <option value="Government">Government</option>
                <option value="Private">Private</option>
              </select>
            </div>
            {mode === 'recommend' && (
              <div className="form-field">
                <label htmlFor="hosp-limit">Max Results</label>
                <input
                  id="hosp-limit"
                  type="number"
                  min={1}
                  max={32}
                  value={limit}
                  onChange={(e) => setLimit(Math.max(1, Math.min(32, Number(e.target.value))))}
                />
              </div>
            )}
          </div>
        </div>

        <div className="row mt-1">
          <label className="checkbox-row">
            <input
              type="checkbox"
              checked={requireEmergency}
              onChange={(e) => setRequireEmergency(e.target.checked)}
            />
            Verified Emergency Room only (<code>true</code> only; excludes Unknown/NULL)
          </label>
          <label className="checkbox-row">
            <input
              type="checkbox"
              checked={requireTrauma}
              onChange={(e) => setRequireTrauma(e.target.checked)}
            />
            Verified Trauma Center only (<code>true</code> only; excludes Unknown/NULL)
          </label>
        </div>
      </section>

      <div className="grid grid-map">
        <div className="card" style={{ padding: '0.75rem' }}>
          <HospitalMap
            hospitals={markers}
            selectedLocation={mode === 'recommend' ? { latitude, longitude } : null}
            radiusKm={mode === 'recommend' ? radiusKm : undefined}
            height={480}
            onPickLocation={
              mode === 'recommend'
                ? (lat, lng) => {
                    setLatitude(lat);
                    setLongitude(lng);
                  }
                : undefined
            }
          />
          <p className="text-sm text-muted mt-1" style={{ marginBottom: 0 }}>
            Green markers = Government · Blue markers = Private · Dashed box = OD-08 pilot rectangle.
          </p>
        </div>

        <section className="card">
          <div className="card-header">
            <h3 style={{ margin: 0 }}>
              {mode === 'recommend'
                ? `Ranked Hospitals (${recResult?.recommendations.length ?? 0})`
                : `Directory Matches (${dirTotal})`}
            </h3>
            <span className="badge badge-muted">
              {mode === 'recommend' ? 'Haversine (straight-line)' : 'Static Metadata'}
            </span>
          </div>

          {loading ? (
            <LoadingState message="Querying hospitals…" />
          ) : markers.length === 0 ? (
            <EmptyState
              title="No matching hospitals"
              description="Try expanding the radius or unchecking verified ER/Trauma filters (unknown metadata is represented as NULL, never false)."
            />
          ) : (
            <div className="hospital-list">
              {mode === 'recommend'
                ? (recResult?.recommendations ?? []).map((h) => (
                    <div key={h.hospital_id} className="hospital-item">
                      <div className="row" style={{ justifyContent: 'space-between' }}>
                        <strong>#{h.rank_order} · {h.name}</strong>
                        <span className="badge badge-primary">{h.distance_km.toFixed(2)} km</span>
                      </div>
                      <div className="text-sm text-muted">
                        {h.hospital_type ?? 'Type unknown'} · {h.locality ?? 'Hyderabad'}
                      </div>
                      {h.address && <div className="text-sm">{h.address}</div>}
                      {h.phone && <div className="text-sm">Phone: {h.phone}</div>}
                      <div className="row mt-1">
                        <FlagBadge label="ER" value={h.has_emergency_flag} />
                        <FlagBadge label="Trauma" value={h.has_trauma_flag} />
                      </div>
                      {h.last_verified_date && (
                        <div className="text-sm text-muted mt-1">Verified: {h.last_verified_date}</div>
                      )}
                    </div>
                  ))
                : dirItems.map((h) => (
                    <div key={h.id} className="hospital-item">
                      <div className="row" style={{ justifyContent: 'space-between' }}>
                        <strong>{h.name}</strong>
                        <span className="badge badge-muted">{h.hospital_type ?? 'Unknown'}</span>
                      </div>
                      <div className="text-sm text-muted">
                        {h.locality ?? h.city} {h.pincode ? `· ${h.pincode}` : ''}
                      </div>
                      {h.address && <div className="text-sm">{h.address}</div>}
                      {h.phone && <div className="text-sm">Phone: {h.phone}</div>}
                      <div className="row mt-1">
                        <FlagBadge label="ER" value={h.has_emergency_flag} />
                        <FlagBadge label="Trauma" value={h.has_trauma_flag} />
                      </div>
                    </div>
                  ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
