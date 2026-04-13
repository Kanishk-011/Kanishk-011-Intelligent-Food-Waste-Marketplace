import React from 'react';
import { Routes, Route, Navigate, Link, useLocation } from 'react-router-dom';
import { useAuth } from './context/AuthContext';
import { LogOut, Leaf, Home, ShoppingBag, BarChart3, Truck, Map, Shield } from 'lucide-react';

// Pages
import LoginPage from './pages/LoginPage';
import RegisterPage from './pages/RegisterPage';
import VendorDashboard from './pages/VendorDashboard';
import Marketplace from './pages/Marketplace';
import ImpactPage from './pages/ImpactPage';
import PaymentSuccess from './pages/PaymentSuccess';
import DeliveryDashboard from './pages/DeliveryDashboard';
import TrackOrder from './pages/TrackOrder';
import AdminHeatmap from './pages/AdminHeatmap';
import VendorScan from './pages/VendorScan';

const ProtectedRoute = ({ children, requiredRole }) => {
  const { user, loading } = useAuth();
  if (loading) return (
    <div className="flex items-center justify-center min-h-[60vh]">
      <div className="text-center">
        <div className="animate-spin text-4xl mb-4">⟳</div>
        <p style={{ color: 'var(--text-muted)' }}>Loading...</p>
      </div>
    </div>
  );
  if (!user) return <Navigate to="/login" replace />;
  if (requiredRole && user.role !== requiredRole) return <Navigate to="/" replace />;
  return children;
};

const Navbar = () => {
  const { user, logout } = useAuth();
  const location = useLocation();

  const isActive = (path) => location.pathname === path;

  const navLinkClass = (path) => `
    flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-medium transition-all duration-200
    ${isActive(path) 
      ? 'text-primary bg-primary/10' 
      : 'text-gray-400 hover:text-white hover:bg-white/5'
    }
  `;

  const getHomeRoute = () => {
    if (!user) return '/login';
    if (user.role === 'vendor') return '/vendor';
    if (user.role === 'delivery_partner') return '/delivery';
    return '/marketplace';
  };

  return (
    <nav className="glass sticky top-0 z-50" style={{ borderBottom: '1px solid var(--border)' }}>
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between h-16 items-center">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-lg flex items-center justify-center" style={{ background: 'linear-gradient(135deg, var(--primary) 0%, var(--primary-dark) 100%)' }}>
              <Leaf className="h-5 w-5 text-white" />
            </div>
            <span className="font-bold text-lg tracking-tight text-white">Food Rescue</span>
          </Link>
          
          <div className="flex items-center gap-1">
            {user ? (
              <>
                {user.role === 'vendor' && (
                  <>
                    <Link to="/vendor" className={navLinkClass('/vendor')}>
                      <Home className="h-4 w-4" /><span className="hidden sm:inline">Dashboard</span>
                    </Link>
                    <Link to="/vendor/scan" className={navLinkClass('/vendor/scan')}>
                      <Shield className="h-4 w-4" /><span className="hidden sm:inline">Verify</span>
                    </Link>
                  </>
                )}

                {user.role === 'consumer' && (
                  <Link to="/marketplace" className={navLinkClass('/marketplace')}>
                    <ShoppingBag className="h-4 w-4" /><span className="hidden sm:inline">Marketplace</span>
                  </Link>
                )}

                {user.role === 'delivery_partner' && (
                  <Link to="/delivery" className={navLinkClass('/delivery')}>
                    <Truck className="h-4 w-4" /><span className="hidden sm:inline">Missions</span>
                  </Link>
                )}
                
                <Link to="/impact" className={navLinkClass('/impact')}>
                  <BarChart3 className="h-4 w-4" /><span className="hidden sm:inline">Impact</span>
                </Link>

                <Link to="/heatmap" className={navLinkClass('/heatmap')}>
                  <Map className="h-4 w-4" /><span className="hidden sm:inline">Heatmap</span>
                </Link>

                <div className="w-px h-6 mx-2" style={{ background: 'var(--border)' }}></div>
                
                <button 
                  onClick={logout}
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-medium text-gray-400 hover:text-red-400 hover:bg-red-400/10 transition-all"
                >
                  <LogOut className="h-4 w-4" /><span className="hidden sm:inline">Logout</span>
                </button>
              </>
            ) : (
              <>
                <Link to="/login" className={navLinkClass('/login')}>Sign In</Link>
                <Link to="/register" className="btn-primary ml-2 py-2 px-4 text-sm">
                  Join Free
                </Link>
              </>
            )}
          </div>
        </div>
      </div>
    </nav>
  );
};

function App() {
  const { user } = useAuth();

  const getDefaultRedirect = () => {
    if (!user) return '/login';
    if (user.role === 'vendor') return '/vendor';
    if (user.role === 'delivery_partner') return '/delivery';
    return '/marketplace';
  };

  return (
    <div className="min-h-screen flex flex-col gradient-mesh">
      <Navbar />
      <main className="flex-1 w-full max-w-7xl mx-auto p-4 sm:p-6 lg:p-8">
        <Routes>
          <Route path="/" element={
            user ? <Navigate to={getDefaultRedirect()} /> : <Navigate to="/login" />
          } />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          
          {/* Vendor Routes */}
          <Route path="/vendor" element={
            <ProtectedRoute requiredRole="vendor"><VendorDashboard /></ProtectedRoute>
          } />
          <Route path="/vendor/scan" element={
            <ProtectedRoute requiredRole="vendor"><VendorScan /></ProtectedRoute>
          } />

          {/* Consumer Routes */}
          <Route path="/marketplace" element={
            <ProtectedRoute><Marketplace /></ProtectedRoute>
          } />
          <Route path="/success" element={
            <ProtectedRoute><PaymentSuccess /></ProtectedRoute>
          } />
          <Route path="/track/:missionId" element={
            <ProtectedRoute><TrackOrder /></ProtectedRoute>
          } />

          {/* Delivery Partner Routes */}
          <Route path="/delivery" element={
            <ProtectedRoute requiredRole="delivery_partner"><DeliveryDashboard /></ProtectedRoute>
          } />

          {/* Shared Routes */}
          <Route path="/impact" element={
            <ProtectedRoute><ImpactPage /></ProtectedRoute>
          } />
          <Route path="/heatmap" element={
            <ProtectedRoute><AdminHeatmap /></ProtectedRoute>
          } />
        </Routes>
      </main>
    </div>
  );
}

export default App;
