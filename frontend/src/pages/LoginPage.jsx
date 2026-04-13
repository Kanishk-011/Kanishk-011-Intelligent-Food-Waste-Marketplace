import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { useNavigate, Link } from 'react-router-dom';
import { LogIn, ArrowRight, Leaf, ShieldCheck, Zap } from 'lucide-react';

const LoginPage = () => {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const user = await login(email, password);
      navigate(user.role === 'vendor' ? '/vendor' : '/marketplace');
    } catch {
      setError('Invalid email or password. Please try again.');
    }
    setLoading(false);
  };

  return (
    <div className="min-h-[85vh] flex items-center justify-center px-4">
      <div className="w-full max-w-5xl grid md:grid-cols-2 gap-0 rounded-2xl overflow-hidden" style={{ border: '1px solid var(--border)' }}>
        
        {/* Left: Hero Image Side */}
        <div className="relative hidden md:block">
          <img 
            src="/images/hero.png" 
            alt="Fresh food spread" 
            className="w-full h-full object-cover"
            style={{ minHeight: '560px' }}
          />
          <div className="absolute inset-0 bg-gradient-to-t from-black/80 via-black/30 to-transparent flex flex-col justify-end p-8">
            <h2 className="text-3xl font-bold text-white leading-tight mb-3">
              Rescue food.<br/>Save the planet.
            </h2>
            <p className="text-gray-300 text-sm leading-relaxed">
              Join thousands of vendors and consumers reducing food waste through AI-powered surplus predictions.
            </p>
            <div className="flex gap-4 mt-6">
              <div className="flex items-center gap-2 text-xs text-gray-300">
                <Zap className="h-3.5 w-3.5 text-primary" /> AI Powered
              </div>
              <div className="flex items-center gap-2 text-xs text-gray-300">
                <ShieldCheck className="h-3.5 w-3.5 text-primary" /> Secure Payments
              </div>
              <div className="flex items-center gap-2 text-xs text-gray-300">
                <Leaf className="h-3.5 w-3.5 text-primary" /> Eco Friendly
              </div>
            </div>
          </div>
        </div>

        {/* Right: Login Form */}
        <div className="p-8 md:p-12 flex flex-col justify-center" style={{ background: 'var(--bg-surface)' }}>
          <div className="flex items-center gap-2 mb-8">
            <div className="w-10 h-10 rounded-xl flex items-center justify-center" style={{ background: 'var(--glow-primary)' }}>
              <Leaf className="h-5 w-5 text-primary" />
            </div>
            <span className="font-bold text-lg">Food Rescue</span>
          </div>
          
          <h2 className="text-2xl font-bold mb-1">Welcome back</h2>
          <p className="text-sm mb-8" style={{ color: 'var(--text-muted)' }}>Sign in to your account to continue</p>

          {error && (
            <div className="mb-4 p-3 rounded-lg text-sm animate-fade-in" style={{ background: 'rgba(239,68,68,0.1)', border: '1px solid rgba(239,68,68,0.3)', color: '#FCA5A5' }}>
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-5">
            <div>
              <label className="input-label">Email Address</label>
              <input 
                type="email" required
                className="input-field"
                value={email}
                onChange={e => setEmail(e.target.value)}
                placeholder="you@example.com"
              />
            </div>
            <div>
              <label className="input-label">Password</label>
              <input 
                type="password" required
                className="input-field"
                value={password}
                onChange={e => setPassword(e.target.value)}
                placeholder="Enter your password"
              />
            </div>
            
            <button type="submit" disabled={loading} className="btn-primary w-full py-3">
              {loading ? (
                <span className="flex items-center gap-2"><span className="animate-spin">⟳</span> Signing in...</span>
              ) : (
                <span className="flex items-center gap-2"><LogIn className="h-4 w-4" /> Sign In <ArrowRight className="h-4 w-4" /></span>
              )}
            </button>
          </form>

          <div className="mt-8 pt-6 text-center text-sm" style={{ borderTop: '1px solid var(--border)', color: 'var(--text-muted)' }}>
            New to Food Rescue?{' '}
            <Link to="/register" className="font-semibold hover:underline" style={{ color: 'var(--primary)' }}>
              Create an account →
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
};

export default LoginPage;
