import React, { useEffect, useState } from 'react';
import { api } from '../api/client';
import { TrendingDown, RefreshCcw, Tag, Plus, Store, X } from 'lucide-react';

const PredictionCard = ({ product, onListSuccess }) => {
  const [loading, setLoading] = useState(false);
  const [prediction, setPrediction] = useState(null);
  const [listing, setListing] = useState(false);

  const handlePredict = async () => {
    setLoading(true);
    try {
      const res = await api.post('/predict', {
        product_id: product.id,
        weather_temp: 30.5,
        is_holiday: false,
        local_event_proximity: 0.1,
      });
      setPrediction(res.data);
    } catch (e) {
      console.error(e);
      alert('Failed to predict');
    }
    setLoading(false);
  };

  const handleList = async () => {
    setListing(true);
    try {
      await api.post('/listings/list-bag', {
        product_id: product.id,
        predicted_surplus: prediction.predicted_surplus_units,
        discount_percent: 50,
        expires_in_hours: 6
      });
      setPrediction(null);
      if (onListSuccess) onListSuccess();
    } catch (e) {
      console.error(e);
      alert('Failed to list bag');
    }
    setListing(false);
  };

  return (
    <div className="glass-card flex flex-col justify-between">
      <div>
        <h4 className="font-bold text-lg text-white mb-1">{product.name}</h4>
        <p className="text-gray-400 text-sm mb-4">Stock: {product.avg_daily_stock} | Price: ₹{product.unit_price}</p>
        
        {prediction && (
          <div className="bg-primary/10 border border-primary/30 rounded p-4 mb-4 animate-fade-in">
            <div className="flex justify-between items-center mb-2">
              <span className="text-sm text-gray-300">Predicted Surplus:</span>
              <span className="text-xl font-bold text-primary">{prediction.predicted_surplus_units} units</span>
            </div>
            <p className="text-xs text-gray-400 mt-2">{prediction.recommendation}</p>
          </div>
        )}
      </div>

      <div>
        {!prediction ? (
          <button 
            onClick={handlePredict} 
            disabled={loading}
            className="w-full flex items-center justify-center space-x-2 py-2 bg-slate-700 hover:bg-slate-600 rounded transition text-white"
          >
            {loading ? <RefreshCcw className="animate-spin h-4 w-4" /> : <TrendingDown className="h-4 w-4" />}
            <span>Predict Surplus</span>
          </button>
        ) : (
           <div className="grid grid-cols-2 gap-2">
              <button 
                onClick={() => setPrediction(null)} 
                className="py-2 bg-slate-700 hover:bg-slate-600 rounded transition text-white"
              >
                Cancel
              </button>
              <button 
                onClick={handleList}
                disabled={listing}
                className="flex items-center justify-center space-x-1 py-2 bg-primary hover:bg-primary-dark shadow-lg shadow-primary/20 rounded transition text-white"
              >
                {listing ? <RefreshCcw className="animate-spin h-4 w-4" /> : <Tag className="h-4 w-4" />}
                <span>One-Tap List</span>
              </button>
           </div>
        )}
      </div>
    </div>
  );
};


