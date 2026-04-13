import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { useNavigate, Link } from 'react-router-dom';
import { UserPlus, Leaf, ArrowRight, Store, ShoppingBag, Truck } from 'lucide-react';

const RegisterPage = () => {
  const [formData, setFormData] = useState({
    email: '', password: '', full_name: '', role: 'consumer'
  });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { register } = useAuth();
  const navigate = useNavigate();

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const dataToSubmit = {
        ...formData,
        lat: 24.5854 + (Math.random() * 0.05),
        lng: 73.7125 + (Math.random() * 0.05),
      };
      const user = await register(dataToSubmit);
      const redirectMap = { vendor: '/vendor', delivery_partner: '/delivery', consumer: '/marketplace' };
      navigate(redirectMap[user.role] || '/marketplace');
    } catch (err) {
      setError(err.response?.data?.detail || 'Registration failed. Please try again.');
    }
    setLoading(false);
  };

  return (
    <div className="min-h-[85vh] flex items-center justify-center px-4">
      <div className="w-full max-w-5xl grid md:grid-cols-2 gap-0 rounded-2xl overflow-hidden" style={{ border: '1px solid var(--border)' }}>
        
        {/* Left: Hero Image Side */}
        <div className="relative hidden md:block">
          <img 
            src="/images/bakery.png" 
            alt="Fresh bakery items" 
            className="w-full h-full object-cover"
            style={{ minHeight: '640px' }}
          />
          <div className="absolute inset-0 bg-gradient-to-t from-black/80 via-black/30 to-transparent flex flex-col justify-end p-8">
            <h2 className="text-3xl font-bold text-white leading-tight mb-3">
              Start your<br/>impact today.
            </h2>
            <p className="text-gray-300 text-sm leading-relaxed">
              Whether you're a vendor looking to reduce waste or a customer hunting for deals — you're saving the planet either way.
            </p>
          </div>
        </div>

        {/* Right: Register Form */}
        <div className="p-8 md:p-10 flex flex-col justify-center" style={{ background: 'var(--bg-surface)' }}>
          <div className="flex items-center gap-2 mb-6">
            <div className="w-10 h-10 rounded-xl flex items-center justify-center" style={{ background: 'var(--glow-primary)' }}>
              <Leaf className="h-5 w-5 text-primary" />
            </div>
            <span className="font-bold text-lg">Food Rescue</span>
          </div>

          <h2 className="text-2xl font-bold mb-1">Create your account</h2>
          <p className="text-sm mb-6" style={{ color: 'var(--text-muted)' }}>Join the food rescue movement</p>

          {error && (
            <div className="mb-4 p-3 rounded-lg text-sm animate-fade-in" style={{ background: 'rgba(239,68,68,0.1)', border: '1px solid rgba(239,68,68,0.3)', color: '#FCA5A5' }}>
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="input-label">Full Name</label>
              <input type="text" name="full_name" required className="input-field" onChange={handleChange} placeholder="John Doe" />
            </div>
            <div>
              <label className="input-label">Email Address</label>
              <input type="email" name="email" required className="input-field" onChange={handleChange} placeholder="you@example.com" />
            </div>
            <div>
              <label className="input-label">Password</label>
              <input type="password" name="password" required minLength="6" className="input-field" onChange={handleChange} placeholder="Min. 6 characters" />
            </div>

            {/* Role Toggle */}
            <div>
              <label className="input-label">I want to...</label>
              <div className="grid grid-cols-3 gap-3 mt-1">
                <label className="cursor-pointer">
                  <input type="radio" name="role" value="consumer" checked={formData.role === 'consumer'} onChange={handleChange} className="hidden" />
                  <div className={`p-4 rounded-xl border text-center transition-all ${
                    formData.role === 'consumer' 
                    ? 'border-primary bg-primary/10 shadow-lg' 
                    : 'border-gray-700 bg-slate-800/50 hover:border-gray-500'
                  }`} style={ formData.role === 'consumer' ? { boxShadow: '0 0 20px var(--glow-primary)' } : {}}>
                    <ShoppingBag className={`h-6 w-6 mx-auto mb-2 ${formData.role === 'consumer' ? 'text-primary' : 'text-gray-500'}`} />
                    <div className={`font-semibold text-sm ${formData.role === 'consumer' ? 'text-primary' : 'text-gray-400'}`}>Buy Deals</div>
                    <div className="text-xs mt-1" style={{ color: 'var(--text-muted)' }}>Rescue surplus food</div>
                  </div>
                </label>
                <label className="cursor-pointer">
                  <input type="radio" name="role" value="vendor" checked={formData.role === 'vendor'} onChange={handleChange} className="hidden" />
                  <div className={`p-4 rounded-xl border text-center transition-all ${
                    formData.role === 'vendor' 
                    ? 'border-primary bg-primary/10 shadow-lg' 
                    : 'border-gray-700 bg-slate-800/50 hover:border-gray-500'
                  }`} style={ formData.role === 'vendor' ? { boxShadow: '0 0 20px var(--glow-primary)' } : {}}>
                    <Store className={`h-6 w-6 mx-auto mb-2 ${formData.role === 'vendor' ? 'text-primary' : 'text-gray-500'}`} />
                    <div className={`font-semibold text-sm ${formData.role === 'vendor' ? 'text-primary' : 'text-gray-400'}`}>Sell Surplus</div>
                    <div className="text-xs mt-1" style={{ color: 'var(--text-muted)' }}>List & reduce waste</div>
                  </div>
                </label>
                <label className="cursor-pointer">
                  <input type="radio" name="role" value="delivery_partner" checked={formData.role === 'delivery_partner'} onChange={handleChange} className="hidden" />
                  <div className={`p-4 rounded-xl border text-center transition-all ${
                    formData.role === 'delivery_partner' 
                    ? 'border-blue-500 bg-blue-500/10 shadow-lg' 
                    : 'border-gray-700 bg-slate-800/50 hover:border-gray-500'
                  }`} style={ formData.role === 'delivery_partner' ? { boxShadow: '0 0 20px rgba(59,130,246,0.25)' } : {}}>
                    <Truck className={`h-6 w-6 mx-auto mb-2 ${formData.role === 'delivery_partner' ? 'text-blue-400' : 'text-gray-500'}`} />
                    <div className={`font-semibold text-sm ${formData.role === 'delivery_partner' ? 'text-blue-400' : 'text-gray-400'}`}>Deliver Food</div>
                    <div className="text-xs mt-1" style={{ color: 'var(--text-muted)' }}>Be a courier hero</div>
                  </div>
                </label>
              </div>
            </div>

            <button type="submit" disabled={loading} className="btn-primary w-full py-3 mt-2">
              {loading ? (
                <span className="flex items-center gap-2"><span className="animate-spin">⟳</span> Creating Account...</span>
              ) : (
                <span className="flex items-center gap-2"><UserPlus className="h-4 w-4" /> Create Account <ArrowRight className="h-4 w-4" /></span>
              )}
            </button>
          </form>

          <div className="mt-6 pt-5 text-center text-sm" style={{ borderTop: '1px solid var(--border)', color: 'var(--text-muted)' }}>
            Already have an account?{' '}
            <Link to="/login" className="font-semibold hover:underline" style={{ color: 'var(--primary)' }}>
              Sign in →
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
};

export default RegisterPage;
