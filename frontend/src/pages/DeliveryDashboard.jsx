import React, { useState, useEffect, useRef } from 'react';
import { api } from '../api/client';
import { MapPin, Navigation, Clock, Truck, CheckCircle, Package, ArrowRight, RefreshCcw, Zap } from 'lucide-react';

const STATUS_STEPS = [
  { key: 'accepted', label: 'Accepted', icon: CheckCircle },
  { key: 'picked_up', label: 'Picked Up', icon: Package },
  { key: 'in_transit', label: 'In Transit', icon: Truck },
  { key: 'delivered', label: 'Delivered', icon: MapPin },
];

const STATUS_ORDER = { pending: 0, accepted: 1, picked_up: 2, in_transit: 3, delivered: 4 };

const MissionCard = ({ mission, onAccept, accepting }) => {
  return (
    <div className="glass-card animate-fade-in">
      <div className="flex items-start justify-between mb-3">
        <div>
          <h3 className="font-bold text-white text-lg">{mission.product_name}</h3>
          <p className="text-sm text-gray-400">{mission.vendor_name}</p>
        </div>
        <span className="text-xl font-black text-primary">₹{mission.discount_price}</span>
      </div>

      <div className="space-y-2 mb-4">
        <div className="flex items-center gap-2 text-sm text-gray-300">
          <MapPin className="h-4 w-4 text-gray-500" />
          <span>{mission.vendor_address || 'Vendor Location'}</span>
        </div>
        <div className="flex items-center gap-2 text-sm text-gray-300">
          <Navigation className="h-4 w-4 text-gray-500" />
          <span><strong className="text-white">{mission.total_distance_km} km</strong> total delivery distance</span>
        </div>
      </div>

      <button
        onClick={() => onAccept(mission.id)}
        disabled={accepting}
        className="btn-primary w-full"
      >
        {accepting ? (
          <span className="flex items-center gap-2"><RefreshCcw className="animate-spin h-4 w-4" /> Accepting...</span>
        ) : (
          <span className="flex items-center gap-2"><Truck className="h-4 w-4" /> Accept Mission <ArrowRight className="h-4 w-4" /></span>
        )}
      </button>
    </div>
  );
};

const ActiveMission = ({ mission, onUpdateLocation, onAdvanceStatus, updating }) => {
  const currentStep = STATUS_ORDER[mission.status] || 0;
  
  const nextStatusMap = {
    accepted: 'picked_up',
    picked_up: 'in_transit',
    in_transit: 'delivered',
  };
  const nextStatus = nextStatusMap[mission.status];

  const nextStatusLabel = {
    picked_up: 'Mark as Picked Up',
    in_transit: 'Start Delivery',
    delivered: 'Mark as Delivered',
  };

  return (
    <div className="glass-card animate-fade-in">
      <div className="flex items-center gap-2 mb-4">
        <div className="w-10 h-10 rounded-full bg-primary/20 flex items-center justify-center">
          <Truck className="h-5 w-5 text-primary" />
        </div>
        <div>
          <h3 className="font-bold text-white">{mission.product_name}</h3>
          <p className="text-sm text-gray-400">{mission.vendor_name}</p>
        </div>
        {mission.eta_minutes > 0 && (
          <div className="ml-auto text-right">
            <div className="text-2xl font-black text-primary">{Math.round(mission.eta_minutes)}</div>
            <div className="text-xs text-gray-400">min ETA</div>
          </div>
        )}
      </div>

      {/* Step Bar */}
      <div className="step-bar mb-6">
        {STATUS_STEPS.map((step, idx) => {
          const stepNum = idx + 1;
          const isActive = currentStep >= stepNum;
          const isCurrent = currentStep === stepNum;

          return (
            <div key={step.key} className="step-bar-item">
              <div className={`step-bar-circle ${isActive ? 'active' : ''} ${isCurrent ? 'current' : ''}`}>
                <step.icon className="h-3.5 w-3.5" />
              </div>
              <span className={`step-bar-label ${isActive ? 'text-white' : 'text-gray-500'}`}>
                {step.label}
              </span>
              {idx < STATUS_STEPS.length - 1 && (
                <div className={`step-bar-line ${isActive ? 'active' : ''}`} />
              )}
            </div>
          );
        })}
      </div>

      {/* Action Buttons */}
      {mission.status !== 'delivered' && (
        <div className="grid grid-cols-2 gap-3">
          <button
            onClick={onUpdateLocation}
            disabled={updating}
            className="btn-secondary text-sm py-2"
          >
            <Navigation className="h-4 w-4" /> Update GPS
          </button>
          {nextStatus && (
            <button
              onClick={() => onAdvanceStatus(nextStatus)}
              disabled={updating}
              className="btn-primary text-sm py-2"
            >
              <Zap className="h-4 w-4" /> {nextStatusLabel[nextStatus]}
            </button>
          )}
        </div>
      )}

      {mission.status === 'delivered' && (
        <div className="flex items-center gap-3 px-4 py-3 rounded-xl bg-emerald-500/10 border border-emerald-500/30">
          <CheckCircle className="h-6 w-6 text-emerald-400" />
          <div>
            <p className="text-sm font-bold text-emerald-400">Mission Complete! 🎉</p>
            <p className="text-xs text-gray-400">Food successfully delivered.</p>
          </div>
        </div>
      )}
    </div>
  );
};