/* ── Add Product Modal ───────────────────────────────────── */
const AddProductModal = ({ onClose, onSuccess }) => {
  const [formData, setFormData] = useState({
    name: '',
    category: 'general',
    unit_price: '',
    avg_daily_stock: 50,
    shelf_life_days: 3,
  });
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState(null);

  const handleChange = (e) => {
    const val = e.target.type === 'number' ? parseFloat(e.target.value) || '' : e.target.value;
    setFormData({ ...formData, [e.target.name]: val });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const res = await api.post('/vendor/products', formData);
      setResult(res.data);
      setTimeout(() => {
        onSuccess();
        onClose();
      }, 2000);
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to add product');
    }
    setSubmitting(false);
  };

  return (
    <div className="fixed inset-0 bg-slate-900/80 backdrop-blur-sm flex justify-center items-center z-50 animate-fade-in p-4">
      <div className="glass-card max-w-lg w-full bg-slate-800 border-primary/30 relative">
        <button onClick={onClose} className="absolute top-4 right-4 text-gray-400 hover:text-white transition">
          <X className="h-5 w-5" />
        </button>

        {!result ? (
          <>
            <h2 className="text-2xl font-bold text-white mb-1 flex items-center space-x-2">
              <Plus className="h-6 w-6 text-primary" /> <span>Add Product to Catalog</span>
            </h2>
            <p className="text-gray-400 text-sm mb-6">The AI will auto-generate 14 days of sales history so predictions work instantly.</p>

            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-300 mb-1">Product Name *</label>
                <input type="text" name="name" required value={formData.name} onChange={handleChange}
                  placeholder="e.g. Leftover Donuts"
                  className="w-full bg-slate-700 border border-slate-600 rounded p-2 text-white focus:border-primary outline-none transition" />
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-300 mb-1">Category</label>
                  <select name="category" value={formData.category} onChange={handleChange}
                    className="w-full bg-slate-700 border border-slate-600 rounded p-2 text-white focus:border-primary outline-none transition">
                    <option value="general">General</option>
                    <option value="bread">Bread</option>
                    <option value="pastry">Pastry</option>
                    <option value="dairy">Dairy</option>
                    <option value="produce">Produce</option>
                    <option value="prepared_food">Prepared Food</option>
                    <option value="beverage">Beverage</option>
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-300 mb-1">Unit Price (₹) *</label>
                  <input type="number" name="unit_price" required min="1" step="0.5" value={formData.unit_price} onChange={handleChange}
                    placeholder="120"
                    className="w-full bg-slate-700 border border-slate-600 rounded p-2 text-white focus:border-primary outline-none transition" />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-300 mb-1">Avg. Daily Stock</label>
                  <input type="number" name="avg_daily_stock" min="1" value={formData.avg_daily_stock} onChange={handleChange}
                    className="w-full bg-slate-700 border border-slate-600 rounded p-2 text-white focus:border-primary outline-none transition" />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-300 mb-1">Shelf Life (days)</label>
                  <input type="number" name="shelf_life_days" min="1" value={formData.shelf_life_days} onChange={handleChange}
                    className="w-full bg-slate-700 border border-slate-600 rounded p-2 text-white focus:border-primary outline-none transition" />
                </div>
              </div>

              <button type="submit" disabled={submitting}
                className="w-full py-3 bg-primary hover:bg-primary-dark transition text-white rounded-lg font-medium mt-2 shadow-lg shadow-primary/20 flex items-center justify-center space-x-2 disabled:opacity-50">
                {submitting ? <RefreshCcw className="animate-spin h-4 w-4" /> : <Plus className="h-4 w-4" />}
                <span>{submitting ? 'Creating & Generating History...' : 'Add Product'}</span>
              </button>
            </form>
          </>
        ) : (
          <div className="text-center animate-fade-in py-4">
            <div className="mx-auto w-16 h-16 bg-primary/20 text-primary rounded-full flex items-center justify-center mb-4">
              <Tag className="h-8 w-8" />
            </div>
            <h3 className="text-xl font-bold text-white mb-2">Product Added!</h3>
            <p className="text-gray-400 text-sm mb-1">
              <strong className="text-primary">{result.name}</strong> has been created.
            </p>
            <p className="text-gray-500 text-xs">{result.history_days_generated} days of ML history auto-generated. Ready for AI predictions!</p>
          </div>
        )}
      </div>
    </div>
  );
};


