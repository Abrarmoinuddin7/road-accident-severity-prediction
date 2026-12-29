import 'leaflet/dist/leaflet.css';
import L from 'leaflet';
import { Circle, MapContainer, Marker, Popup, Rectangle, TileLayer, useMapEvents } from 'react-leaflet';
import { HYDERABAD_CENTER, PILOT_BOUNDS } from '../utils/constants';
import { FlagBadge } from './States';

export interface MapHospitalMarker {
  id: string;
  name: string;
  latitude: number;
  longitude: number;
  hospital_type: string | null;
  locality: string | null;
  has_emergency_flag: boolean | null;
  has_trauma_flag: boolean | null;
  distance_km?: number;
  rank_order?: number;
  phone?: string | null;
}

function makeDivIcon(color: string, label: string) {
  return L.divIcon({
    className: '',
    html: `<div style="width:26px;height:26px;border-radius:50%;background:${color};color:#fff;font-size:11px;font-weight:700;display:flex;align-items:center;justify-content:center;border:2px solid #fff;box-shadow:0 2px 5px rgba(0,0,0,0.35);">${label}</div>`,
    iconSize: [26, 26],
    iconAnchor: [13, 13],
    popupAnchor: [0, -14],
  });
}

const ACCIDENT_ICON = makeDivIcon('#dc2626', '!');

function ClickHandler({ onPick }: { onPick?: (lat: number, lng: number) => void }) {
  useMapEvents({
    click(e) {
      onPick?.(Number(e.latlng.lat.toFixed(6)), Number(e.latlng.lng.toFixed(6)));
    },
  });
  return null;
}

export function HospitalMap({
  hospitals,
  selectedLocation,
  radiusKm,
  height = 420,
  onPickLocation,
}: {
  hospitals: MapHospitalMarker[];
  selectedLocation?: { latitude: number; longitude: number } | null;
  radiusKm?: number;
  height?: number;
  onPickLocation?: (lat: number, lng: number) => void;
}) {
  const center: [number, number] = selectedLocation
    ? [selectedLocation.latitude, selectedLocation.longitude]
    : HYDERABAD_CENTER;

  const pilotRect: [[number, number], [number, number]] = [
    [PILOT_BOUNDS.min_latitude, PILOT_BOUNDS.min_longitude],
    [PILOT_BOUNDS.max_latitude, PILOT_BOUNDS.max_longitude],
  ];

  return (
    <div className="map-container" style={{ height }}>
      <MapContainer center={center} zoom={11} style={{ width: '100%', height: '100%' }}>
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <Rectangle
          bounds={pilotRect}
          pathOptions={{ color: '#1d4ed8', weight: 1.5, dashArray: '6 5', fillOpacity: 0.03 }}
        />
        {onPickLocation && <ClickHandler onPick={onPickLocation} />}

        {selectedLocation && (
          <>
            <Marker
              position={[selectedLocation.latitude, selectedLocation.longitude]}
              icon={ACCIDENT_ICON}
            >
              <Popup>
                <strong>Selected Incident Location</strong>
                <div className="text-sm">
                  {selectedLocation.latitude.toFixed(5)}, {selectedLocation.longitude.toFixed(5)}
                </div>
              </Popup>
            </Marker>
            {radiusKm && radiusKm > 0 && (
              <Circle
                center={[selectedLocation.latitude, selectedLocation.longitude]}
                radius={radiusKm * 1000}
                pathOptions={{ color: '#dc2626', weight: 1.5, fillOpacity: 0.07 }}
              />
            )}
          </>
        )}

        {hospitals.map((h) => (
          <Marker
            key={h.id}
            position={[h.latitude, h.longitude]}
            icon={makeDivIcon(
              h.hospital_type === 'Government' ? '#15803d' : '#1d4ed8',
              h.rank_order ? String(h.rank_order) : 'H',
            )}
          >
            <Popup>
              <div style={{ minWidth: 190 }}>
                <strong>{h.name}</strong>
                <div className="text-sm" style={{ color: '#475569', margin: '0.2rem 0' }}>
                  {h.hospital_type ?? 'Type unknown'} · {h.locality ?? 'Hyderabad'}
                </div>
                {typeof h.distance_km === 'number' && (
                  <div className="text-sm" style={{ fontWeight: 600 }}>
                    {h.distance_km.toFixed(2)} km (approx. straight-line)
                  </div>
                )}
                {h.phone && <div className="text-sm">Phone: {h.phone}</div>}
                <div className="row mt-1" style={{ gap: '0.25rem' }}>
                  <FlagBadge label="ER" value={h.has_emergency_flag} />
                  <FlagBadge label="Trauma" value={h.has_trauma_flag} />
                </div>
              </div>
            </Popup>
          </Marker>
        ))}
      </MapContainer>
    </div>
  );
}
