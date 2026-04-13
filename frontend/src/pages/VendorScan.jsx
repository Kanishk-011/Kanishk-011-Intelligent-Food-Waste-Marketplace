import React, { useState } from 'react';
import { api } from '../api/client';
import { Shield, CheckCircle, XCircle, Loader, QrCode, Hash } from 'lucide-react';

const VendorScan = () => {
  const [claimId, setClaimId] = useState('');
  const [totpCode, setTotpCode] = useState('');
  const [verifying, setVerifying] = useState(false);
  const [result, setResult] = useState(null);

  const handleVerify = async (e) => {
    e.preventDefault();
    if (!claimId || !totpCode || totpCode.length !== 6) {
      alert('Please enter a valid Claim ID and 6-digit code.');
      return;
    }

    setVerifying(true);
    setResult(null);
    try {
      const res = await api.post('/verification/scan', {
        claim_id: parseInt(claimId),
        totp_code: totpCode,
      });
      setResult(res.data);
    } catch (e) {
      setResult({
        verified: false,
        message: e.response?.data?.detail || 'Verification failed. Please try again.',
      });
    }
    setVerifying(false);
  };

  const resetForm = () => {
    setClaimId('');
    setTotpCode('');
    setResult(null);
  };

  return (
    <div className="flex justify-center items-center min-h-[80vh] animate-fade-in p-4">
      <div className="glass-card max-w-md w-full">
        {/* Header */}
        <div className="text-center mb-6">
          <div className="mx-auto w-16 h-16 bg-primary/20 text-primary rounded-full flex items-center justify-center mb-4">
            <Shield className="h-8 w-8" />
          </div>
          <h2 className="text-2xl font-bold text-white">Verify Pickup Code</h2>
          <p className="text-gray-400 text-sm mt-2">
            Enter the consumer's Claim ID and their rotating 6-digit code to verify the pickup.
          </p>
        </div>

        {!result ? (
          <form onSubmit={handleVerify} className="space-y-4">
            {/* Claim ID Input */}
            <div>
              <label className="input-label">Claim ID</label>
              <div className="relative">
                <Hash className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-500" />
                <input
                  type="number"
                  value={claimId}
                  onChange={(e) => setClaimId(e.target.value)}
                  placeholder="e.g. 42"
                  className="input-field pl-10"
                  required
                  min="1"
                />
              </div>
            </div>

            {/* TOTP Code Input */}
            <div>
              <label className="input-label">6-Digit Verification Code</label>
              <div className="relative">
                <QrCode className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-500" />
                <input
                  type="text"
                  inputMode="numeric"
                  pattern="[0-9]*"
                  maxLength={6}
                  value={totpCode}
                  onChange={(e) => setTotpCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
                  placeholder="• • • • • •"
                  className="input-field pl-10 text-center text-2xl tracking-[0.5em] font-mono"
                  required
                />
              </div>
              <p className="text-xs text-gray-500 mt-1">This code changes every 30 seconds on the consumer's app.</p>
            </div>

            <button
              type="submit"
              disabled={verifying || totpCode.length !== 6}
              className="btn-primary w-full mt-4"
            >
              {verifying ? (
                <span className="flex items-center gap-2"><Loader className="animate-spin h-4 w-4" /> Verifying...</span>
              ) : (
                <span className="flex items-center gap-2"><Shield className="h-4 w-4" /> Verify Code</span>
              )}
            </button>
          </form>
        ) : (
          <div className="text-center animate-fade-in">
            {result.verified ? (
              <>
                <div className="mx-auto w-20 h-20 bg-emerald-500/20 rounded-full flex items-center justify-center mb-4 animate-pulse-glow"
                  style={{ '--glow-primary': 'rgba(16, 185, 129, 0.25)' }}>
                  <CheckCircle className="h-12 w-12 text-emerald-400" />
                </div>
                <h3 className="text-2xl font-bold text-emerald-400 mb-2">Verified! ✅</h3>
                <p className="text-gray-300 mb-1">{result.consumer_name && `Consumer: ${result.consumer_name}`}</p>
                <p className="text-gray-400 text-sm mb-6">{result.message}</p>
              </>
            ) : (
              <>
                <div className="mx-auto w-20 h-20 bg-red-500/20 rounded-full flex items-center justify-center mb-4">
                  <XCircle className="h-12 w-12 text-red-400" />
                </div>
                <h3 className="text-2xl font-bold text-red-400 mb-2">Invalid Code</h3>
                <p className="text-gray-400 text-sm mb-6">{result.message}</p>
              </>
            )}

            <button onClick={resetForm} className="btn-secondary w-full">
              Verify Another Code
            </button>
          </div>
        )}
      </div>
    </div>
  );
};

export default VendorScan;