/* ── Business Setup Form (for newly registered vendors) ── */
const VendorSetupForm = ({ onSetupComplete }) => {
  const [formData, setFormData] = useState({
    business_name: '',
    business_type: 'restaurant',
    address: 'Local Area, Udaipur',
    lat: 24.5854,
    lng: 73.7125,
  });
  const [submitting, setSubmitting] = useState(false);

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await api.post('/vendor/setup', formData);
      onSetupComplete();
    } catch (err) {
      alert(err.response?.data?.detail || 'Setup failed');
    }
    setSubmitting(false);
  };

  return (
    <div className="flex justify-center items-center min-h-[70vh] animate-fade-in">
      <div className="glass-card w-full max-w-lg">
        <div className="text-center mb-6">
          <div className="mx-auto w-16 h-16 bg-primary/20 text-primary rounded-full flex items-center justify-center mb-4">
            <Store className="h-8 w-8" />
          </div>
          <h2 className="text-2xl font-bold text-white">Set Up Your Shop</h2>
          <p className="text-gray-400 mt-2 text-sm">Tell us about your business to get started on the marketplace.</p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-1">Business Name *</label>
            <input type="text" name="business_name" required value={formData.business_name} onChange={handleChange}
              placeholder="e.g. The Corner Cafe"
              className="w-full bg-slate-700 border border-slate-600 rounded p-2 text-white focus:border-primary outline-none transition" />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-300 mb-1">Business Type</label>
            <select name="business_type" value={formData.business_type} onChange={handleChange}
              className="w-full bg-slate-700 border border-slate-600 rounded p-2 text-white focus:border-primary outline-none transition">
              <option value="restaurant">Restaurant</option>
              <option value="bakery">Bakery</option>
              <option value="grocery">Grocery Store</option>
              <option value="cafe">Cafe</option>
              <option value="catering">Catering</option>
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-300 mb-1">Address</label>
            <input type="text" name="address" value={formData.address} onChange={handleChange}
              placeholder="Shop #12, Main Market"
              className="w-full bg-slate-700 border border-slate-600 rounded p-2 text-white focus:border-primary outline-none transition" />
          </div>

          <button type="submit" disabled={submitting}
            className="w-full py-3 bg-primary hover:bg-primary-dark transition text-white rounded-lg font-medium mt-4 shadow-lg shadow-primary/20 flex items-center justify-center space-x-2 disabled:opacity-50">
            {submitting ? <RefreshCcw className="animate-spin h-4 w-4" /> : <Store className="h-4 w-4" />}
            <span>{submitting ? 'Creating Profile...' : 'Create Business Profile'}</span>
          </button>
        </form>
      </div>
    </div>
  );
};


