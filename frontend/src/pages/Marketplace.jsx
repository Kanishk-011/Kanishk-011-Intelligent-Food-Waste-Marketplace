import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../api/client';
import { MapPin, Navigation, Clock, Timer, ArrowRight, Sparkles, Zap, Flame, AlertTriangle, TrendingDown, Truck } from 'lucide-react';

const BADGE_CONFIG = {
  dropping_soon: { label: 'Dropping Soon', icon: TrendingDown, className: 'badge-dropping' },
  final_price: { label: 'Final Price', icon: Zap, className: 'badge-final' },
  last_chance: { label: 'Last Chance', icon: Flame, className: 'badge-lastchance' },
};

const CountdownTimer = ({ timeRemaining }) => {
  const [remaining, setRemaining] = useState(timeRemaining?.total_seconds || 0);

  useEffect(() => {
    setRemaining(timeRemaining?.total_seconds || 0);
    const interval = setInterval(() => {
      setRemaining(prev => Math.max(0, prev - 1));
    }, 1000);
    return () => clearInterval(interval);
  }, [timeRemaining]);

  const hours = Math.floor(remaining / 3600);
  const minutes = Math.floor((remaining % 3600) / 60);
  const seconds = remaining % 60;
  const urgency = remaining < 1800 ? 'text-red-400' : remaining < 3600 ? 'text-amber-400' : 'text-emerald-400';

  return (
    <div className={`flex items-center gap-1.5 text-xs font-mono ${urgency}`}>
      <Timer className="h-3.5 w-3.5" />
      <span>{String(hours).padStart(2, '0')}:{String(minutes).padStart(2, '0')}:{String(seconds).padStart(2, '0')}</span>
    </div>
  );
};

/* ── Geofencing Toast ─────────────────────────────── */
const GeoToast = ({ notification, onDismiss }) => {
  useEffect(() => {
    const timeout = setTimeout(onDismiss, 8000);
    return () => clearTimeout(timeout);
  }, [onDismiss]);

  return (
    <div className="geo-toast animate-slide-right">
      <div className="flex items-start gap-3">
        <div className="w-10 h-10 rounded-full bg-amber-500/20 flex items-center justify-center flex-shrink-0">
          <Flame className="h-5 w-5 text-amber-400" />
        </div>
        <div>
          <p className="text-sm font-bold text-white">{notification.title}</p>
          <p className="text-xs text-gray-300 mt-0.5">{notification.body}</p>
        </div>
      </div>
    </div>
  );
};

