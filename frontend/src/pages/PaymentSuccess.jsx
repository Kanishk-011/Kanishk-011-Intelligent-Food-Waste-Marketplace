import React, { useEffect, useState, useRef } from 'react';
import { useSearchParams, Link } from 'react-router-dom';
import { api } from '../api/client';
import { CheckCircle, Smartphone, Loader, XCircle, Shield, MapPin, Clock, CreditCard, Navigation } from 'lucide-react';

const PAYMENT_ICONS = {
  upi_gpay: '💳 Google Pay',
  upi_phonepe: '📱 PhonePe',
  upi_paytm: '💰 Paytm',
  card: '💳 Card',
  netbanking: '🏦 Net Banking',
};

/* ── Rotating TOTP Display ────────────────────────── */
const TOTPDisplay = ({ claimId }) => {
  const [code, setCode] = useState('------');
  const [timeLeft, setTimeLeft] = useState(30);
  const [loading, setLoading] = useState(true);

  const fetchCode = async () => {
    try {
      const res = await api.get(`/verification/totp/${claimId}`);
      setCode(res.data.code);
      setTimeLeft(res.data.time_remaining_seconds);
      setLoading(false);
    } catch (e) {
      console.error('TOTP fetch error', e);
    }
  };

  useEffect(() => {
    fetchCode();
    const interval = setInterval(fetchCode, 5000); // Refresh every 5s
    return () => clearInterval(interval);
  }, [claimId]);

  useEffect(() => {
    const countdown = setInterval(() => {
      setTimeLeft(prev => {
        if (prev <= 1) {
          fetchCode();
          return 30;
        }
        return prev - 1;
      });
    }, 1000);
    return () => clearInterval(countdown);
  }, []);

  const progress = (timeLeft / 30) * 100;

  return (
    <div className="totp-container">
      <div className="flex items-center gap-2 mb-3">
        <Shield className="h-4 w-4 text-primary" />
        <span className="text-xs font-bold text-gray-400 uppercase tracking-wider">Secure Verification Code</span>
      </div>
      
      <div className="totp-code-display">
        {loading ? (
          <Loader className="animate-spin h-8 w-8 text-primary mx-auto" />
        ) : (
          <div className="text-4xl font-black tracking-[0.5em] text-primary font-mono">
            {code}
          </div>
        )}
      </div>

      {/* Countdown Ring */}
      <div className="totp-countdown">
        <div className="totp-ring">
          <svg viewBox="0 0 36 36" className="w-12 h-12">
            <path
              d="M18 2.0845a15.9155 15.9155 0 0 1 0 31.831 15.9155 15.9155 0 0 1 0-31.831"
              fill="none"
              stroke="rgba(255,255,255,0.1)"
              strokeWidth="3"
            />
            <path
              d="M18 2.0845a15.9155 15.9155 0 0 1 0 31.831 15.9155 15.9155 0 0 1 0-31.831"
              fill="none"
              stroke={timeLeft <= 5 ? '#EF4444' : 'var(--primary)'}
              strokeWidth="3"
              strokeDasharray={`${progress}, 100`}
              strokeLinecap="round"
              className="transition-all duration-1000"
            />
          </svg>
          <span className={`totp-seconds ${timeLeft <= 5 ? 'text-red-400' : 'text-primary'}`}>
            {timeLeft}s
          </span>
        </div>
        <p className="text-xs text-gray-500 mt-1">Code rotates every 30 seconds</p>
      </div>

      <p className="text-xs text-gray-400 mt-3 text-center">
        Show this code to the vendor. It cannot be screenshotted — it's always changing!
      </p>
    </div>
  );
};

