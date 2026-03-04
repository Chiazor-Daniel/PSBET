import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { toast } from 'sonner';
import { 
  Shield,
  Users,
  Swords,
  DollarSign,
  AlertTriangle,
  Check,
  X,
  Eye,
  Loader2,
  LogOut,
  TrendingUp,
  Trophy,
  ArrowUpRight,
  ArrowDownLeft,
  Wallet,
  RefreshCw
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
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

const AdminDashboard = () => {
  const navigate = useNavigate();
  const [isLoggedIn, setIsLoggedIn] = useState(false);
  const [adminSecret, setAdminSecret] = useState('');
  const [adminToken, setAdminToken] = useState('');
  const [loading, setLoading] = useState(false);
  const [stats, setStats] = useState(null);
  const [disputes, setDisputes] = useState([]);
  const [withdrawals, setWithdrawals] = useState([]);
  const [cryptoDeposits, setCryptoDeposits] = useState([]);
  const [earnings, setEarnings] = useState([]);
  const [users, setUsers] = useState([]);
  const [selectedDispute, setSelectedDispute] = useState(null);
  const [showResolveDialog, setShowResolveDialog] = useState(false);
  const [winnerId, setWinnerId] = useState('');
  const [adminNotes, setAdminNotes] = useState('');
  
  // Admin wallet & withdrawal state
  const [earningsSummary, setEarningsSummary] = useState(null);
  const [walletSettings, setWalletSettings] = useState({ usdt_trc20_address: '', usdc_bep20_address: '' });
  const [adminWithdrawals, setAdminWithdrawals] = useState([]);
  const [showWithdrawDialog, setShowWithdrawDialog] = useState(false);
  const [showWalletDialog, setShowWalletDialog] = useState(false);
  const [withdrawAmount, setWithdrawAmount] = useState('');
  const [withdrawCurrency, setWithdrawCurrency] = useState('usdt_trc20');

  const handleLogin = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const response = await axios.post(`${API}/admin/login`, { secret: adminSecret });
      setAdminToken(response.data.access_token);
      localStorage.setItem('adminToken', response.data.access_token);
      setIsLoggedIn(true);
      toast.success('Admin logged in');
      await fetchAllData(response.data.access_token);
    } catch (error) {
      toast.error('Invalid admin secret');
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('adminToken');
    setAdminToken('');
    setIsLoggedIn(false);
  };

  useEffect(() => {
    const savedToken = localStorage.getItem('adminToken');
    if (savedToken) {
      setAdminToken(savedToken);
      setIsLoggedIn(true);
      fetchAllData(savedToken);
    }
  }, []);

  const fetchAllData = async (token) => {
    setLoading(true);
    try {
      const headers = { Authorization: `Bearer ${token}` };
      const [statsRes, disputesRes, earningsRes, usersRes, withdrawalsRes, depositsRes, summaryRes, walletRes, adminWithdrawalsRes] = await Promise.all([
        axios.get(`${API}/admin/stats`, { headers }),
        axios.get(`${API}/admin/disputes`, { headers }),
        axios.get(`${API}/admin/earnings`, { headers }),
        axios.get(`${API}/admin/users`, { headers }),
        axios.get(`${API}/admin/crypto/withdrawals`, { headers }),
        axios.get(`${API}/admin/crypto/deposits`, { headers }),
        axios.get(`${API}/admin/earnings/summary`, { headers }),
        axios.get(`${API}/admin/wallet-settings`, { headers }),
        axios.get(`${API}/admin/withdrawals`, { headers })
      ]);
      setStats(statsRes.data);
      setDisputes(disputesRes.data);
      setEarnings(earningsRes.data);
      setUsers(usersRes.data);
      setWithdrawals(withdrawalsRes.data || []);
      setCryptoDeposits(depositsRes.data || []);
      setEarningsSummary(summaryRes.data);
      setWalletSettings(walletRes.data || { usdt_trc20_address: '', usdc_bep20_address: '' });
      setAdminWithdrawals(adminWithdrawalsRes.data || []);
    } catch (error) {
      console.error('Failed to fetch admin data:', error);
      if (error.response?.status === 401 || error.response?.status === 403) {
        handleLogout();
        toast.error('Session expired, please login again');
      }
    } finally {
      setLoading(false);
    }
  };

  const handleSaveWalletSettings = async () => {
    setLoading(true);
    try {
      const headers = { Authorization: `Bearer ${adminToken}` };
      const params = new URLSearchParams();
      if (walletSettings.usdt_trc20_address) params.append('usdt_trc20_address', walletSettings.usdt_trc20_address);
      if (walletSettings.usdc_bep20_address) params.append('usdc_bep20_address', walletSettings.usdc_bep20_address);
      
      await axios.post(`${API}/admin/wallet-settings?${params}`, {}, { headers });
      toast.success('Wallet settings saved!');
      setShowWalletDialog(false);
      await fetchAllData(adminToken);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to save wallet settings');
    } finally {
      setLoading(false);
    }
  };

  const handleAdminWithdraw = async () => {
    if (!withdrawAmount || parseFloat(withdrawAmount) < 5) {
      toast.error('Minimum withdrawal is $5');
      return;
    }
    setLoading(true);
    try {
      const headers = { Authorization: `Bearer ${adminToken}` };
      const response = await axios.post(
        `${API}/admin/withdraw?amount=${withdrawAmount}&currency=${withdrawCurrency}`,
        {},
        { headers }
      );
      toast.success(response.data.message);
      setShowWithdrawDialog(false);
      setWithdrawAmount('');
      await fetchAllData(adminToken);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to create withdrawal');
    } finally {
      setLoading(false);
    }
  };

  const handleCompleteAdminWithdrawal = async (withdrawalId) => {
    const txHash = prompt('Enter transaction hash (after you sent the crypto):');
    setLoading(true);
    try {
      const headers = { Authorization: `Bearer ${adminToken}` };
      await axios.post(
        `${API}/admin/withdrawals/${withdrawalId}/complete?tx_hash=${txHash || ''}`,
        {},
        { headers }
      );
      toast.success('Withdrawal marked as completed');
      await fetchAllData(adminToken);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to complete withdrawal');
    } finally {
      setLoading(false);
    }
  };

  const handleVerifyDeposit = async (depositId) => {
    setLoading(true);
    try {
      const headers = { Authorization: `Bearer ${adminToken}` };
      const response = await axios.post(
        `${API}/admin/crypto/deposits/${depositId}/verify`,
        {},
        { headers }
      );
      toast.success(response.data.message);
      await fetchAllData(adminToken);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to verify deposit');
    } finally {
      setLoading(false);
    }
  };

  const handleProcessWithdrawal = async (withdrawalId) => {
    const txHash = prompt('Enter transaction hash (optional):');
    setLoading(true);
    try {
      const headers = { Authorization: `Bearer ${adminToken}` };
      await axios.post(
        `${API}/admin/crypto/withdrawals/${withdrawalId}/process?tx_hash=${txHash || ''}`,
        {},
        { headers }
      );
      toast.success('Withdrawal marked as completed');
      await fetchAllData(adminToken);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to process withdrawal');
    } finally {
      setLoading(false);
    }
  };

  const handleRejectWithdrawal = async (withdrawalId) => {
    const reason = prompt('Enter rejection reason:');
    if (!reason) return;
    
    setLoading(true);
    try {
      const headers = { Authorization: `Bearer ${adminToken}` };
      await axios.post(
        `${API}/admin/crypto/withdrawals/${withdrawalId}/reject?reason=${encodeURIComponent(reason)}`,
        {},
        { headers }
      );
      toast.success('Withdrawal rejected and refunded');
      await fetchAllData(adminToken);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to reject withdrawal');
    } finally {
      setLoading(false);
    }
  };

  const handleViewDispute = async (disputeId) => {
    try {
      const headers = { Authorization: `Bearer ${adminToken}` };
      const response = await axios.get(`${API}/admin/disputes/${disputeId}`, { headers });
      setSelectedDispute(response.data);
      setShowResolveDialog(true);
    } catch (error) {
      toast.error('Failed to load dispute details');
    }
  };

  const handleResolveDispute = async () => {
    if (!winnerId || !adminNotes) {
      toast.error('Please select winner and add notes');
      return;
    }
    setLoading(true);
    try {
      const headers = { Authorization: `Bearer ${adminToken}` };
      await axios.post(
        `${API}/admin/disputes/${selectedDispute.dispute.id}/resolve`,
        { winner_id: winnerId, admin_notes: adminNotes },
        { headers }
      );
      toast.success('Dispute resolved successfully');
      setShowResolveDialog(false);
      setSelectedDispute(null);
      setWinnerId('');
      setAdminNotes('');
      await fetchAllData(adminToken);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to resolve dispute');
    } finally {
      setLoading(false);
    }
  };

  const totalEarnings = earnings.reduce((sum, e) => sum + e.amount, 0);

  if (!isLoggedIn) {
    return (
      <div className="min-h-screen bg-[#050505] grid-pattern flex items-center justify-center px-4" data-testid="admin-login-page">
        <Card className="w-full max-w-md bg-[#121212] border-white/10">
          <CardHeader>
            <CardTitle className="text-2xl font-bold uppercase text-center flex items-center justify-center gap-2">
              <Shield className="w-6 h-6 text-[#CCFF00]" />
              Admin Login
            </CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleLogin} className="space-y-4">
              <div className="space-y-2">
                <Label className="text-zinc-400">Admin Secret</Label>
                <Input
                  type="password"
                  value={adminSecret}
                  onChange={(e) => setAdminSecret(e.target.value)}
                  placeholder="Enter admin secret"
                  className="bg-[#0A0A0A] border-white/10 focus:border-[#CCFF00]"
                  data-testid="admin-secret-input"
                />
              </div>
              <Button
                type="submit"
                disabled={loading}
                className="w-full bg-[#CCFF00] text-black font-bold hover:bg-[#B3E600]"
                data-testid="admin-login-btn"
              >
                {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Login'}
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#050505] grid-pattern" data-testid="admin-dashboard">
      {/* Header */}
      <div className="bg-[#121212] border-b border-white/10">
        <div className="max-w-7xl mx-auto px-4 py-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Shield className="w-6 h-6 text-[#CCFF00]" />
            <span className="font-bold text-xl">PSBET Admin</span>
          </div>
          <Button
            variant="outline"
            onClick={handleLogout}
            className="border-white/20"
          >
            <LogOut className="w-4 h-4 mr-2" />
            Logout
          </Button>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-4 py-8 space-y-8">
        {/* Stats */}
        {stats && (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <Card className="bg-[#121212] border-white/10">
              <CardContent className="p-4">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 bg-[#CCFF00]/10 rounded-sm flex items-center justify-center">
                    <DollarSign className="w-5 h-5 text-[#CCFF00]" />
                  </div>
                  <div>
                    <p className="text-xs text-zinc-500 uppercase">Platform Earnings</p>
                    <p className="font-mono text-xl font-bold text-[#CCFF00]">
                      ${stats.total_platform_earnings?.toFixed(2) || '0.00'}
                    </p>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card className="bg-[#121212] border-white/10">
              <CardContent className="p-4">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 bg-[#7000FF]/10 rounded-sm flex items-center justify-center">
                    <TrendingUp className="w-5 h-5 text-[#7000FF]" />
                  </div>
                  <div>
                    <p className="text-xs text-zinc-500 uppercase">Total Volume</p>
                    <p className="font-mono text-xl font-bold">
                      ${stats.total_betting_volume?.toFixed(0) || '0'}
                    </p>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card className="bg-[#121212] border-white/10">
              <CardContent className="p-4">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 bg-[#00F0FF]/10 rounded-sm flex items-center justify-center">
                    <Users className="w-5 h-5 text-[#00F0FF]" />
                  </div>
                  <div>
                    <p className="text-xs text-zinc-500 uppercase">Total Users</p>
                    <p className="font-mono text-xl font-bold">{stats.total_users}</p>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card className="bg-[#121212] border-white/10">
              <CardContent className="p-4">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 bg-[#FF3B30]/10 rounded-sm flex items-center justify-center">
                    <AlertTriangle className="w-5 h-5 text-[#FF3B30]" />
                  </div>
                  <div>
                    <p className="text-xs text-zinc-500 uppercase">Pending Disputes</p>
                    <p className="font-mono text-xl font-bold text-[#FF3B30]">
                      {stats.pending_disputes}
                    </p>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        )}

        <Tabs defaultValue="deposits" className="space-y-6">
          <TabsList className="bg-[#121212] border border-white/10 flex-wrap">
            <TabsTrigger value="deposits" className="data-[state=active]:bg-[#CCFF00] data-[state=active]:text-black">
              <ArrowDownLeft className="w-4 h-4 mr-2" />
              Deposits ({cryptoDeposits.filter(d => d.status === 'pending' && !d.payment_id?.startsWith('mock')).length})
            </TabsTrigger>
            <TabsTrigger value="withdrawals" className="data-[state=active]:bg-[#CCFF00] data-[state=active]:text-black">
              <ArrowUpRight className="w-4 h-4 mr-2" />
              Withdrawals ({withdrawals.filter(w => w.status === 'pending').length})
            </TabsTrigger>
            <TabsTrigger value="disputes" className="data-[state=active]:bg-[#CCFF00] data-[state=active]:text-black">
              <AlertTriangle className="w-4 h-4 mr-2" />
              Disputes ({disputes.filter(d => d.status === 'pending').length})
            </TabsTrigger>
            <TabsTrigger value="earnings" className="data-[state=active]:bg-[#CCFF00] data-[state=active]:text-black">
              <DollarSign className="w-4 h-4 mr-2" />
              Earnings
            </TabsTrigger>
            <TabsTrigger value="users" className="data-[state=active]:bg-[#CCFF00] data-[state=active]:text-black">
              <Users className="w-4 h-4 mr-2" />
              Users
            </TabsTrigger>
          </TabsList>

          {/* Crypto Deposits Tab */}
          <TabsContent value="deposits">
            <Card className="bg-[#121212] border-white/10">
              <CardHeader className="flex flex-row items-center justify-between">
                <CardTitle className="text-lg font-bold uppercase">Crypto Deposits</CardTitle>
                <Button
                  onClick={() => fetchAllData(adminToken)}
                  variant="outline"
                  size="sm"
                  className="border-white/20"
                >
                  <RefreshCw className="w-4 h-4 mr-2" />
                  Refresh
                </Button>
              </CardHeader>
              <CardContent>
                {cryptoDeposits.filter(d => !d.payment_id?.startsWith('mock')).length === 0 ? (
                  <p className="text-center text-zinc-500 py-8">No crypto deposits yet</p>
                ) : (
                  <div className="space-y-4">
                    {/* Pending Deposits */}
                    <h3 className="text-sm font-bold uppercase text-yellow-500">Pending Verification</h3>
                    {cryptoDeposits.filter(d => d.status === 'pending' && !d.payment_id?.startsWith('mock')).length === 0 ? (
                      <p className="text-zinc-500 text-sm py-2">No pending deposits</p>
                    ) : (
                      cryptoDeposits.filter(d => d.status === 'pending' && !d.payment_id?.startsWith('mock')).map((deposit) => (
                        <div
                          key={deposit.id}
                          className="bg-[#0A0A0A] border border-yellow-500/30 rounded-sm p-4"
                        >
                          <div className="flex items-start justify-between mb-3">
                            <div>
                              <p className="font-bold text-[#00F0FF]">{deposit.currency_name}</p>
                              <p className="text-xs text-zinc-500">Payment ID: {deposit.payment_id}</p>
                            </div>
                            <div className="text-right">
                              <p className="font-mono text-xl text-[#CCFF00]">${deposit.amount}</p>
                              <p className="text-xs text-yellow-500">Pending</p>
                            </div>
                          </div>
                          <div className="bg-[#121212] p-3 rounded-sm mb-3">
                            <p className="text-xs text-zinc-500 mb-1">Wallet Address</p>
                            <code className="text-xs font-mono break-all text-[#00F0FF]">
                              {deposit.wallet_address}
                            </code>
                          </div>
                          <div className="flex items-center justify-between">
                            <p className="text-xs text-zinc-500">
                              {new Date(deposit.created_at).toLocaleString()}
                            </p>
                            <Button
                              onClick={() => handleVerifyDeposit(deposit.id)}
                              disabled={loading}
                              className="bg-[#CCFF00] text-black font-bold hover:bg-[#B3E600]"
                            >
                              {loading ? <Loader2 className="w-4 h-4 animate-spin mr-2" /> : <Check className="w-4 h-4 mr-2" />}
                              Verify & Credit
                            </Button>
                          </div>
                        </div>
                      ))
                    )}

                    {/* Completed Deposits */}
                    <h3 className="text-sm font-bold uppercase text-green-500 mt-6">Completed</h3>
                    {cryptoDeposits.filter(d => d.status === 'completed' && !d.payment_id?.startsWith('mock')).length === 0 ? (
                      <p className="text-zinc-500 text-sm py-2">No completed deposits</p>
                    ) : (
                      <div className="space-y-2">
                        {cryptoDeposits.filter(d => d.status === 'completed' && !d.payment_id?.startsWith('mock')).map((deposit) => (
                          <div
                            key={deposit.id}
                            className="flex items-center justify-between p-3 bg-[#0A0A0A] border border-white/5 rounded-sm"
                          >
                            <div>
                              <p className="text-sm">{deposit.currency_name}</p>
                              <p className="text-xs text-zinc-500">{deposit.wallet_address?.slice(0, 20)}...</p>
                            </div>
                            <div className="text-right">
                              <p className="font-mono text-sm text-[#CCFF00]">${deposit.amount}</p>
                              <p className="text-xs text-green-500">Completed</p>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          {/* Disputes Tab */}
          <TabsContent value="disputes">
            <Card className="bg-[#121212] border-white/10">
              <CardHeader>
                <CardTitle className="text-lg font-bold uppercase">Pending Disputes</CardTitle>
              </CardHeader>
              <CardContent>
                {disputes.filter(d => d.status === 'pending').length === 0 ? (
                  <p className="text-center text-zinc-500 py-8">No pending disputes</p>
                ) : (
                  <div className="space-y-4">
                    {disputes.filter(d => d.status === 'pending').map((dispute) => (
                      <div
                        key={dispute.id}
                        className="bg-[#0A0A0A] border border-white/10 rounded-sm p-4"
                      >
                        <div className="flex items-start justify-between mb-3">
                          <div>
                            <p className="font-bold">Dispute #{dispute.id.slice(0, 8)}</p>
                            <p className="text-xs text-zinc-500">
                              {new Date(dispute.created_at).toLocaleString()}
                            </p>
                          </div>
                          <Button
                            onClick={() => handleViewDispute(dispute.id)}
                            className="bg-[#CCFF00] text-black font-bold hover:bg-[#B3E600]"
                          >
                            <Eye className="w-4 h-4 mr-2" />
                            Review
                          </Button>
                        </div>
                        <p className="text-sm text-zinc-400">{dispute.reason}</p>
                      </div>
                    ))}
                  </div>
                )}

                {/* Resolved Disputes */}
                {disputes.filter(d => d.status === 'resolved').length > 0 && (
                  <div className="mt-8">
                    <h3 className="text-sm font-bold uppercase text-zinc-500 mb-4">Resolved Disputes</h3>
                    <div className="space-y-2">
                      {disputes.filter(d => d.status === 'resolved').map((dispute) => (
                        <div
                          key={dispute.id}
                          className="bg-[#0A0A0A] border border-white/5 rounded-sm p-3 flex items-center justify-between"
                        >
                          <div>
                            <p className="text-sm">#{dispute.id.slice(0, 8)}</p>
                            <p className="text-xs text-zinc-500">{dispute.resolution}</p>
                          </div>
                          <Check className="w-5 h-5 text-green-500" />
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          {/* Withdrawals Tab */}
          <TabsContent value="withdrawals">
            <Card className="bg-[#121212] border-white/10">
              <CardHeader>
                <CardTitle className="text-lg font-bold uppercase">Crypto Withdrawals</CardTitle>
              </CardHeader>
              <CardContent>
                {/* Important Warning */}
                <div className="bg-[#FF3B30]/10 border border-[#FF3B30]/30 rounded-sm p-4 mb-6">
                  <p className="text-[#FF3B30] font-bold text-sm mb-1">⚠️ IMPORTANT - Manual Process</p>
                  <p className="text-xs text-zinc-300">
                    You must <strong>manually send the cryptocurrency</strong> to the user's wallet address BEFORE clicking "Mark as Sent". 
                    The system does NOT auto-send crypto. Copy the wallet address, send from your exchange/wallet, then confirm here.
                  </p>
                </div>

                {withdrawals.filter(w => w.status === 'pending').length === 0 ? (
                  <p className="text-center text-zinc-500 py-8">No pending withdrawals</p>
                ) : (
                  <div className="space-y-4">
                    {withdrawals.filter(w => w.status === 'pending').map((withdrawal) => (
                      <div
                        key={withdrawal.id}
                        className="bg-[#0A0A0A] border border-[#CCFF00]/30 rounded-sm p-4"
                      >
                        <div className="flex items-start justify-between mb-3">
                          <div>
                            <p className="font-bold">{withdrawal.username}</p>
                            <p className="text-sm text-[#00F0FF]">{withdrawal.currency_name}</p>
                          </div>
                          <p className="font-mono text-xl text-[#CCFF00]">${withdrawal.amount}</p>
                        </div>
                        <div className="bg-[#121212] p-3 rounded-sm mb-3">
                          <p className="text-xs text-zinc-500 mb-1">Send {withdrawal.currency_name} to this address:</p>
                          <code className="text-sm font-mono break-all text-[#00F0FF] select-all">
                            {withdrawal.wallet_address}
                          </code>
                          <button 
                            onClick={() => {
                              navigator.clipboard.writeText(withdrawal.wallet_address);
                              toast.success('Address copied!');
                            }}
                            className="ml-2 text-xs text-zinc-400 hover:text-white"
                          >
                            [Copy]
                          </button>
                        </div>
                        <div className="bg-yellow-500/10 border border-yellow-500/30 rounded-sm p-2 mb-3">
                          <p className="text-xs text-yellow-500">
                            ✓ Step 1: Copy address above<br/>
                            ✓ Step 2: Send ${withdrawal.amount} {withdrawal.currency_name} from your wallet<br/>
                            ✓ Step 3: Click "Mark as Sent" below
                          </p>
                        </div>
                        <div className="flex gap-2">
                          <Button
                            onClick={() => handleProcessWithdrawal(withdrawal.id)}
                            disabled={loading}
                            className="flex-1 bg-[#CCFF00] text-black font-bold hover:bg-[#B3E600]"
                          >
                            <Check className="w-4 h-4 mr-2" />
                            Mark as Sent
                          </Button>
                          <Button
                            onClick={() => handleRejectWithdrawal(withdrawal.id)}
                            disabled={loading}
                            variant="outline"
                            className="border-[#FF3B30] text-[#FF3B30] hover:bg-[#FF3B30]/10"
                          >
                            <X className="w-4 h-4 mr-2" />
                            Reject & Refund
                          </Button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}

                {/* Completed Withdrawals */}
                {withdrawals.filter(w => w.status !== 'pending').length > 0 && (
                  <div className="mt-8">
                    <h3 className="text-sm font-bold uppercase text-zinc-500 mb-4">Processed Withdrawals</h3>
                    <div className="space-y-2">
                      {withdrawals.filter(w => w.status !== 'pending').map((withdrawal) => (
                        <div
                          key={withdrawal.id}
                          className="flex items-center justify-between p-3 bg-[#0A0A0A] border border-white/5 rounded-sm"
                        >
                          <div>
                            <p className="text-sm">{withdrawal.username} - {withdrawal.currency_name}</p>
                            <p className="text-xs text-zinc-500">{withdrawal.wallet_address?.slice(0, 20)}...</p>
                          </div>
                          <div className="text-right">
                            <p className="font-mono text-sm">${withdrawal.amount}</p>
                            <p className={`text-xs ${withdrawal.status === 'completed' ? 'text-green-500' : 'text-red-500'}`}>
                              {withdrawal.status}
                            </p>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          {/* Earnings Tab */}
          <TabsContent value="earnings">
            <div className="space-y-6">
              {/* Earnings Summary Cards */}
              {earningsSummary && (
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <Card className="bg-[#121212] border-white/10">
                    <CardContent className="p-4">
                      <p className="text-xs text-zinc-500 uppercase mb-1">Total Earnings</p>
                      <p className="font-mono text-2xl font-bold text-[#CCFF00]">
                        ${earningsSummary.total_earnings?.toFixed(2) || '0.00'}
                      </p>
                    </CardContent>
                  </Card>
                  <Card className="bg-[#121212] border-white/10">
                    <CardContent className="p-4">
                      <p className="text-xs text-zinc-500 uppercase mb-1">Total Withdrawn</p>
                      <p className="font-mono text-2xl font-bold text-[#FF3B30]">
                        ${earningsSummary.total_withdrawn?.toFixed(2) || '0.00'}
                      </p>
                    </CardContent>
                  </Card>
                  <Card className="bg-[#121212] border-[#CCFF00]/30 border-2">
                    <CardContent className="p-4">
                      <p className="text-xs text-zinc-500 uppercase mb-1">Available Balance</p>
                      <p className="font-mono text-2xl font-bold text-white">
                        ${earningsSummary.available_balance?.toFixed(2) || '0.00'}
                      </p>
                    </CardContent>
                  </Card>
                </div>
              )}

              {/* Withdrawal Actions */}
              <Card className="bg-[#121212] border-white/10">
                <CardHeader className="flex flex-row items-center justify-between">
                  <CardTitle className="text-lg font-bold uppercase">Withdraw Earnings</CardTitle>
                  <div className="flex gap-2">
                    <Button
                      onClick={() => setShowWalletDialog(true)}
                      variant="outline"
                      className="border-white/20"
                      data-testid="wallet-settings-btn"
                    >
                      <Wallet className="w-4 h-4 mr-2" />
                      Wallet Settings
                    </Button>
                    <Button
                      onClick={() => setShowWithdrawDialog(true)}
                      className="bg-[#CCFF00] text-black font-bold hover:bg-[#B3E600]"
                      disabled={!earningsSummary || earningsSummary.available_balance < 5}
                      data-testid="withdraw-earnings-btn"
                    >
                      <ArrowUpRight className="w-4 h-4 mr-2" />
                      Withdraw
                    </Button>
                  </div>
                </CardHeader>
                <CardContent>
                  {/* Current Wallet Addresses */}
                  <div className="bg-[#0A0A0A] border border-white/10 rounded-sm p-4 mb-6">
                    <h3 className="text-sm font-bold uppercase text-zinc-400 mb-3">Your Wallet Addresses</h3>
                    <div className="space-y-3">
                      <div>
                        <p className="text-xs text-zinc-500 mb-1">USDT (TRC20)</p>
                        {walletSettings.usdt_trc20_address ? (
                          <code className="text-sm font-mono text-[#00F0FF] break-all">{walletSettings.usdt_trc20_address}</code>
                        ) : (
                          <p className="text-sm text-yellow-500">Not configured</p>
                        )}
                      </div>
                      <div>
                        <p className="text-xs text-zinc-500 mb-1">USDC (BEP20)</p>
                        {walletSettings.usdc_bep20_address ? (
                          <code className="text-sm font-mono text-[#00F0FF] break-all">{walletSettings.usdc_bep20_address}</code>
                        ) : (
                          <p className="text-sm text-yellow-500">Not configured</p>
                        )}
                      </div>
                    </div>
                  </div>

                  {/* Admin Withdrawal History */}
                  <h3 className="text-sm font-bold uppercase text-zinc-400 mb-3">Withdrawal History</h3>
                  {adminWithdrawals.length === 0 ? (
                    <p className="text-center text-zinc-500 py-4">No withdrawals yet</p>
                  ) : (
                    <div className="space-y-2">
                      {adminWithdrawals.map((withdrawal) => (
                        <div
                          key={withdrawal.id}
                          className="flex items-center justify-between p-3 bg-[#0A0A0A] border border-white/5 rounded-sm"
                        >
                          <div>
                            <p className="text-sm font-medium">{withdrawal.currency_name}</p>
                            <p className="text-xs text-zinc-500">{withdrawal.wallet_address?.slice(0, 24)}...</p>
                            <p className="text-xs text-zinc-600">{new Date(withdrawal.created_at).toLocaleString()}</p>
                          </div>
                          <div className="text-right flex items-center gap-3">
                            <div>
                              <p className="font-mono text-lg">${withdrawal.amount.toFixed(2)}</p>
                              <p className={`text-xs ${withdrawal.status === 'completed' ? 'text-green-500' : withdrawal.status === 'pending' ? 'text-yellow-500' : 'text-red-500'}`}>
                                {withdrawal.status.toUpperCase()}
                              </p>
                            </div>
                            {withdrawal.status === 'pending' && (
                              <Button
                                onClick={() => handleCompleteAdminWithdrawal(withdrawal.id)}
                                size="sm"
                                className="bg-green-600 hover:bg-green-700 text-white"
                              >
                                <Check className="w-4 h-4" />
                              </Button>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>

              {/* Earnings History */}
              <Card className="bg-[#121212] border-white/10">
                <CardHeader>
                  <CardTitle className="text-lg font-bold uppercase">Earnings History</CardTitle>
                </CardHeader>
                <CardContent>
                  {earnings.length === 0 ? (
                    <p className="text-center text-zinc-500 py-8">No earnings yet</p>
                  ) : (
                    <div className="space-y-2">
                      {earnings.map((earning) => (
                        <div
                          key={earning.id}
                          className="flex items-center justify-between p-3 bg-[#0A0A0A] border border-white/5 rounded-sm"
                        >
                          <div>
                            <p className="text-sm">Match Fee</p>
                            <p className="text-xs text-zinc-500">
                              {new Date(earning.created_at).toLocaleString()}
                            </p>
                          </div>
                          <span className="font-mono text-[#CCFF00]">+${earning.amount.toFixed(2)}</span>
                        </div>
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>
            </div>
          </TabsContent>

          {/* Users Tab */}
          <TabsContent value="users">
            <Card className="bg-[#121212] border-white/10">
              <CardHeader>
                <CardTitle className="text-lg font-bold uppercase">All Users ({users.length})</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-2">
                  {users.map((user) => (
                    <div
                      key={user.id}
                      className="flex items-center justify-between p-3 bg-[#0A0A0A] border border-white/5 rounded-sm"
                    >
                      <div className="flex items-center gap-3">
                        <div className="w-8 h-8 bg-[#7000FF] rounded-sm flex items-center justify-center">
                          <span className="text-sm font-bold">{user.username?.charAt(0).toUpperCase()}</span>
                        </div>
                        <div>
                          <p className="font-medium">{user.username}</p>
                          <p className="text-xs text-zinc-500">{user.email}</p>
                        </div>
                      </div>
                      <div className="text-right">
                        <p className="font-mono text-sm text-[#CCFF00]">${user.wallet_balance?.toFixed(2)}</p>
                        <p className="text-xs text-zinc-500">{user.total_wins}W / {user.total_losses}L</p>
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>

      {/* Resolve Dispute Dialog */}
      <Dialog open={showResolveDialog} onOpenChange={setShowResolveDialog}>
        <DialogContent className="bg-[#121212] border-white/10 max-w-2xl">
          <DialogHeader>
            <DialogTitle className="text-xl font-bold uppercase">Resolve Dispute</DialogTitle>
          </DialogHeader>
          
          {selectedDispute && (
            <div className="space-y-4">
              {/* Match Info */}
              <div className="bg-[#0A0A0A] border border-white/10 rounded-sm p-4">
                <h3 className="font-bold mb-2">Match Details</h3>
                <div className="grid grid-cols-2 gap-4 text-sm">
                  <div>
                    <p className="text-zinc-500">Game</p>
                    <p>{selectedDispute.match?.game_name}</p>
                  </div>
                  <div>
                    <p className="text-zinc-500">Bet Amount</p>
                    <p className="text-[#CCFF00]">${selectedDispute.match?.bet_amount}</p>
                  </div>
                  <div>
                    <p className="text-zinc-500">Creator</p>
                    <p>{selectedDispute.match?.creator_username}</p>
                    {selectedDispute.match?.creator_proof && (
                      <p className="text-xs text-zinc-400 mt-1">Proof: {selectedDispute.match.creator_proof}</p>
                    )}
                  </div>
                  <div>
                    <p className="text-zinc-500">Opponent</p>
                    <p>{selectedDispute.match?.opponent_username}</p>
                    {selectedDispute.match?.opponent_proof && (
                      <p className="text-xs text-zinc-400 mt-1">Proof: {selectedDispute.match.opponent_proof}</p>
                    )}
                  </div>
                </div>
              </div>

              {/* Dispute Reason */}
              <div className="bg-[#FF3B30]/10 border border-[#FF3B30]/30 rounded-sm p-4">
                <h3 className="font-bold mb-2 text-[#FF3B30]">Dispute Reason</h3>
                <p className="text-sm">{selectedDispute.dispute?.reason}</p>
                {selectedDispute.dispute?.evidence && (
                  <p className="text-xs text-zinc-400 mt-2">Evidence: {selectedDispute.dispute.evidence}</p>
                )}
              </div>

              {/* Select Winner */}
              <div className="space-y-2">
                <Label className="text-zinc-400">Select Winner</Label>
                <Select value={winnerId} onValueChange={setWinnerId}>
                  <SelectTrigger className="bg-[#0A0A0A] border-white/10">
                    <SelectValue placeholder="Choose the winner" />
                  </SelectTrigger>
                  <SelectContent className="bg-[#121212] border-white/10">
                    <SelectItem value={selectedDispute.match?.creator_id}>
                      <span className="flex items-center gap-2">
                        <Trophy className="w-4 h-4 text-[#CCFF00]" />
                        {selectedDispute.match?.creator_username} (Creator)
                      </span>
                    </SelectItem>
                    <SelectItem value={selectedDispute.match?.opponent_id}>
                      <span className="flex items-center gap-2">
                        <Trophy className="w-4 h-4 text-[#CCFF00]" />
                        {selectedDispute.match?.opponent_username} (Opponent)
                      </span>
                    </SelectItem>
                  </SelectContent>
                </Select>
              </div>

              {/* Admin Notes */}
              <div className="space-y-2">
                <Label className="text-zinc-400">Admin Notes (Required)</Label>
                <Textarea
                  value={adminNotes}
                  onChange={(e) => setAdminNotes(e.target.value)}
                  placeholder="Explain your decision..."
                  className="bg-[#0A0A0A] border-white/10 focus:border-[#CCFF00] min-h-[100px]"
                />
              </div>
            </div>
          )}

          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => setShowResolveDialog(false)}
              className="border-white/20"
            >
              Cancel
            </Button>
            <Button
              onClick={handleResolveDispute}
              disabled={loading || !winnerId || !adminNotes}
              className="bg-[#CCFF00] text-black hover:bg-[#B3E600]"
            >
              {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Resolve Dispute'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Wallet Settings Dialog */}
      <Dialog open={showWalletDialog} onOpenChange={setShowWalletDialog}>
        <DialogContent className="bg-[#121212] border-white/10">
          <DialogHeader>
            <DialogTitle className="text-xl font-bold uppercase">Wallet Settings</DialogTitle>
            <DialogDescription className="text-zinc-400">
              Configure your withdrawal wallet addresses
            </DialogDescription>
          </DialogHeader>
          
          <div className="space-y-4">
            <div className="space-y-2">
              <Label className="text-zinc-400">USDT (TRC20) Address</Label>
              <Input
                value={walletSettings.usdt_trc20_address || ''}
                onChange={(e) => setWalletSettings({...walletSettings, usdt_trc20_address: e.target.value})}
                placeholder="T..."
                className="bg-[#0A0A0A] border-white/10 focus:border-[#CCFF00] font-mono"
                data-testid="usdt-address-input"
              />
              <p className="text-xs text-zinc-500">Must start with 'T'</p>
            </div>
            <div className="space-y-2">
              <Label className="text-zinc-400">USDC (BEP20) Address</Label>
              <Input
                value={walletSettings.usdc_bep20_address || ''}
                onChange={(e) => setWalletSettings({...walletSettings, usdc_bep20_address: e.target.value})}
                placeholder="0x..."
                className="bg-[#0A0A0A] border-white/10 focus:border-[#CCFF00] font-mono"
                data-testid="usdc-address-input"
              />
              <p className="text-xs text-zinc-500">Must start with '0x'</p>
            </div>
          </div>

          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => setShowWalletDialog(false)}
              className="border-white/20"
            >
              Cancel
            </Button>
            <Button
              onClick={handleSaveWalletSettings}
              disabled={loading}
              className="bg-[#CCFF00] text-black hover:bg-[#B3E600]"
              data-testid="save-wallet-btn"
            >
              {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Save Settings'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Withdraw Dialog */}
      <Dialog open={showWithdrawDialog} onOpenChange={setShowWithdrawDialog}>
        <DialogContent className="bg-[#121212] border-white/10">
          <DialogHeader>
            <DialogTitle className="text-xl font-bold uppercase">Withdraw Earnings</DialogTitle>
            <DialogDescription className="text-zinc-400">
              Withdraw your platform earnings to your wallet
            </DialogDescription>
          </DialogHeader>
          
          <div className="space-y-4">
            <div className="bg-[#CCFF00]/10 border border-[#CCFF00]/30 rounded-sm p-4">
              <p className="text-sm text-zinc-400">Available Balance</p>
              <p className="font-mono text-2xl font-bold text-[#CCFF00]">
                ${earningsSummary?.available_balance?.toFixed(2) || '0.00'}
              </p>
            </div>

            <div className="space-y-2">
              <Label className="text-zinc-400">Currency</Label>
              <Select value={withdrawCurrency} onValueChange={setWithdrawCurrency}>
                <SelectTrigger className="bg-[#0A0A0A] border-white/10" data-testid="withdraw-currency-select">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent className="bg-[#121212] border-white/10">
                  <SelectItem value="usdt_trc20">USDT (TRC20)</SelectItem>
                  <SelectItem value="usdc_bep20">USDC (BEP20)</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-2">
              <Label className="text-zinc-400">Amount (USD)</Label>
              <Input
                type="number"
                value={withdrawAmount}
                onChange={(e) => setWithdrawAmount(e.target.value)}
                placeholder="Enter amount"
                min="5"
                max={earningsSummary?.available_balance || 0}
                className="bg-[#0A0A0A] border-white/10 focus:border-[#CCFF00]"
                data-testid="withdraw-amount-input"
              />
              <p className="text-xs text-zinc-500">Minimum withdrawal: $5</p>
            </div>

            {withdrawCurrency === 'usdt_trc20' && !walletSettings.usdt_trc20_address && (
              <div className="bg-[#FF3B30]/10 border border-[#FF3B30]/30 rounded-sm p-3">
                <p className="text-sm text-[#FF3B30]">Please set your USDT wallet address first</p>
              </div>
            )}
            {withdrawCurrency === 'usdc_bep20' && !walletSettings.usdc_bep20_address && (
              <div className="bg-[#FF3B30]/10 border border-[#FF3B30]/30 rounded-sm p-3">
                <p className="text-sm text-[#FF3B30]">Please set your USDC wallet address first</p>
              </div>
            )}
          </div>

          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => setShowWithdrawDialog(false)}
              className="border-white/20"
            >
              Cancel
            </Button>
            <Button
              onClick={handleAdminWithdraw}
              disabled={loading || !withdrawAmount || parseFloat(withdrawAmount) < 5 || 
                (withdrawCurrency === 'usdt_trc20' && !walletSettings.usdt_trc20_address) ||
                (withdrawCurrency === 'usdc_bep20' && !walletSettings.usdc_bep20_address)}
              className="bg-[#CCFF00] text-black hover:bg-[#B3E600]"
              data-testid="confirm-withdraw-btn"
            >
              {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Withdraw'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default AdminDashboard;
