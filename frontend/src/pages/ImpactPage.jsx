import React, { useState, useEffect } from 'react';
import { api } from '../api/client';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { Droplets, Leaf, Activity, TreePine, Users, ShoppingBag } from 'lucide-react';

const ImpactPage = () => {
  const [impact, setImpact] = useState(null);
  const [loading, setLoading] = useState(true);

  const graphData = [
    { day: 'Mon', CO2: 4, Water: 12 },
    { day: 'Tue', CO2: 8, Water: 25 },
    { day: 'Wed', CO2: 12, Water: 40 },
    { day: 'Thu', CO2: 15, Water: 55 },
    { day: 'Fri', CO2: 24, Water: 85 },
    { day: 'Sat', CO2: 30, Water: 110 },
    { day: 'Sun', CO2: 35, Water: 130 },
  ];

  useEffect(() => {
    const fetchImpact = async () => {
      try {
        const res = await api.get('/impact');
        setImpact(res.data);
      } catch (e) { console.error(e); }
      setLoading(false);
    };
    fetchImpact();
  }, []);

  if (loading) return (
    <div className="text-center p-16">
      <div className="animate-spin text-4xl mb-4">⟳</div>
      <p style={{ color: 'var(--text-muted)' }}>Aggregating global impact data...</p>
    </div>
  );

  return (
    <div className="space-y-8 animate-fade-in relative">
      {/* Hero Banner */}
      <div className="relative rounded-2xl overflow-hidden" style={{ height: '240px' }}>
        <img src="/images/earth.png" alt="Sustainability" className="w-full h-full object-cover" />
        <div className="absolute inset-0 bg-gradient-to-r from-black/80 via-black/50 to-transparent flex items-center px-8">
          <div className="max-w-lg">
            <div className="badge badge-green mb-3">
              <Leaf className="h-3 w-3" /> Live Data
            </div>
            <h1 className="text-4xl font-extrabold text-white tracking-tight leading-tight mb-2">
              Your Environmental Impact
            </h1>
            <p className="text-gray-300 text-sm">
              Every surplus bag rescued contributes to a healthier planet. Here's the collective impact of our community.
            </p>
          </div>
        </div>
      </div>

      {/* Primary Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5 stagger-children">
        <div className="metric-card green animate-fade-in">
          <div className="flex items-center gap-4">
            <div className="p-3 rounded-xl" style={{ background: 'rgba(16, 185, 129, 0.15)' }}>
              <Leaf className="h-7 w-7 text-primary" />
            </div>
            <div>
              <p className="text-3xl font-black text-white">{impact?.total_co2_saved_kg || 0}<span className="text-base font-medium ml-1" style={{ color: 'var(--text-muted)' }}>kg</span></p>
              <p className="text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-muted)' }}>CO₂ Emissions Prevented</p>
            </div>
          </div>
        </div>

        <div className="metric-card blue animate-fade-in">
          <div className="flex items-center gap-4">
            <div className="p-3 rounded-xl" style={{ background: 'rgba(59, 130, 246, 0.15)' }}>
              <Droplets className="h-7 w-7 text-blue-400" />
            </div>
            <div>
              <p className="text-3xl font-black text-white">{impact?.total_water_saved_liters || 0}<span className="text-base font-medium ml-1" style={{ color: 'var(--text-muted)' }}>L</span></p>
              <p className="text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-muted)' }}>Water Conserved</p>
            </div>
          </div>
        </div>

        <div className="metric-card amber animate-fade-in">
          <div className="flex items-center gap-4">
            <div className="p-3 rounded-xl" style={{ background: 'rgba(245, 158, 11, 0.15)' }}>
              <Activity className="h-7 w-7 text-amber-400" />
            </div>
            <div>
              <p className="text-3xl font-black text-white">{impact?.total_meals_equivalent || 0}</p>
              <p className="text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-muted)' }}>Meals Provided</p>
            </div>
          </div>
        </div>
      </div>

      {/* Secondary Metrics */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 stagger-children">
        <div className="glass-card text-center animate-fade-in">
          <TreePine className="h-6 w-6 mx-auto mb-2 text-green-400" />
          <p className="text-2xl font-black text-white">{impact?.trees_equivalent || 0}</p>
          <p className="text-xs" style={{ color: 'var(--text-muted)' }}>Trees Equivalent</p>
        </div>
        <div className="glass-card text-center animate-fade-in">
          <ShoppingBag className="h-6 w-6 mx-auto mb-2 text-primary" />
          <p className="text-2xl font-black text-white">{impact?.total_listings_rescued || 0}</p>
          <p className="text-xs" style={{ color: 'var(--text-muted)' }}>Bags Rescued</p>
        </div>
        <div className="glass-card text-center animate-fade-in">
          <Users className="h-6 w-6 mx-auto mb-2 text-blue-400" />
          <p className="text-2xl font-black text-white">{impact?.active_vendors || 0}</p>
          <p className="text-xs" style={{ color: 'var(--text-muted)' }}>Active Vendors</p>
        </div>
        <div className="glass-card text-center animate-fade-in">
          <Leaf className="h-6 w-6 mx-auto mb-2 text-emerald-300" />
          <p className="text-2xl font-black text-white">{Math.round((impact?.total_food_rescued_kg || 0) * 10) / 10}</p>
          <p className="text-xs" style={{ color: 'var(--text-muted)' }}>kg Food Rescued</p>
        </div>
      </div>

      {/* Chart */}
      <div className="glass-card">
        <h3 className="text-lg font-bold text-white mb-1">Weekly Impact Trend</h3>
        <p className="text-xs mb-6" style={{ color: 'var(--text-muted)' }}>Cumulative CO₂ and water savings across the platform</p>
        <div className="h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={graphData} margin={{ top: 10, right: 10, left: -10, bottom: 0 }}>
              <defs>
                <linearGradient id="colorCO2" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#10B981" stopOpacity={0.35}/>
                  <stop offset="95%" stopColor="#10B981" stopOpacity={0}/>
                </linearGradient>
                <linearGradient id="colorWater" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#3B82F6" stopOpacity={0.35}/>
                  <stop offset="95%" stopColor="#3B82F6" stopOpacity={0}/>
                </linearGradient>
              </defs>
              <XAxis dataKey="day" stroke="#475569" fontSize={12} />
              <YAxis stroke="#475569" fontSize={12} />
              <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" vertical={false} />
              <Tooltip 
                contentStyle={{ background: '#1E293B', borderColor: '#334155', borderRadius: '0.75rem', color: '#F8FAFC', fontSize: '0.8rem' }}
                itemStyle={{ color: '#F8FAFC' }}
              />
              <Area type="monotone" dataKey="Water" stroke="#3B82F6" strokeWidth={2} fillOpacity={1} fill="url(#colorWater)" />
              <Area type="monotone" dataKey="CO2" stroke="#10B981" strokeWidth={2} fillOpacity={1} fill="url(#colorCO2)" />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
};

export default ImpactPage;