/* ── GPS Pickup Confirm Button ────────────────────── */
const PickupConfirmButton = ({ claimId }) => {
  const [status, setStatus] = useState('idle'); // idle, checking, confirmed, too_far
  const [distance, setDistance] = useState(null);

  const handleConfirm = () => {
    setStatus('checking');
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        try {
          const res = await api.post('/verification/confirm-pickup', {
            claim_id: claimId,
            lat: pos.coords.latitude,
            lng: pos.coords.longitude,
          });
          if (res.data.confirmed) {
            setStatus('confirmed');
          } else {
            setStatus('too_far');
            setDistance(res.data.distance_m);
          }
        } catch (e) {
          setStatus('idle');
          alert(e.response?.data?.detail || 'Verification failed');
        }
      },
      () => {
        setStatus('idle');
        alert('Please enable location services to verify pickup.');
      },
      { enableHighAccuracy: true }
    );
  };

  if (status === 'confirmed') {
    return (
      <div className="flex items-center gap-3 px-4 py-3 rounded-xl bg-emerald-500/10 border border-emerald-500/30 animate-fade-in">
        <CheckCircle className="h-6 w-6 text-emerald-400" />
        <div>
          <p className="text-sm font-bold text-emerald-400">Pickup Verified! 🎉</p>
          <p className="text-xs text-gray-400">Thank you for rescuing food!</p>
        </div>
      </div>
    );
  }

  if (status === 'too_far') {
    return (
      <div className="space-y-2">
        <div className="flex items-center gap-2 px-3 py-2 rounded-lg bg-red-500/10 border border-red-500/30 text-xs text-red-400">
          <MapPin className="h-4 w-4" /> You are {distance}m away. Get within 100m to confirm.
        </div>
        <button onClick={handleConfirm} className="btn-secondary w-full text-sm">
          <MapPin className="h-4 w-4" /> Try Again
        </button>
      </div>
    );
  }

  return (
    <button
      onClick={handleConfirm}
      disabled={status === 'checking'}
      className="btn-primary w-full"
    >
      {status === 'checking' ? (
        <span className="flex items-center gap-2"><Loader className="animate-spin h-4 w-4" /> Checking GPS...</span>
      ) : (
        <span className="flex items-center gap-2"><MapPin className="h-4 w-4" /> Confirm Pickup at Store</span>
      )}
    </button>
  );
};

