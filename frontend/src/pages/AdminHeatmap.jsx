import React, { useState, useEffect } from 'react';
import { api } from '../api/client';
import { MapContainer, TileLayer, CircleMarker, Popup, Circle } from 'react-leaflet';
import L from 'leaflet';
import { Map, Activity, Users, Package, TrendingUp, RefreshCcw } from 'lucide-react';
import 'leaflet/dist/leaflet.css';

const RAJASTHAN_CENTER = [25.5, 73.8];
const RAJASTHAN_ZOOM = 7;

const intensityColor = (intensity) => {
  if (intensity >= 0.7) return '#EF4444';
  if (intensity >= 0.4) return '#F59E0B';
  if (intensity >= 0.1) return '#10B981';
  return '#3B82F6';
};

const AdminHeatmap = () => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [view, setView] = useState('cities'); // 'cities' or 'vendors'

  const fetchData = async () => {
    try {
      const res = await api.get('/geofencing/heatmap');
      setData(res.data);
    } catch (e) {
      console.error('Heatmap data failed', e);
    }
    setLoading(false);
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 30000); // Refresh every 30s
    return () => clearInterval(interval);
  }, []);

  if (loading) return (
    <div className="flex flex-col items-center justify-center min-h-[70vh]">
      <RefreshCcw className="animate-spin h-8 w-8 text-primary mb-4" />
      <p className="text-gray-400">Loading heatmap data...</p>
    </div>
  );

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <header className="flex justify-between items-start flex-wrap gap-4">
        <div>
          <h1 className="text-3xl font-bold text-white tracking-tight flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-red-500/20 flex items-center justify-center">
              <Map className="h-6 w-6 text-red-400" />
            </div>
            Waste Activity Heatmap
          </h1>
          <p className="text-gray-400 mt-1">Real-time food waste activity across Rajasthan</p>
        </div>
        <button onClick={fetchData} className="btn-secondary text-sm">
          <RefreshCcw className="h-4 w-4" /> Refresh
        </button>
      </header>

      {/* Stats Row */}
      {data && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="glass-card text-center p-4">
            <Package className="h-5 w-5 text-primary mx-auto mb-2" />
            <div className="text-2xl font-black text-primary">{data.total_active_listings}</div>
            <div className="text-xs text-gray-400">Active Listings</div>
          </div>
          <div className="glass-card text-center p-4">
            <Users className="h-5 w-5 text-blue-400 mx-auto mb-2" />
            <div className="text-2xl font-black text-blue-400">{data.total_vendors}</div>
            <div className="text-xs text-gray-400">Vendors</div>
          </div>
          <div className="glass-card text-center p-4">
            <Activity className="h-5 w-5 text-amber-400 mx-auto mb-2" />
            <div className="text-2xl font-black text-amber-400">{data.zones?.length || 0}</div>
            <div className="text-xs text-gray-400">Surplus Zones</div>
          </div>
          <div className="glass-card text-center p-4">
            <TrendingUp className="h-5 w-5 text-emerald-400 mx-auto mb-2" />
            <div className="text-2xl font-black text-emerald-400">
              {data.city_summaries?.reduce((sum, c) => sum + c.total_surplus_kg, 0).toFixed(1)}
            </div>
            <div className="text-xs text-gray-400">Total Surplus (kg)</div>
          </div>
        </div>
      )}

      {/* View Switcher */}
      <div className="flex gap-2 p-1 rounded-xl" style={{ background: 'var(--surface)' }}>
        <button
          onClick={() => setView('cities')}
          className={`flex-1 py-2 px-4 rounded-lg text-sm font-medium transition ${
            view === 'cities' ? 'bg-primary text-white' : 'text-gray-400 hover:text-white'
          }`}
        >
          City Overview
        </button>
        <button
          onClick={() => setView('vendors')}
          className={`flex-1 py-2 px-4 rounded-lg text-sm font-medium transition ${
            view === 'vendors' ? 'bg-primary text-white' : 'text-gray-400 hover:text-white'
          }`}
        >
          Vendor Points
        </button>
      </div>

      {/* Map */}
      <div className="glass-card p-0 overflow-hidden" style={{ height: '500px' }}>
        <MapContainer
          center={RAJASTHAN_CENTER}
          zoom={RAJASTHAN_ZOOM}
          style={{ height: '100%', width: '100%' }}
          scrollWheelZoom={true}
        >
          <TileLayer
            attribution='&copy; OpenStreetMap'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />

          {/* Zone Circles */}
          {data?.zones?.map((zone) => (
            <Circle
              key={zone.id}
              center={[zone.lat, zone.lng]}
              radius={zone.radius_km * 1000}
              pathOptions={{
                color: '#F59E0B',
                fillColor: '#F59E0B',
                fillOpacity: 0.08,
                weight: 1,
                dashArray: '5, 5',
              }}
            >
              <Popup>
                <strong>{zone.name}</strong><br />
                High Surplus Zone<br />
                Radius: {zone.radius_km} km
              </Popup>
            </Circle>
          ))}

          {view === 'cities' && data?.city_summaries?.map((city) => (
            <CircleMarker
              key={city.city}
              center={[city.lat, city.lng]}
              radius={Math.max(8, city.intensity * 30)}
              pathOptions={{
                color: intensityColor(city.intensity),
                fillColor: intensityColor(city.intensity),
                fillOpacity: 0.6,
                weight: 2,
              }}
            >
              <Popup>
                <strong>{city.city}</strong><br />
                Active Listings: {city.active_listings}<br />
                Surplus: {city.total_surplus_kg} kg
              </Popup>
            </CircleMarker>
          ))}

          {view === 'vendors' && data?.vendor_points?.map((v) => (
            <CircleMarker
              key={v.vendor_id}
              center={[v.lat, v.lng]}
              radius={Math.max(5, v.intensity * 15)}
              pathOptions={{
                color: intensityColor(v.intensity),
                fillColor: intensityColor(v.intensity),
                fillOpacity: 0.7,
                weight: 1,
              }}
            >
              <Popup>
                <strong>{v.vendor_name}</strong><br />
                Listings: {v.listing_count}<br />
                Surplus: {v.total_surplus_kg} kg
              </Popup>
            </CircleMarker>
          ))}
        </MapContainer>
      </div>

      {/* City Table */}
      {data?.city_summaries && (
        <div className="glass-card overflow-x-auto">
          <h3 className="text-lg font-bold text-white mb-4">City Breakdown</h3>
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-700">
                <th className="text-left py-2 text-gray-400 font-medium">City</th>
                <th className="text-center py-2 text-gray-400 font-medium">Active Listings</th>
                <th className="text-center py-2 text-gray-400 font-medium">Surplus (kg)</th>
                <th className="text-center py-2 text-gray-400 font-medium">Activity</th>
              </tr>
            </thead>
            <tbody>
              {data.city_summaries
                .sort((a, b) => b.active_listings - a.active_listings)
                .map(city => (
                  <tr key={city.city} className="border-b border-slate-800">
                    <td className="py-2 font-medium text-white">{city.city}</td>
                    <td className="py-2 text-center text-primary font-bold">{city.active_listings}</td>
                    <td className="py-2 text-center text-gray-300">{city.total_surplus_kg}</td>
                    <td className="py-2 text-center">
                      <div className="w-full bg-slate-700 rounded-full h-2 max-w-[100px] mx-auto">
                        <div
                          className="h-2 rounded-full transition-all"
                          style={{
                            width: `${Math.min(100, city.intensity * 100)}%`,
                            background: intensityColor(city.intensity),
                          }}
                        />
                      </div>
                    </td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Note */}
      <p className="text-xs text-gray-500 text-center">
        ⚠️ In production, this dashboard would be restricted to admin users only.
      </p>
    </div>
  );
};

export default AdminHeatmap;
