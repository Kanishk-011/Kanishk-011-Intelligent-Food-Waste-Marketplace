import React, { useState, useEffect, useRef } from 'react';
import { useParams, Link } from 'react-router-dom';
import { api } from '../api/client';
import { MapContainer, TileLayer, Marker, Popup, Polyline, useMap } from 'react-leaflet';
import L from 'leaflet';
import { CheckCircle, Package, Truck, MapPin, Clock, ArrowLeft, Navigation } from 'lucide-react';
import 'leaflet/dist/leaflet.css';

// Fix leaflet default marker icons
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon-2x.png',
  iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon.png',
  shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-shadow.png',
});

const courierIcon = new L.DivIcon({
  className: 'courier-marker',
  html: '<div class="courier-marker-inner">🛵</div>',
  iconSize: [40, 40],
  iconAnchor: [20, 20],
});

const vendorIcon = new L.DivIcon({
  className: 'vendor-marker',
  html: '<div class="vendor-marker-inner">🏪</div>',
  iconSize: [36, 36],
  iconAnchor: [18, 18],
});

const consumerIcon = new L.DivIcon({
  className: 'consumer-marker',
  html: '<div class="consumer-marker-inner">📍</div>',
  iconSize: [36, 36],
  iconAnchor: [18, 18],
});

const STATUS_STEPS = [
  { key: 'confirmed', label: 'Order Confirmed', icon: CheckCircle, color: '#10B981' },
  { key: 'picked_up', label: 'Picked Up', icon: Package, color: '#3B82F6' },
  { key: 'in_transit', label: 'Courier 2 min away', icon: Truck, color: '#F59E0B' },
  { key: 'delivered', label: 'Arrived', icon: MapPin, color: '#8B5CF6' },
];

const STATUS_MAP = {
  pending: 0,
  accepted: 1,
  picked_up: 2,
  in_transit: 3,
  delivered: 4,
};

const MapAutoCenter = ({ center }) => {
  const map = useMap();
  useEffect(() => {
    if (center) {
      map.setView(center, map.getZoom());
    }
  }, [center, map]);
  return null;
};