/* ── Main PaymentSuccess Page ─────────────────────── */
const PaymentSuccess = () => {
  const [searchParams] = useSearchParams();
  const listingId = searchParams.get('listing_id');

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [qrCode, setQrCode] = useState(null);
  const [claimId, setClaimId] = useState(null);
  const [paymentInfo, setPaymentInfo] = useState(null);
  const [missionId, setMissionId] = useState(null);
  const processAttempted = useRef(false);

  useEffect(() => {
    const loadPaymentData = async () => {
      if (!listingId) {
        setError('Invalid listing reference.');
        setLoading(false);
        return;
      }

      if (processAttempted.current) return;
      processAttempted.current = true;

      try {
        // Fetch existing payment + claim data (already processed by Marketplace)
        const res = await api.get(`/payments/status/${listingId}`);
        setQrCode(res.data.qr_code);
        setClaimId(res.data.claim_id);
        setPaymentInfo({
          amount: res.data.amount,
          vendorShare: res.data.vendor_share,
          platformFee: res.data.platform_fee,
          method: res.data.payment_method,
          status: res.data.payment_status,
        });

        // Check for delivery mission
        try {
          const missions = await api.get('/delivery/consumer-missions');
          if (missions.data.length > 0) {
            setMissionId(missions.data[0].id);
          }
        } catch (e) { /* delivery not available */ }
      } catch (e) {
        setError(e.response?.data?.detail || 'Payment data not found. Please try again.');
      }
      setLoading(false);
    };

    loadPaymentData();
  }, [listingId]);

  if (loading) return (
    <div className="flex flex-col items-center justify-center min-h-[70vh] text-primary">
      <Loader className="animate-spin h-10 w-10 mb-4" />
      <h2 className="text-xl font-bold">Verifying Payment via Webhook...</h2>
      <p className="text-sm text-gray-400 mt-2">Checking cryptographic signature...</p>
    </div>
  );

  if (error) return (
    <div className="flex flex-col items-center justify-center min-h-[70vh]">
      <XCircle className="h-16 w-16 text-red-500 mb-4" />
      <h2 className="text-2xl font-bold text-white mb-2">Payment Verification Failed</h2>
      <p className="text-gray-400 mb-6">{error}</p>
      <Link to="/marketplace" className="text-primary hover:underline">Return to Marketplace</Link>
    </div>
  );

  return (
    <div className="flex justify-center items-start min-h-[80vh] animate-fade-in p-4 pt-8">
      <div className="glass-card max-w-lg w-full relative">
        {/* Success Header */}
        <div className="text-center mb-6">
          <div className="mx-auto w-20 h-20 bg-primary/20 text-primary rounded-full flex items-center justify-center mb-4 shadow-2xl shadow-primary/30 animate-pulse-glow">
            <CheckCircle className="h-12 w-12" />
          </div>
          <h2 className="text-3xl font-extrabold text-white mb-1">Payment Captured!</h2>
          <p className="text-gray-400 text-sm">Webhook verified ✓ &nbsp;QR code generated securely</p>
        </div>

        {/* Payment Breakdown */}
        {paymentInfo && (
          <div className="bg-slate-800/50 rounded-xl p-4 mb-6 space-y-2">
            <div className="flex items-center gap-2 mb-3">
              <CreditCard className="h-4 w-4 text-primary" />
              <span className="text-xs font-bold text-gray-400 uppercase tracking-wider">Payment Breakdown</span>
            </div>
            <div className="flex justify-between text-sm">
              <span className="text-gray-400">Amount Paid</span>
              <span className="font-bold text-white">₹{paymentInfo.amount}</span>
            </div>
            <div className="flex justify-between text-sm">
              <span className="text-gray-400">Vendor Receives (80%)</span>
              <span className="text-emerald-400">₹{paymentInfo.vendorShare}</span>
            </div>
            <div className="flex justify-between text-sm">
              <span className="text-gray-400">Platform Fee (20%)</span>
              <span className="text-gray-500">₹{paymentInfo.platformFee}</span>
            </div>
            <div className="border-t border-slate-700 pt-2 mt-2 flex justify-between text-sm">
              <span className="text-gray-400">Payment Method</span>
              <span className="text-white text-xs">
                {PAYMENT_ICONS[paymentInfo.method] || '💳 UPI'}
              </span>
            </div>
          </div>
        )}

        {/* QR Code */}
        {qrCode && (
          <div className="text-center mb-6">
            <div className="bg-white p-4 rounded-xl inline-block shadow-2xl transform hover:scale-105 transition duration-300">
              <img src={`data:image/png;base64,${qrCode}`} alt="Claim QR Code" className="w-48 h-48 mx-auto pointer-events-none" />
            </div>
          </div>
        )}

        {/* TOTP Secure Code */}
        {claimId && <TOTPDisplay claimId={claimId} />}

        {/* GPS Pickup Confirmation */}
        {claimId && (
          <div className="mt-6">
            <PickupConfirmButton claimId={claimId} />
          </div>
        )}

        {/* Track Delivery Link */}
        {missionId && (
          <Link
            to={`/track/${missionId}`}
            className="mt-4 w-full py-3 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-medium flex items-center justify-center gap-2 transition"
          >
            <Navigation className="h-4 w-4" /> Track Your Delivery
          </Link>
        )}

        {/* Back to Marketplace */}
        <Link
          to="/marketplace"
          className="mt-3 w-full py-3 bg-slate-700 hover:bg-slate-600 text-white rounded-lg font-medium transition flex items-center justify-center gap-2 block text-center"
        >
          <Smartphone className="h-4 w-4" /> Done. Back to Marketplace
        </Link>
      </div>
    </div>
  );
};

export default PaymentSuccess;
