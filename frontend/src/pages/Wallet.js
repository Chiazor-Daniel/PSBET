import React, { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { getDepositPackages, createDeposit, checkPaymentStatus, getTransactions } from '../services/api';
import { toast } from 'sonner';
import axios from 'axios';
import { 
  Wallet,
  Plus,
  CreditCard,
  Gift,
  Loader2,
  Check,
  Clock,
  X,
  ArrowDownLeft,
  ArrowUpRight,
  Copy,
  ExternalLink,
  AlertTriangle
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '../components/ui/dialog';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../components/ui/select';

const API = `${process.env.REACT_APP_BACKEND_URL || 'http://127.0.0.1:8000'}/api`;

const WalletPage = () => {
  const location = useLocation();
  const navigate = useNavigate();
  const { user, refreshUser, token } = useAuth();
  const [packages, setPackages] = useState([]);
  const [transactions, setTransactions] = useState([]);
  const [cryptoDeposits, setCryptoDeposits] = useState([]);
  const [cryptoCurrencies, setCryptoCurrencies] = useState([]);
  const [withdrawals, setWithdrawals] = useState([]);
  const [loading, setLoading] = useState(true);
  const [processingPackage, setProcessingPackage] = useState(null);
  const [checkingPayment, setCheckingPayment] = useState(false);
  const [customAmount, setCustomAmount] = useState('');
  
  // Crypto deposit state
  const [showCryptoDeposit, setShowCryptoDeposit] = useState(false);
  const [cryptoAmount, setCryptoAmount] = useState('');
  const [selectedCrypto, setSelectedCrypto] = useState('');
  const [activeDeposit, setActiveDeposit] = useState(null);
  const [isMockMode, setIsMockMode] = useState(false);
  
  // Withdrawal state
  const [showWithdraw, setShowWithdraw] = useState(false);
  const [withdrawAmount, setWithdrawAmount] = useState('');
  const [withdrawCrypto, setWithdrawCrypto] = useState('');
  const [withdrawAddress, setWithdrawAddress] = useState('');

  useEffect(() => {
    fetchData();
    checkForPaymentReturn();
  }, []);

  const fetchData = async () => {
    try {
      const headers = { Authorization: `Bearer ${token}` };
      const [packagesData, transactionsData] = await Promise.all([
        getDepositPackages(),
        getTransactions()
      ]);
      setPackages(packagesData);
      setTransactions(transactionsData);
      
      // Fetch crypto data
      try {
        const [cryptoRes, depositsRes, withdrawalsRes] = await Promise.all([
          axios.get(`${API}/crypto/currencies`, { headers }),
          axios.get(`${API}/crypto/deposits`, { headers }),
          axios.get(`${API}/crypto/withdrawals`, { headers })
        ]);
        setCryptoCurrencies(cryptoRes.data.currencies || []);
        setIsMockMode(cryptoRes.data.is_mock_mode);
        setCryptoDeposits(depositsRes.data || []);
        setWithdrawals(withdrawalsRes.data || []);
      } catch (err) {
        console.error('Failed to fetch crypto data:', err);
      }
    } catch (error) {
      console.error('Failed to fetch wallet data:', error);
    } finally {
      setLoading(false);
    }
  };

  const checkForPaymentReturn = async () => {
    const params = new URLSearchParams(location.search);
    const sessionId = params.get('session_id');
    
    if (sessionId) {
      setCheckingPayment(true);
      await pollPaymentStatus(sessionId);
      navigate('/wallet', { replace: true });
    }
  };

  const pollPaymentStatus = async (sessionId, attempts = 0) => {
    const maxAttempts = 5;
    
    if (attempts >= maxAttempts) {
      toast.error('Payment verification timed out. Please check your transactions.');
      setCheckingPayment(false);
      return;
    }

    try {
      const status = await checkPaymentStatus(sessionId);
      
      if (status.status === 'paid' || status.payment_status === 'paid') {
        toast.success(`Payment successful! $${status.amount_credited || 'Funds'} added to wallet`);
        await refreshUser();
        await fetchData();
        setCheckingPayment(false);
        return;
      }
      
      if (status.status === 'expired') {
        toast.error('Payment session expired');
        setCheckingPayment(false);
        return;
      }

      setTimeout(() => pollPaymentStatus(sessionId, attempts + 1), 2000);
    } catch (error) {
      console.error('Error checking payment:', error);
      setTimeout(() => pollPaymentStatus(sessionId, attempts + 1), 2000);
    }
  };

  const handleMockDeposit = async (amount = 100) => {
    setLoading(true);
    try {
      const headers = { Authorization: `Bearer ${token}` };
      await axios.post(`${API}/wallet/mock-deposit`, { amount }, { headers });
      toast.success(`Test Funds Added: $${amount.toFixed(2)}`);
      await refreshUser();
      await fetchData();
    } catch (error) {
      toast.error('Failed to add test funds');
    } finally {
      setLoading(false);
    }
  };

  const handleDeposit = async (packageId, paymentMethod = 'card') => {
    // Handle custom amount
    if (packageId === 'custom') {
      const amount = parseFloat(customAmount);
      if (!amount || amount < 5) {
        toast.error('Minimum deposit is $5');
        return;
      }
    }
    
    setProcessingPackage(`${packageId}-${paymentMethod}`);
    try {
      toast.info('Redirecting to payment...');
      
      // For custom amount, pass the amount to the API
      let result;
      if (packageId === 'custom') {
        const headers = { Authorization: `Bearer ${token}` };
        const response = await axios.post(
          `${API}/stripe/create-checkout-custom`,
          { amount: parseFloat(customAmount) },
          { headers }
        );
        result = response.data;
      } else {
        result = await createDeposit(packageId, paymentMethod);
      }
      
      if (result.url) {
        await new Promise(resolve => setTimeout(resolve, 500));
        window.location.href = result.url;
      } else {
        throw new Error('No checkout URL received');
      }
    } catch (error) {
      console.error('Deposit error:', error);
      toast.error(error.response?.data?.detail || 'Failed to initiate deposit. Please try again.');
      setProcessingPackage(null);
    }
  };

  const handleCryptoDeposit = async () => {
    if (!selectedCrypto || !cryptoAmount || parseFloat(cryptoAmount) < 5) {
      toast.error('Minimum deposit is $5');
      return;
    }
    
    setLoading(true);
    try {
      const headers = { Authorization: `Bearer ${token}` };
      const response = await axios.post(
        `${API}/crypto/deposit`,
        { amount: parseFloat(cryptoAmount), currency: selectedCrypto },
        { headers }
      );
      setActiveDeposit(response.data);
      toast.success('Deposit address generated!');
      await fetchData();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to create deposit');
    } finally {
      setLoading(false);
    }
  };

  const handleSimulatePayment = async (depositId) => {
    setLoading(true);
    try {
      const headers = { Authorization: `Bearer ${token}` };
      const response = await axios.post(
        `${API}/crypto/deposit/${depositId}/simulate-payment`,
        {},
        { headers }
      );
      toast.success(response.data.message);
      setActiveDeposit(null);
      setShowCryptoDeposit(false);
      await refreshUser();
      await fetchData();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to simulate payment');
    } finally {
      setLoading(false);
    }
  };

  const handleWithdraw = async () => {
    if (!withdrawCrypto || !withdrawAmount || !withdrawAddress) {
      toast.error('Please fill all fields');
      return;
    }
    
    if (parseFloat(withdrawAmount) > (user?.wallet_balance || 0)) {
      toast.error('Insufficient balance');
      return;
    }
    
    setLoading(true);
    try {
      const headers = { Authorization: `Bearer ${token}` };
      const response = await axios.post(
        `${API}/crypto/withdraw`,
        {
          amount: parseFloat(withdrawAmount),
          currency: withdrawCrypto,
          wallet_address: withdrawAddress
        },
        { headers }
      );
      
      // Check if it was auto-processed or pending
      if (response.data.status === 'processing') {
        toast.success('Withdrawal processing! You will receive your crypto within 5-10 minutes.');
      } else {
        toast.success('Withdrawal request submitted! Processing will begin shortly.');
      }
      
      setShowWithdraw(false);
      setWithdrawAmount('');
      setWithdrawAddress('');
      await refreshUser();
      await fetchData();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to submit withdrawal');
    } finally {
      setLoading(false);
    }
  };

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text);
    toast.success('Copied to clipboard!');
  };

  const getStatusIcon = (status) => {
    if (status === 'paid' || status === 'completed') return <Check className="w-4 h-4 text-green-500" />;
    if (status === 'pending' || status === 'processing' || status === 'initiated') return <Clock className="w-4 h-4 text-yellow-500" />;
    if (status === 'rejected' || status === 'failed') return <X className="w-4 h-4 text-red-500" />;
    return <Clock className="w-4 h-4 text-zinc-500" />;
  };

  if (loading || checkingPayment) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[60vh]">
        <div className="w-8 h-8 border-2 border-[#CCFF00] border-t-transparent rounded-full animate-spin mb-4"></div>
        {checkingPayment && <p className="text-zinc-400">Verifying payment...</p>}
      </div>
    );
  }

  return (
    <div className="space-y-6" data-testid="wallet-page">
      {/* Header */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-black uppercase">
            My <span className="text-[#CCFF00]">Wallet</span>
          </h1>
          <p className="text-zinc-500 mt-1">Manage your funds and transactions</p>
        </div>

        <div className="flex flex-wrap gap-2">
          {/* Test Mode Deposit Button */}
          <Button 
            onClick={() => handleMockDeposit(100)}
            className="bg-[#CCFF00] text-black hover:bg-[#b8e600] font-black border-none"
          >
            <Gift className="w-4 h-4 mr-2" />
            ADD $100 TEST FUNDS
          </Button>

          <Button
            onClick={() => setShowWithdraw(true)}
            variant="outline"
            className="border-[#CCFF00] text-[#CCFF00] hover:bg-[#CCFF00]/10"
            data-testid="withdraw-btn"
          >
            <ArrowUpRight className="w-4 h-4 mr-2" />
            Withdraw
          </Button>
        </div>
      </div>

      {/* Balance Card */}
      <Card className="bg-gradient-to-br from-[#121212] to-[#0A0A0A] border-[#CCFF00]/30">
        <CardContent className="p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-zinc-400 uppercase mb-1">Available Balance</p>
              <p className="font-mono text-5xl font-bold text-[#CCFF00]" data-testid="wallet-balance">
                ${user?.wallet_balance?.toFixed(2) || '0.00'}
              </p>
            </div>
            <div className="w-16 h-16 bg-[#CCFF00]/10 rounded-sm flex items-center justify-center">
              <Wallet className="w-8 h-8 text-[#CCFF00]" />
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Mock Mode Warning */}
      {isMockMode && (
        <Card className="bg-[#FF3B30]/10 border-[#FF3B30]/30">
          <CardContent className="p-4 flex items-start gap-3">
            <AlertTriangle className="w-5 h-5 text-[#FF3B30] flex-shrink-0 mt-0.5" />
            <div>
              <p className="font-bold text-[#FF3B30]">Test Mode Active</p>
              <p className="text-sm text-zinc-400">
                Crypto payments are in mock mode. You can simulate payments for testing. 
                Real payments will be enabled once NOWPayments API keys are configured.
              </p>
            </div>
          </CardContent>
        </Card>
      )}

      <Tabs defaultValue="deposit" className="space-y-6">
        <TabsList className="bg-[#121212] border border-white/10">
          <TabsTrigger value="deposit" className="data-[state=active]:bg-[#CCFF00] data-[state=active]:text-black">
            <Plus className="w-4 h-4 mr-2" />
            Deposit
          </TabsTrigger>
          <TabsTrigger value="crypto" className="data-[state=active]:bg-[#CCFF00] data-[state=active]:text-black">
            <svg className="w-4 h-4 mr-2" viewBox="0 0 24 24" fill="currentColor">
              <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm0 18c-4.41 0-8-3.59-8-8s3.59-8 8-8 8 3.59 8 8-3.59 8-8 8zm.31-8.86c-1.77-.45-2.34-.94-2.34-1.67 0-.84.79-1.43 2.1-1.43 1.38 0 1.9.66 1.94 1.64h1.71c-.05-1.34-.87-2.57-2.49-2.97V5H10.9v1.69c-1.51.32-2.72 1.3-2.72 2.81 0 1.79 1.49 2.69 3.66 3.21 1.95.46 2.34 1.15 2.34 1.87 0 .53-.39 1.39-2.1 1.39-1.6 0-2.23-.72-2.32-1.64H8.04c.1 1.7 1.36 2.66 2.86 2.97V19h2.34v-1.67c1.52-.29 2.72-1.16 2.73-2.77-.01-2.2-1.9-2.96-3.66-3.42z"/>
            </svg>
            Crypto
          </TabsTrigger>
          <TabsTrigger value="history" className="data-[state=active]:bg-[#CCFF00] data-[state=active]:text-black">
            <Clock className="w-4 h-4 mr-2" />
            History
          </TabsTrigger>
        </TabsList>

        {/* Card Deposit Tab */}
        <TabsContent value="deposit" className="space-y-6">
          {/* Custom Amount Input */}
          <Card className="bg-[#121212] border-[#CCFF00]/30">
            <CardContent className="p-5">
              <h3 className="font-bold text-lg mb-4">Custom Amount</h3>
              <div className="flex gap-4 items-end">
                <div className="flex-1 space-y-2">
                  <Label className="text-zinc-400">Enter Amount (min $5)</Label>
                  <div className="relative">
                    <span className="absolute left-3 top-1/2 -translate-y-1/2 text-zinc-500">$</span>
                    <Input
                      type="number"
                      value={customAmount}
                      onChange={(e) => setCustomAmount(e.target.value)}
                      placeholder="Enter amount"
                      min="5"
                      step="0.01"
                      className="pl-8 bg-[#0A0A0A] border-white/10 focus:border-[#CCFF00]"
                      data-testid="custom-amount-input"
                    />
                  </div>
                  {customAmount && parseFloat(customAmount) < 5 && (
                    <p className="text-xs text-[#FF3B30]">Minimum deposit is $5</p>
                  )}
                </div>
                <Button
                  onClick={() => handleDeposit('custom', 'card')}
                  disabled={processingPackage !== null || !customAmount || parseFloat(customAmount) < 5}
                  className="bg-[#CCFF00] text-black font-bold hover:bg-[#B3E600] h-10 px-6"
                  data-testid="deposit-custom-btn"
                >
                  {processingPackage === 'custom-card' ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin mr-2" />
                      Redirecting...
                    </>
                  ) : (
                    <>
                      <CreditCard className="w-4 h-4 mr-2" />
                      Deposit
                    </>
                  )}
                </Button>
              </div>
            </CardContent>
          </Card>

          {/* Quick Amount Packages */}
          <div>
            <h3 className="font-bold text-sm text-zinc-400 mb-3">OR SELECT A PACKAGE</h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              {packages.map((pkg) => (
                <Card 
                  key={pkg.id} 
                  className={`bg-[#121212] border-white/10 hover:border-[#CCFF00]/30 transition-all ${
                    pkg.id === 'premium' ? 'border-[#7000FF]/50' : ''
                  }`}
                >
                  <CardContent className="p-5">
                    {pkg.bonus > 0 && (
                      <div className="flex items-center gap-1 text-[#CCFF00] text-xs mb-3">
                        <Gift className="w-3 h-3" />
                        +${pkg.bonus} BONUS
                      </div>
                    )}
                    <p className="font-mono text-3xl font-bold mb-1">${pkg.amount}</p>
                    <p className="text-sm text-zinc-500 mb-4">
                      {pkg.bonus > 0 ? `Get $${(pkg.amount + pkg.bonus).toFixed(2)} total` : 'No bonus'}
                    </p>
                    
                    <Button
                      onClick={() => handleDeposit(pkg.id, 'card')}
                      disabled={processingPackage !== null}
                      className="w-full bg-[#CCFF00] text-black font-bold hover:bg-[#B3E600]"
                      data-testid={`deposit-card-${pkg.id}`}
                    >
                      {processingPackage === `${pkg.id}-card` ? (
                        <>
                          <Loader2 className="w-4 h-4 animate-spin mr-2" />
                          Redirecting...
                        </>
                      ) : (
                        <>
                          <CreditCard className="w-4 h-4 mr-2" />
                          Pay with Card
                        </>
                      )}
                    </Button>
                  </CardContent>
                </Card>
              ))}
            </div>
          </div>
        </TabsContent>

        {/* Crypto Deposit Tab */}
        <TabsContent value="crypto" className="space-y-6">
          <Card className="bg-[#121212] border-white/10">
            <CardHeader>
              <CardTitle className="text-lg font-bold uppercase">Deposit Crypto</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label className="text-zinc-400">Select Cryptocurrency</Label>
                  <Select value={selectedCrypto} onValueChange={setSelectedCrypto}>
                    <SelectTrigger className="bg-[#0A0A0A] border-white/10" data-testid="crypto-select">
                      <SelectValue placeholder="Choose crypto" />
                    </SelectTrigger>
                    <SelectContent className="bg-[#121212] border-white/10">
                      {cryptoCurrencies.map((crypto) => (
                        <SelectItem key={crypto.id} value={crypto.id}>
                          <span className="flex items-center gap-2">
                            <span className="font-bold">{crypto.symbol}</span>
                            <span className="text-zinc-500">({crypto.network})</span>
                          </span>
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <div className="space-y-2">
                  <Label className="text-zinc-400">Amount (USD)</Label>
                  <Input
                    type="number"
                    min="5"
                    step="1"
                    placeholder="Min $5"
                    value={cryptoAmount}
                    onChange={(e) => setCryptoAmount(e.target.value)}
                    className="bg-[#0A0A0A] border-white/10 focus:border-[#CCFF00]"
                    data-testid="crypto-amount-input"
                  />
                </div>
              </div>
              
              <Button
                onClick={handleCryptoDeposit}
                disabled={!selectedCrypto || !cryptoAmount || loading}
                className="w-full bg-[#00F0FF] text-black font-bold hover:bg-[#00F0FF]/80"
                data-testid="generate-address-btn"
              >
                {loading ? <Loader2 className="w-4 h-4 animate-spin mr-2" /> : null}
                Generate Deposit Address
              </Button>
            </CardContent>
          </Card>

          {/* Active Deposit */}
          {activeDeposit && (
            <Card className="bg-[#00F0FF]/10 border-[#00F0FF]/30">
              <CardHeader>
                <CardTitle className="text-lg font-bold uppercase text-[#00F0FF]">
                  Send {activeDeposit.currency_name}
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="bg-[#0A0A0A] border border-white/10 rounded-sm p-4">
                  <p className="text-xs text-zinc-500 uppercase mb-2">Deposit Address ({activeDeposit.network})</p>
                  <div className="flex items-center gap-2">
                    <code className="flex-1 text-sm break-all font-mono text-[#00F0FF]">
                      {activeDeposit.wallet_address}
                    </code>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => copyToClipboard(activeDeposit.wallet_address)}
                    >
                      <Copy className="w-4 h-4" />
                    </Button>
                  </div>
                </div>
                
                <div className="grid grid-cols-2 gap-4 text-sm">
                  <div>
                    <p className="text-zinc-500">Amount</p>
                    <p className="font-mono text-lg">${activeDeposit.amount}</p>
                  </div>
                  <div>
                    <p className="text-zinc-500">Network</p>
                    <p className="font-bold">{activeDeposit.network}</p>
                  </div>
                </div>

                {activeDeposit.is_mock && (
                  <Button
                    onClick={() => handleSimulatePayment(activeDeposit.deposit_id)}
                    disabled={loading}
                    className="w-full bg-[#CCFF00] text-black font-bold hover:bg-[#B3E600]"
                    data-testid="simulate-payment-btn"
                  >
                    {loading ? <Loader2 className="w-4 h-4 animate-spin mr-2" /> : null}
                    Simulate Payment (Test Mode)
                  </Button>
                )}

                <p className="text-xs text-zinc-500 text-center">
                  Only send {activeDeposit.currency_name} on {activeDeposit.network} network. 
                  Sending other assets may result in permanent loss.
                </p>
              </CardContent>
            </Card>
          )}

          {/* Pending Crypto Deposits */}
          {cryptoDeposits.filter(d => d.status === 'pending').length > 0 && (
            <Card className="bg-[#121212] border-white/10">
              <CardHeader>
                <CardTitle className="text-sm font-bold uppercase text-zinc-500">Pending Deposits</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-2">
                  {cryptoDeposits.filter(d => d.status === 'pending').map((deposit) => (
                    <div
                      key={deposit.id}
                      className="flex items-center justify-between p-3 bg-[#0A0A0A] border border-white/5 rounded-sm"
                    >
                      <div>
                        <p className="font-medium">{deposit.currency_name}</p>
                        <p className="text-xs text-zinc-500 font-mono">{deposit.wallet_address?.slice(0, 20)}...</p>
                      </div>
                      <div className="text-right">
                        <p className="font-mono text-[#00F0FF]">${deposit.amount}</p>
                        <p className="text-xs text-yellow-500">Waiting...</p>
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        {/* History Tab */}
        <TabsContent value="history">
          <Card className="bg-[#121212] border-white/10">
            <CardHeader>
              <CardTitle className="text-lg font-bold uppercase">Transaction History</CardTitle>
            </CardHeader>
            <CardContent>
              {transactions.length === 0 && cryptoDeposits.length === 0 && withdrawals.length === 0 ? (
                <div className="text-center py-12">
                  <Wallet className="w-16 h-16 text-zinc-600 mx-auto mb-4" />
                  <p className="text-zinc-500">No transactions yet</p>
                </div>
              ) : (
                <div className="space-y-3">
                  {/* Card Deposits */}
                  {transactions.map((tx) => (
                    <div
                      key={tx.id}
                      className="flex items-center justify-between p-4 bg-[#0A0A0A] border border-white/5 rounded-sm"
                    >
                      <div className="flex items-center gap-3">
                        <div className="w-10 h-10 bg-[#CCFF00]/10 rounded-sm flex items-center justify-center">
                          <ArrowDownLeft className="w-5 h-5 text-[#CCFF00]" />
                        </div>
                        <div>
                          <p className="font-medium">Card Deposit</p>
                          <p className="text-xs text-zinc-500">
                            {new Date(tx.created_at).toLocaleString()}
                          </p>
                        </div>
                      </div>
                      <div className="flex items-center gap-3">
                        <div className="text-right">
                          <p className="font-mono text-[#CCFF00]">
                            +${(tx.amount + (tx.bonus || 0)).toFixed(2)}
                          </p>
                          <p className="text-xs text-zinc-500 capitalize">
                            {tx.payment_status || tx.status}
                          </p>
                        </div>
                        {getStatusIcon(tx.payment_status || tx.status)}
                      </div>
                    </div>
                  ))}
                  
                  {/* Crypto Deposits */}
                  {cryptoDeposits.map((deposit) => (
                    <div
                      key={deposit.id}
                      className="flex items-center justify-between p-4 bg-[#0A0A0A] border border-white/5 rounded-sm"
                    >
                      <div className="flex items-center gap-3">
                        <div className="w-10 h-10 bg-[#00F0FF]/10 rounded-sm flex items-center justify-center">
                          <ArrowDownLeft className="w-5 h-5 text-[#00F0FF]" />
                        </div>
                        <div>
                          <p className="font-medium">Crypto Deposit ({deposit.currency_name})</p>
                          <p className="text-xs text-zinc-500">
                            {new Date(deposit.created_at).toLocaleString()}
                          </p>
                        </div>
                      </div>
                      <div className="flex items-center gap-3">
                        <div className="text-right">
                          <p className="font-mono text-[#00F0FF]">+${deposit.amount.toFixed(2)}</p>
                          <p className="text-xs text-zinc-500 capitalize">{deposit.status}</p>
                        </div>
                        {getStatusIcon(deposit.status)}
                      </div>
                    </div>
                  ))}
                  
                  {/* Withdrawals */}
                  {withdrawals.map((withdrawal) => (
                    <div
                      key={withdrawal.id}
                      className="flex items-center justify-between p-4 bg-[#0A0A0A] border border-white/5 rounded-sm"
                    >
                      <div className="flex items-center gap-3">
                        <div className="w-10 h-10 bg-[#FF3B30]/10 rounded-sm flex items-center justify-center">
                          <ArrowUpRight className="w-5 h-5 text-[#FF3B30]" />
                        </div>
                        <div>
                          <p className="font-medium">Withdrawal ({withdrawal.currency_name})</p>
                          <p className="text-xs text-zinc-500">
                            {new Date(withdrawal.created_at).toLocaleString()}
                          </p>
                        </div>
                      </div>
                      <div className="flex items-center gap-3">
                        <div className="text-right">
                          <p className="font-mono text-[#FF3B30]">-${withdrawal.amount.toFixed(2)}</p>
                          <p className="text-xs text-zinc-500 capitalize">{withdrawal.status}</p>
                        </div>
                        {getStatusIcon(withdrawal.status)}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>

      {/* Withdraw Dialog */}
      <Dialog open={showWithdraw} onOpenChange={setShowWithdraw}>
        <DialogContent className="bg-[#121212] border-white/10">
          <DialogHeader>
            <DialogTitle className="text-xl font-bold uppercase">Withdraw Crypto</DialogTitle>
            <DialogDescription className="text-zinc-500">
              Withdrawals are processed within 24 hours.
            </DialogDescription>
          </DialogHeader>
          
          <div className="space-y-4">
            <div className="space-y-2">
              <Label className="text-zinc-400">Cryptocurrency</Label>
              <Select value={withdrawCrypto} onValueChange={setWithdrawCrypto}>
                <SelectTrigger className="bg-[#0A0A0A] border-white/10">
                  <SelectValue placeholder="Select crypto" />
                </SelectTrigger>
                <SelectContent className="bg-[#121212] border-white/10">
                  {cryptoCurrencies.map((crypto) => (
                    <SelectItem key={crypto.id} value={crypto.id}>
                      {crypto.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            
            <div className="space-y-2">
              <Label className="text-zinc-400">Amount (USD)</Label>
              <Input
                type="number"
                min="5"
                step="1"
                placeholder="Min $5"
                value={withdrawAmount}
                onChange={(e) => setWithdrawAmount(e.target.value)}
                className="bg-[#0A0A0A] border-white/10 focus:border-[#CCFF00]"
              />
              <p className="text-xs text-zinc-500">
                Available: <span className="text-[#CCFF00]">${user?.wallet_balance?.toFixed(2)}</span>
              </p>
            </div>
            
            <div className="space-y-2">
              <Label className="text-zinc-400">Your Wallet Address</Label>
              <Input
                type="text"
                placeholder={withdrawCrypto === 'usdt_trc20' ? 'T...' : '0x...'}
                value={withdrawAddress}
                onChange={(e) => setWithdrawAddress(e.target.value)}
                className="bg-[#0A0A0A] border-white/10 focus:border-[#CCFF00] font-mono"
              />
              <p className="text-xs text-zinc-500">
                {withdrawCrypto === 'usdt_trc20' && 'TRC20 addresses start with T'}
                {withdrawCrypto === 'usdc_bep20' && 'BEP20 addresses start with 0x'}
              </p>
            </div>
          </div>

          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => setShowWithdraw(false)}
              className="border-white/20"
            >
              Cancel
            </Button>
            <Button
              onClick={handleWithdraw}
              disabled={loading || !withdrawCrypto || !withdrawAmount || !withdrawAddress}
              className="bg-[#CCFF00] text-black hover:bg-[#B3E600]"
            >
              {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Submit Withdrawal'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default WalletPage;