const TrackOrder = () => {
  const { missionId } = useParams();
  const [mission, setMission] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const wsRef = useRef(null);
  const [courierPos, setCourierPos] = useState(null);

  const fetchMission = async () => {
    try {
      const res = await api.get(`/delivery/mission/${missionId}`);
      setMission(res.data);
      if (res.data.courier_lat && res.data.courier_lng) {
        setCourierPos([res.data.courier_lat, res.data.courier_lng]);
      }
    } catch (e) {
      setError('Mission not found');
    }
    setLoading(false);
  };

  useEffect(() => {
    fetchMission();

    // Poll for updates (WebSocket fallback)
    const interval = setInterval(fetchMission, 5000);

    // Try WebSocket connection
    try {
      const ws = new WebSocket(`ws://localhost:8000/ws/track/${missionId}`);
      ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.courier_lat && data.courier_lng) {
          setCourierPos([data.courier_lat, data.courier_lng]);
        }
        if (data.status) {
          setMission(prev => prev ? { ...prev, ...data } : prev);
        }
      };
      ws.onerror = () => console.log('WebSocket not available, using polling');
      wsRef.current = ws;
    } catch (e) {
      console.log('WebSocket connection failed, using polling');
    }

    return () => {
      clearInterval(interval);
      if (wsRef.current) wsRef.current.close();
    };
  }, [missionId]);

  if (loading) return (
    <div className="flex flex-col items-center justify-center min-h-[70vh]">
      <div className="animate-spin text-4xl mb-4">🛵</div>
      <p className="text-gray-400">Loading tracking data...</p>
    </div>
  );

  if (error) return (
    <div className="flex flex-col items-center justify-center min-h-[70vh]">
      <p className="text-red-400 mb-4">{error}</p>
      <Link to="/marketplace" className="text-primary hover:underline">Back to Marketplace</Link>
    </div>
  );

  if (!mission) return null;

  const currentStep = STATUS_MAP[mission.status] || 0;
  const vendorPos = [mission.vendor_lat, mission.vendor_lng];
  const consumerPos = [mission.consumer_lat, mission.consumer_lng];
  const mapCenter = courierPos || vendorPos;

  // Route line
  const routePoints = [vendorPos];
  if (courierPos) routePoints.unshift(courierPos);
  routePoints.push(consumerPos);

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex items-center gap-4">
        <Link to="/marketplace" className="p-2 rounded-lg hover:bg-white/5 transition">
          <ArrowLeft className="h-5 w-5 text-gray-400" />
        </Link>
        <div>
          <h1 className="text-2xl font-bold text-white">Track Your Delivery</h1>
          <p className="text-sm text-gray-400">{mission.product_name} from {mission.vendor_name}</p>
        </div>
        {mission.eta_minutes > 0 && (
          <div className="ml-auto text-right">
            <div className="text-3xl font-black text-primary">{Math.round(mission.eta_minutes)}</div>
            <div className="text-xs text-gray-400">min ETA</div>
          </div>
        )}
      </div>

      {/* Step Bar Timeline */}
      <div className="glass-card">
        <div className="step-timeline">
          {STATUS_STEPS.map((step, idx) => {
            const stepNum = idx + 1;
            const isActive = currentStep >= stepNum;
            const isCurrent = currentStep === stepNum;

            return (
              <div key={step.key} className="step-timeline-item">
                <div className={`step-timeline-dot ${isActive ? 'active' : ''} ${isCurrent ? 'current pulse-dot' : ''}`}
                  style={isActive ? { background: step.color, borderColor: step.color } : {}}>
                  <step.icon className="h-3.5 w-3.5" />
                </div>
                <div className="step-timeline-content">
                  <span className={`text-sm font-medium ${isActive ? 'text-white' : 'text-gray-500'}`}>
                    {step.label}
                  </span>
                  {isCurrent && mission.eta_minutes > 0 && (
                    <span className="text-xs text-primary ml-2">~{Math.round(mission.eta_minutes)} min</span>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Live Map */}
      <div className="glass-card p-0 overflow-hidden" style={{ height: '400px' }}>
        <MapContainer
          center={mapCenter}
          zoom={14}
          style={{ height: '100%', width: '100%' }}
          scrollWheelZoom={true}
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          <MapAutoCenter center={courierPos} />

          {/* Vendor Marker */}
          <Marker position={vendorPos} icon={vendorIcon}>
            <Popup>🏪 {mission.vendor_name}</Popup>
          </Marker>

          {/* Consumer Marker */}
          <Marker position={consumerPos} icon={consumerIcon}>
            <Popup>📍 Your Location</Popup>
          </Marker>

          {/* Courier Marker */}
          {courierPos && (
            <Marker position={courierPos} icon={courierIcon}>
              <Popup>🛵 {mission.courier_name || 'Courier'} — ETA {Math.round(mission.eta_minutes || 0)} min</Popup>
            </Marker>
          )}

          {/* Route Line */}
          <Polyline
            positions={routePoints}
            pathOptions={{ color: '#10B981', weight: 4, opacity: 0.7, dashArray: '10, 10' }}
          />
        </MapContainer>
      </div>

      {/* Courier Info */}
      {mission.courier_name && (
        <div className="glass-card flex items-center gap-4">
          <div className="w-12 h-12 rounded-full bg-blue-500/20 flex items-center justify-center text-2xl">
            🛵
          </div>
          <div>
            <p className="font-bold text-white">{mission.courier_name}</p>
            <p className="text-sm text-gray-400">Your delivery partner</p>
          </div>
          {mission.status === 'delivered' && (
            <div className="ml-auto badge badge-green">
              <CheckCircle className="h-3 w-3" /> Delivered
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default TrackOrder;