const Marketplace = () => {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [listings, setListings] = useState([]);
  const [claimingId, setClaimingId] = useState(null);
  const [geoToast, setGeoToast] = useState(null);
  const [userLocation, setUserLocation] = useState(null);
  const [fetchError, setFetchError] = useState('');
  const geoWatchRef = useRef(null);

  // Default: Udaipur, Rajasthan
  const defaultLocation = { lat: 24.5854, lng: 73.7125 };

  const fetchListings = async (loc) => {
    try {
      const coords = loc || defaultLocation;
      const res = await api.get('/listings/browse', {
        params: { lat: coords.lat, lng: coords.lng, radius_km: 500 }
      });
      setListings(res.data);
      setFetchError('');
    } catch (e) {
      console.error('Browse listings error:', e);
      setFetchError(e?.response?.data?.detail || 'Failed to load listings. Please try refreshing.');
    }
    setLoading(false);
  };

  // Background geolocation watcher
  useEffect(() => {
    // Always fetch with default location first for immediate results
    fetchListings(defaultLocation);

    if ('geolocation' in navigator) {
      navigator.geolocation.getCurrentPosition(
        (pos) => {
          const loc = { lat: pos.coords.latitude, lng: pos.coords.longitude };
          setUserLocation(loc);
          // Refetch with user's real location (but keep large radius)
          fetchListings(loc);
        },
        () => { /* GPS failed, already loaded with defaults */ },
        { enableHighAccuracy: false, timeout: 5000 }
      );

      // Watch for position changes (geofencing)
      geoWatchRef.current = navigator.geolocation.watchPosition(
        async (pos) => {
          const loc = { lat: pos.coords.latitude, lng: pos.coords.longitude };
          setUserLocation(loc);
          // Check for nearby deals (geofencing)
          try {
            const res = await api.get('/geofencing/nearby-deals', {
              params: { lat: loc.lat, lng: loc.lng, radius_km: 0.5 }
            });
            if (res.data.deal_count > 0 && res.data.notification) {
              setGeoToast(res.data.notification);
            }
          } catch (e) { /* silently fail */ }
        },
        () => {},
        { enableHighAccuracy: false, timeout: 10000, maximumAge: 60000 }
      );
    } else {
      fetchListings();
    }

    return () => {
      if (geoWatchRef.current) {
        navigator.geolocation.clearWatch(geoWatchRef.current);
      }
    };
  }, []);

  const handleClaim = async (id) => {
    setClaimingId(id);
    try {
      // Call confirm directly — handles payment + claim + QR in one step
      await api.post(`/payments/confirm/${id}`);
      navigate(`/success?listing_id=${id}`);
    } catch (e) {
      alert(e?.response?.data?.detail || 'Failed to reserve bag. Please try again.');
      setClaimingId(null);
    }
  };

  const getCategoryImage = (name) => {
    const lower = name?.toLowerCase() || '';
    if (lower.includes('bread') || lower.includes('sourdough') || lower.includes('loaf')) return '/images/bakery.png';
    return '/images/hero.png';
  };

  return (
    <div className="space-y-6 animate-fade-in relative min-h-[80vh]">
      {/* Geo Toast Notification */}
      {geoToast && (
        <GeoToast notification={geoToast} onDismiss={() => setGeoToast(null)} />
      )}

      {/* Hero Header */}
      <div className="relative rounded-2xl overflow-hidden" style={{ height: '200px' }}>
        <img src="/images/map.png" alt="Marketplace Map" className="w-full h-full object-cover" />
        <div className="absolute inset-0 bg-gradient-to-r from-black/80 via-black/50 to-transparent flex items-center px-8">
          <div>
            <div className="badge badge-green mb-3">
              <Sparkles className="h-3 w-3" /> Live Deals
            </div>
            <h1 className="text-3xl font-extrabold text-white tracking-tight mb-2">Rescue Surplus Bags</h1>
            <p className="text-gray-300 text-sm flex items-center gap-2">
              <Navigation className="h-4 w-4 text-primary" />
              {userLocation
                ? `Showing deals near your location`
                : `Showing deals within 15km • Rajasthan`}
            </p>
          </div>
        </div>
      </div>

      {/* Listing Count + Flash Deal Alert */}
      {!loading && listings.length > 0 && (
        <div className="flex items-center justify-between flex-wrap gap-2">
          <p className="text-sm" style={{ color: 'var(--text-muted)' }}>
            <span className="font-bold text-white">{listings.length}</span> surprise bags available near you
          </p>
          {listings.some(l => l.urgency_badge) && (
            <div className="badge badge-amber animate-pulse-glow">
              <Zap className="h-3 w-3" /> Flash Deals Active
            </div>
          )}
        </div>
      )}

      {/* Listing Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 stagger-children">
        {loading ? (
          [1,2,3].map(i => (
            <div key={i} className="glass-card animate-pulse" style={{ height: '400px' }}>
              <div className="h-36 rounded-xl mb-4" style={{ background: 'var(--surface)' }}></div>
              <div className="h-4 rounded w-3/4 mb-3" style={{ background: 'var(--surface)' }}></div>
              <div className="h-3 rounded w-1/2" style={{ background: 'var(--surface)' }}></div>
            </div>
          ))
        ) : listings.length === 0 ? (
          <div className="col-span-full py-16 text-center">
            <img src="/images/eco-bag.png" alt="No listings" className="w-40 h-40 object-contain mx-auto mb-6 opacity-80 animate-float" />
            <h3 className="text-xl text-gray-200 font-bold mb-2">No Surplus Bags Available</h3>
            <p className="text-sm max-w-md mx-auto" style={{ color: 'var(--text-muted)' }}>
              Vendors haven't listed any surplus yet. Check back soon — new bags pop up throughout the day!
            </p>
          </div>
        ) : (
          listings.map((item) => {
            const badge = item.urgency_badge ? BADGE_CONFIG[item.urgency_badge] : null;
            const displayPrice = item.current_dynamic_price || item.discount_price;

            return (
              <div key={item.id} className={`glass-card p-0 overflow-hidden group animate-fade-in flex flex-col ${badge ? 'urgency-glow-' + item.urgency_badge : ''}`}>
                {/* Card Image */}
                <div className="relative h-36 overflow-hidden">
                  <img
                    src={getCategoryImage(item.product_name)}
                    alt={item.product_name}
                    className="w-full h-full object-cover transition-transform duration-500 group-hover:scale-110"
                  />
                  <div className="absolute inset-0 bg-gradient-to-t from-black/60 to-transparent" />
                  
                  {/* Vendor Badge */}
                  <div className="absolute top-3 left-3 flex flex-col gap-1.5">
                    <span className="badge badge-green">{item.vendor_name}</span>
                    {badge && (
                      <span className={`badge ${badge.className} animate-pulse`}>
                        <badge.icon className="h-3 w-3" /> {badge.label}
                      </span>
                    )}
                  </div>

                  {/* Price */}
                  <div className="absolute bottom-3 right-3 text-right">
                    <div className={`text-2xl font-black text-white drop-shadow-lg ${badge ? 'price-pulse' : ''}`}>
                      ₹{displayPrice}
                    </div>
                    {displayPrice < item.discount_price && (
                      <div className="text-xs text-amber-300 line-through">₹{item.discount_price}</div>
                    )}
                    <div className="text-xs text-gray-300 line-through">₹{item.original_price}</div>
                  </div>
                </div>

                {/* Card Body */}
                <div className="p-5 flex-1 flex flex-col justify-between">
                  <div>
                    <h3 className="text-lg font-bold text-white mb-3">{item.product_name}</h3>
                    <div className="space-y-2 text-sm" style={{ color: 'var(--text-secondary)' }}>
                      <div className="flex items-center gap-2">
                        <MapPin className="h-4 w-4" style={{ color: 'var(--text-muted)' }} />
                        <span><strong className="text-white">{item.distance_km} km</strong> away</span>
                      </div>
                      <div className="flex items-center gap-2">
                        <Clock className="h-4 w-4" style={{ color: 'var(--text-muted)' }} />
                        <span>Pickup by <strong className="text-white">{new Date(item.expires_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</strong></span>
                      </div>
                      {item.time_remaining && (
                        <CountdownTimer timeRemaining={item.time_remaining} />
                      )}
                    </div>
                  </div>

                  {/* Savings Banner */}
                  {badge && (
                    <div className="mt-3 px-3 py-1.5 rounded-lg text-xs font-bold text-center"
                      style={{ background: 'rgba(245, 158, 11, 0.1)', color: 'var(--accent-light)', border: '1px solid rgba(245, 158, 11, 0.2)' }}>
                      Save {Math.round((1 - displayPrice / item.original_price) * 100)}% — Price dropping!
                    </div>
                  )}

                  <button
                    onClick={() => handleClaim(item.id)}
                    disabled={claimingId === item.id}
                    className="btn-primary w-full mt-4"
                  >
                    {claimingId === item.id ? (
                      <span className="flex items-center gap-2"><span className="animate-spin">⟳</span> Processing...</span>
                    ) : (
                      <span className="flex items-center gap-2">Reserve Bag <ArrowRight className="h-4 w-4" /></span>
                    )}
                  </button>
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
};

export default Marketplace;