/* ── Main Dashboard ──────────────────────────────────────── */
const VendorDashboard = () => {
  const [dashboard, setDashboard] = useState(null);
  const [loading, setLoading] = useState(true);
  const [needsSetup, setNeedsSetup] = useState(false);
  const [showAddProduct, setShowAddProduct] = useState(false);

  const fetchDashboard = async () => {
    try {
      const { data } = await api.get('/vendor/dashboard');
      setDashboard(data);
      setNeedsSetup(false);
    } catch (e) {
      // If vendor profile not found (404), show setup form
      if (e.response?.status === 404) {
        setNeedsSetup(true);
      } else {
        console.error("Dashboard fetch failed", e);
      }
    }
    setLoading(false);
  };

  useEffect(() => {
    fetchDashboard();
  }, []);

  if (loading) return <div className="text-center p-8 text-gray-400">Loading dashboard...</div>;

  // Show setup form if vendor profile doesn't exist yet
  if (needsSetup) {
    return <VendorSetupForm onSetupComplete={fetchDashboard} />;
  }

  if (!dashboard) return <div className="text-center p-8 text-red-400">Failed to load dashboard data.</div>;

  return (
    <div className="space-y-8 animate-fade-in">
      <header className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold text-white tracking-tight">{dashboard.vendor_name}</h1>
          <p className="text-gray-400 mt-1 capitalize">{dashboard.business_type} Dashboard</p>
        </div>
        <button 
          onClick={() => setShowAddProduct(true)}
          className="flex items-center space-x-2 bg-primary hover:bg-primary-dark text-white px-5 py-2.5 rounded-lg font-medium shadow-lg shadow-primary/20 transition"
        >
          <Plus className="h-5 w-5" /> <span>Add Product</span>
        </button>
      </header>

      {/* Metrics Row */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="glass-card flex flex-col items-center justify-center p-6 bg-gradient-to-br from-slate-800 to-slate-900 border-t-4 border-t-primary">
            <span className="text-sm text-gray-400 font-medium">Food Rescued</span>
            <span className="text-4xl font-black mt-2 text-primary">{dashboard.total_food_rescued_kg} <span className="text-lg">kg</span></span>
        </div>
        <div className="glass-card flex flex-col items-center justify-center p-6 bg-gradient-to-br from-slate-800 to-slate-900 border-t-4 border-t-blue-500">
            <span className="text-sm text-gray-400 font-medium">CO₂ Saved</span>
            <span className="text-4xl font-black mt-2 text-blue-400">{dashboard.total_co2_saved_kg} <span className="text-lg">kg</span></span>
        </div>
        <div className="glass-card flex flex-col items-center justify-center p-6 bg-gradient-to-br from-slate-800 to-slate-900 border-t-4 border-t-accent">
            <span className="text-sm text-gray-400 font-medium">Active Listings</span>
            <span className="text-4xl font-black mt-2 text-accent">{dashboard.active_listings?.length || 0}</span>
        </div>
        <div className="glass-card flex flex-col items-center justify-center p-6 bg-gradient-to-br from-slate-800 to-slate-900 border-t-4 border-t-purple-500">
            <span className="text-sm text-gray-400 font-medium">Total Listings Done</span>
            <span className="text-4xl font-black mt-2 text-purple-400">{dashboard.total_listings}</span>
        </div>
      </div>

      <div className="grid lg:grid-cols-3 gap-8">
        <div className="lg:col-span-2 space-y-4">
          <h3 className="text-xl font-bold border-b border-gray-700 pb-2">Your Catalog & AI Predictions</h3>
          <p className="text-sm text-gray-400">Trigger predictions to see estimated surplus based on weather and recent sales.</p>
          
          {dashboard.products?.length === 0 ? (
              <div className="glass-card text-center py-12 border-dashed border-gray-600">
                <Plus className="h-12 w-12 text-gray-500 mx-auto mb-4" />
                <h4 className="text-lg font-bold text-gray-300 mb-2">No Products Yet</h4>
                <p className="text-gray-500 mb-4">Click "Add Product" above to create your first product and start predicting surplus!</p>
                <button onClick={() => setShowAddProduct(true)} className="text-primary hover:underline font-medium">
                  + Add Your First Product
                </button>
              </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
               {dashboard.products?.map(p => (
                 <PredictionCard key={p.id} product={p} onListSuccess={fetchDashboard} />
               ))}
            </div>
          )}
        </div>

        <div className="space-y-4">
           <h3 className="text-xl font-bold border-b border-gray-700 pb-2">Active Food Bags</h3>
           <div className="space-y-3">
             {dashboard.active_listings.length === 0 ? (
               <div className="p-4 rounded bg-slate-800 text-center text-gray-400 border border-slate-700 border-dashed">No active bags listed.</div>
             ) : (
               dashboard.active_listings.map(l => (
                 <div key={l.id} className="glass p-4 rounded-lg flex items-center justify-between">
                    <div>
                      <h5 className="font-bold text-white">{l.product_name}</h5>
                      <p className="text-xs text-primary">{l.status.toUpperCase()}</p>
                    </div>
                    <div className="text-right">
                      <div className="font-bold">₹{l.discount_price}</div>
                      <div className="text-xs text-gray-400 mt-1">{l.predicted_surplus} units</div>
                    </div>
                 </div>
               ))
             )}
           </div>
        </div>
      </div>

      {/* Add Product Modal */}
      {showAddProduct && (
        <AddProductModal 
          onClose={() => setShowAddProduct(false)} 
          onSuccess={fetchDashboard} 
        />
      )}
    </div>
  );
};

export default VendorDashboard;