const DeliveryDashboard = () => {
  const [available, setAvailable] = useState([]);
  const [myMissions, setMyMissions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [accepting, setAccepting] = useState(false);
  const [updating, setUpdating] = useState(false);
  const [tab, setTab] = useState('available');
  const watchRef = useRef(null);

  const fetchData = async () => {
    try {
      const [avail, mine] = await Promise.all([
        api.get('/delivery/available-missions'),
        api.get('/delivery/my-missions'),
      ]);
      setAvailable(avail.data);
      setMyMissions(mine.data);
    } catch (e) { console.error(e); }
    setLoading(false);
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 10000); // Refresh every 10s
    return () => clearInterval(interval);
  }, []);

  // Start GPS tracking when courier has active missions
  useEffect(() => {
    if (myMissions.some(m => !['delivered', 'cancelled'].includes(m.status))) {
      if ('geolocation' in navigator && !watchRef.current) {
        watchRef.current = navigator.geolocation.watchPosition(
          async (pos) => {
            const activeMission = myMissions.find(m =>
              !['delivered', 'cancelled', 'pending'].includes(m.status)
            );
            if (activeMission) {
              try {
                await api.patch(`/delivery/update-location/${activeMission.id}`, {
                  lat: pos.coords.latitude,
                  lng: pos.coords.longitude,
                });
              } catch (e) { /* silent */ }
            }
          },
          () => {},
          { enableHighAccuracy: true, maximumAge: 5000 }
        );
      }
    }
    return () => {
      if (watchRef.current) {
        navigator.geolocation.clearWatch(watchRef.current);
        watchRef.current = null;
      }
    };
  }, [myMissions]);

  const handleAccept = async (missionId) => {
    setAccepting(true);
    try {
      await api.post(`/delivery/accept/${missionId}`);
      await fetchData();
      setTab('active');
    } catch (e) {
      alert(e.response?.data?.detail || 'Failed to accept mission');
    }
    setAccepting(false);
  };

  const handleUpdateLocation = async (missionId) => {
    setUpdating(true);
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        try {
          await api.patch(`/delivery/update-location/${missionId}`, {
            lat: pos.coords.latitude,
            lng: pos.coords.longitude,
          });
          await fetchData();
        } catch (e) {
          alert('Failed to update location');
        }
        setUpdating(false);
      },
      () => {
        alert('Please enable location services');
        setUpdating(false);
      }
    );
  };

  const handleAdvanceStatus = async (missionId, newStatus) => {
    setUpdating(true);
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        try {
          await api.patch(`/delivery/update-location/${missionId}`, {
            lat: pos.coords.latitude,
            lng: pos.coords.longitude,
            status: newStatus,
          });
          await fetchData();
        } catch (e) {
          alert(e.response?.data?.detail || 'Failed to update status');
        }
        setUpdating(false);
      },
      () => {
        alert('Location required to advance status');
        setUpdating(false);
      }
    );
  };

  const activeMissions = myMissions.filter(m => !['delivered', 'cancelled'].includes(m.status));
  const completedMissions = myMissions.filter(m => m.status === 'delivered');

  if (loading) return (
    <div className="text-center p-8 text-gray-400">
      <RefreshCcw className="animate-spin h-8 w-8 mx-auto mb-4 text-primary" />
      Loading delivery dashboard...
    </div>
  );

  return (
    <div className="space-y-6 animate-fade-in">
      <header>
        <h1 className="text-3xl font-bold text-white tracking-tight flex items-center gap-3">
          <div className="w-10 h-10 rounded-lg bg-blue-500/20 flex items-center justify-center">
            <Truck className="h-6 w-6 text-blue-400" />
          </div>
          Delivery Partner Hub
        </h1>
        <p className="text-gray-400 mt-1">Accept rescue missions & deliver food to consumers.</p>
      </header>

      {/* Stats */}
      <div className="grid grid-cols-3 gap-4">
        <div className="glass-card text-center p-4">
          <div className="text-3xl font-black text-amber-400">{available.length}</div>
          <div className="text-xs text-gray-400 mt-1">Available</div>
        </div>
        <div className="glass-card text-center p-4">
          <div className="text-3xl font-black text-blue-400">{activeMissions.length}</div>
          <div className="text-xs text-gray-400 mt-1">Active</div>
        </div>
        <div className="glass-card text-center p-4">
          <div className="text-3xl font-black text-emerald-400">{completedMissions.length}</div>
          <div className="text-xs text-gray-400 mt-1">Completed</div>
        </div>
      </div>

      {/* Tab Switcher */}
      <div className="flex gap-2 p-1 rounded-xl" style={{ background: 'var(--surface)' }}>
        <button
          onClick={() => setTab('available')}
          className={`flex-1 py-2 px-4 rounded-lg text-sm font-medium transition ${
            tab === 'available' ? 'bg-primary text-white' : 'text-gray-400 hover:text-white'
          }`}
        >
          Available ({available.length})
        </button>
        <button
          onClick={() => setTab('active')}
          className={`flex-1 py-2 px-4 rounded-lg text-sm font-medium transition ${
            tab === 'active' ? 'bg-primary text-white' : 'text-gray-400 hover:text-white'
          }`}
        >
          My Missions ({myMissions.length})
        </button>
      </div>

      {/* Content */}
      {tab === 'available' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 stagger-children">
          {available.length === 0 ? (
            <div className="col-span-full glass-card text-center py-12 border-dashed border-gray-600">
              <Truck className="h-12 w-12 text-gray-500 mx-auto mb-4" />
              <h3 className="text-lg font-bold text-gray-300 mb-2">No Missions Available</h3>
              <p className="text-sm text-gray-500">New rescue missions appear when consumers place orders.</p>
            </div>
          ) : (
            available.map(m => (
              <MissionCard
                key={m.id}
                mission={m}
                onAccept={handleAccept}
                accepting={accepting}
              />
            ))
          )}
        </div>
      )}

      {tab === 'active' && (
        <div className="space-y-4 stagger-children">
          {myMissions.length === 0 ? (
            <div className="glass-card text-center py-12 border-dashed border-gray-600">
              <Package className="h-12 w-12 text-gray-500 mx-auto mb-4" />
              <h3 className="text-lg font-bold text-gray-300 mb-2">No Missions Yet</h3>
              <p className="text-sm text-gray-500">Accept a mission from the Available tab to get started!</p>
            </div>
          ) : (
            myMissions.map(m => (
              <ActiveMission
                key={m.id}
                mission={m}
                onUpdateLocation={() => handleUpdateLocation(m.id)}
                onAdvanceStatus={(status) => handleAdvanceStatus(m.id, status)}
                updating={updating}
              />
            ))
          )}
        </div>
      )}
    </div>
  );
};

export default DeliveryDashboard;
