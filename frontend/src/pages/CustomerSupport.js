import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { toast } from 'sonner';
import { 
  Headphones,
  MessageSquare,
  Users,
  Swords,
  AlertTriangle,
  Eye,
  Loader2,
  LogOut,
  Image,
  Search,
  Filter,
  Clock,
  Check,
  X,
  ExternalLink,
  ChevronLeft,
  Copy
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../components/ui/select';

const API = `${process.env.REACT_APP_BACKEND_URL || 'http://127.0.0.1:8000'}/api`;

const CustomerSupport = () => {
  const navigate = useNavigate();
  const [isLoggedIn, setIsLoggedIn] = useState(false);
  const [supportSecret, setSupportSecret] = useState('');
  const [supportToken, setSupportToken] = useState('');
  const [loading, setLoading] = useState(false);
  const [stats, setStats] = useState(null);
  const [matches, setMatches] = useState([]);
  const [selectedMatch, setSelectedMatch] = useState(null);
  const [matchDetail, setMatchDetail] = useState(null);
  const [statusFilter, setStatusFilter] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');

  const handleLogin = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const response = await axios.post(`${API}/support/login`, { secret: supportSecret });
      setSupportToken(response.data.access_token);
      localStorage.setItem('supportToken', response.data.access_token);
      setIsLoggedIn(true);
      toast.success('Support logged in');
      await fetchAllData(response.data.access_token);
    } catch (error) {
      toast.error('Invalid support secret');
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('supportToken');
    setSupportToken('');
    setIsLoggedIn(false);
    setSelectedMatch(null);
    setMatchDetail(null);
  };

  useEffect(() => {
    const savedToken = localStorage.getItem('supportToken');
    if (savedToken) {
      setSupportToken(savedToken);
      setIsLoggedIn(true);
      fetchAllData(savedToken);
    }
  }, []);

  const fetchAllData = async (token) => {
    setLoading(true);
    try {
      const headers = { Authorization: `Bearer ${token}` };
      const [statsRes, matchesRes] = await Promise.all([
        axios.get(`${API}/support/stats`, { headers }),
        axios.get(`${API}/support/matches`, { headers })
      ]);
      setStats(statsRes.data);
      setMatches(matchesRes.data);
    } catch (error) {
      console.error('Failed to fetch support data:', error);
      if (error.response?.status === 401 || error.response?.status === 403) {
        handleLogout();
        toast.error('Session expired, please login again');
      }
    } finally {
      setLoading(false);
    }
  };

  const fetchMatchDetail = async (matchId) => {
    setLoading(true);
    try {
      const headers = { Authorization: `Bearer ${supportToken}` };
      const response = await axios.get(`${API}/support/matches/${matchId}`, { headers });
      setMatchDetail(response.data);
      setSelectedMatch(matchId);
    } catch (error) {
      toast.error('Failed to load match details');
    } finally {
      setLoading(false);
    }
  };

  const getStatusBadge = (status) => {
    const badges = {
      open: { class: 'bg-[#CCFF00]/20 text-[#CCFF00]', label: 'Open' },
      in_progress: { class: 'bg-[#FF3B30]/20 text-[#FF3B30]', label: 'In Progress' },
      completed: { class: 'bg-[#00F0FF]/20 text-[#00F0FF]', label: 'Completed' },
      disputed: { class: 'bg-[#7000FF]/20 text-[#7000FF]', label: 'Disputed' },
      cancelled: { class: 'bg-zinc-500/20 text-zinc-500', label: 'Cancelled' }
    };
    return badges[status] || { class: 'bg-zinc-500/20 text-zinc-500', label: status };
  };

  const filteredMatches = matches.filter(match => {
    const matchesStatus = statusFilter === 'all' || match.status === statusFilter;
    const searchLower = searchQuery.toLowerCase();
    const matchesSearch = !searchQuery || 
      match.game_name?.toLowerCase().includes(searchLower) ||
      match.creator_username?.toLowerCase().includes(searchLower) ||
      match.opponent_username?.toLowerCase().includes(searchLower) ||
      match.id?.toLowerCase().includes(searchLower);  // Search by match ID
    return matchesStatus && matchesSearch;
  });

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text);
    toast.success('Match ID copied!');
  };

  if (!isLoggedIn) {
    return (
      <div className="min-h-screen bg-[#050505] grid-pattern flex items-center justify-center px-4" data-testid="support-login-page">
        <Card className="w-full max-w-md bg-[#121212] border-white/10">
          <CardHeader>
            <CardTitle className="text-2xl font-bold uppercase text-center flex items-center justify-center gap-2">
              <Headphones className="w-6 h-6 text-[#00F0FF]" />
              Support Login
            </CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleLogin} className="space-y-4">
              <div className="space-y-2">
                <Label className="text-zinc-400">Support Secret</Label>
                <Input
                  type="password"
                  value={supportSecret}
                  onChange={(e) => setSupportSecret(e.target.value)}
                  placeholder="Enter support secret"
                  className="bg-[#0A0A0A] border-white/10 focus:border-[#00F0FF]"
                  data-testid="support-secret-input"
                />
              </div>
              <Button
                type="submit"
                disabled={loading}
                className="w-full bg-[#00F0FF] text-black font-bold hover:bg-[#00F0FF]/80"
                data-testid="support-login-btn"
              >
                {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Login'}
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>
    );
  }

  // Match Detail View
  if (selectedMatch && matchDetail) {
    return (
      <div className="min-h-screen bg-[#050505] grid-pattern" data-testid="support-match-detail">
        {/* Header */}
        <div className="bg-[#121212] border-b border-white/10">
          <div className="max-w-7xl mx-auto px-4 py-4 flex items-center justify-between">
            <div className="flex items-center gap-4">
              <Button
                variant="ghost"
                onClick={() => { setSelectedMatch(null); setMatchDetail(null); }}
                className="text-zinc-400 hover:text-white"
              >
                <ChevronLeft className="w-4 h-4 mr-2" />
                Back to Matches
              </Button>
              <div className="flex items-center gap-2">
                <Headphones className="w-6 h-6 text-[#00F0FF]" />
                <span className="font-bold text-xl">Match Review</span>
              </div>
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

        <div className="max-w-7xl mx-auto px-4 py-8">
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Match Info */}
            <div className="lg:col-span-1 space-y-6">
              <Card className="bg-[#121212] border-white/10">
                <CardHeader>
                  <CardTitle className="text-lg font-bold uppercase">Match Info</CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div>
                    <p className="text-xs text-zinc-500 uppercase">Game</p>
                    <p className="text-lg font-bold">{matchDetail.match?.game_name}</p>
                  </div>
                  <div>
                    <p className="text-xs text-zinc-500 uppercase">Status</p>
                    <span className={`inline-block mt-1 text-sm px-3 py-1 rounded-sm ${getStatusBadge(matchDetail.match?.status).class}`}>
                      {getStatusBadge(matchDetail.match?.status).label}
                    </span>
                  </div>
                  <div>
                    <p className="text-xs text-zinc-500 uppercase">Bet Amount</p>
                    <p className="font-mono text-xl text-[#CCFF00]">${matchDetail.match?.bet_amount}</p>
                  </div>
                  <div>
                    <p className="text-xs text-zinc-500 uppercase">Match ID</p>
                    <div className="flex items-center gap-2 mt-1">
                      <p className="font-mono text-xs text-zinc-400 break-all">{matchDetail.match?.id}</p>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => copyToClipboard(matchDetail.match?.id)}
                        className="h-6 w-6 p-0 hover:bg-white/10"
                        title="Copy Match ID"
                      >
                        <Copy className="w-3 h-3 text-[#00F0FF]" />
                      </Button>
                    </div>
                  </div>
                  <div>
                    <p className="text-xs text-zinc-500 uppercase">Created</p>
                    <p className="text-sm">{new Date(matchDetail.match?.created_at).toLocaleString()}</p>
                  </div>
                </CardContent>
              </Card>

              {/* Players */}
              <Card className="bg-[#121212] border-white/10">
                <CardHeader>
                  <CardTitle className="text-lg font-bold uppercase">Players</CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="p-3 bg-[#0A0A0A] border border-white/10 rounded-sm">
                    <p className="text-xs text-zinc-500 uppercase mb-1">Creator</p>
                    <p className="font-bold">{matchDetail.creator?.username}</p>
                    <p className="text-xs text-zinc-500">{matchDetail.creator?.email}</p>
                    {matchDetail.match?.creator_reported_winner && (
                      <div className="mt-2 text-xs">
                        <span className="text-zinc-500">Reported winner: </span>
                        <span className="text-[#CCFF00]">
                          {matchDetail.match.creator_reported_winner === matchDetail.match.creator_id ? 'Self' : 'Opponent'}
                        </span>
                      </div>
                    )}
                    {matchDetail.match?.creator_proof && (
                      <div className="mt-2 text-xs">
                        <span className="text-zinc-500">Proof: </span>
                        <span className="text-[#00F0FF]">{matchDetail.match.creator_proof}</span>
                      </div>
                    )}
                  </div>
                  
                  {matchDetail.opponent ? (
                    <div className="p-3 bg-[#0A0A0A] border border-white/10 rounded-sm">
                      <p className="text-xs text-zinc-500 uppercase mb-1">Opponent</p>
                      <p className="font-bold">{matchDetail.opponent?.username}</p>
                      <p className="text-xs text-zinc-500">{matchDetail.opponent?.email}</p>
                      {matchDetail.match?.opponent_reported_winner && (
                        <div className="mt-2 text-xs">
                          <span className="text-zinc-500">Reported winner: </span>
                          <span className="text-[#CCFF00]">
                            {matchDetail.match.opponent_reported_winner === matchDetail.match.opponent_id ? 'Self' : 'Opponent'}
                          </span>
                        </div>
                      )}
                      {matchDetail.match?.opponent_proof && (
                        <div className="mt-2 text-xs">
                          <span className="text-zinc-500">Proof: </span>
                          <span className="text-[#00F0FF]">{matchDetail.match.opponent_proof}</span>
                        </div>
                      )}
                    </div>
                  ) : (
                    <p className="text-center text-zinc-500 py-4">Waiting for opponent</p>
                  )}
                </CardContent>
              </Card>

              {/* Disputes */}
              {matchDetail.disputes?.length > 0 && (
                <Card className="bg-[#FF3B30]/10 border-[#FF3B30]/30">
                  <CardHeader>
                    <CardTitle className="text-lg font-bold uppercase text-[#FF3B30] flex items-center gap-2">
                      <AlertTriangle className="w-5 h-5" />
                      Disputes ({matchDetail.disputes.length})
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-3">
                    {matchDetail.disputes.map((dispute) => (
                      <div key={dispute.id} className="p-3 bg-[#0A0A0A] border border-[#FF3B30]/30 rounded-sm">
                        <p className="text-sm">{dispute.reason}</p>
                        <p className="text-xs text-zinc-500 mt-2">
                          By: {dispute.reporter_username} | {new Date(dispute.created_at).toLocaleString()}
                        </p>
                        <span className={`inline-block mt-2 text-xs px-2 py-1 rounded-sm ${
                          dispute.status === 'pending' ? 'bg-yellow-500/20 text-yellow-500' : 'bg-green-500/20 text-green-500'
                        }`}>
                          {dispute.status}
                        </span>
                      </div>
                    ))}
                  </CardContent>
                </Card>
              )}
            </div>

            {/* Chat Messages */}
            <div className="lg:col-span-2">
              <Card className="bg-[#121212] border-white/10">
                <CardHeader>
                  <CardTitle className="text-lg font-bold uppercase flex items-center gap-2">
                    <MessageSquare className="w-5 h-5 text-[#00F0FF]" />
                    Chat History ({matchDetail.messages?.length || 0} messages)
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="h-[600px] overflow-y-auto bg-[#0A0A0A] border border-white/10 rounded-sm p-4 space-y-3">
                    {matchDetail.messages?.length === 0 ? (
                      <p className="text-center text-zinc-500 py-8">No messages in this match</p>
                    ) : (
                      matchDetail.messages?.map((msg) => (
                        <div
                          key={msg.id}
                          className="p-3 bg-[#121212] border border-white/5 rounded-sm"
                        >
                          <div className="flex items-center justify-between mb-2">
                            <span className="font-bold text-sm">{msg.username}</span>
                            <span className="text-xs text-zinc-500">
                              {new Date(msg.created_at).toLocaleString()}
                            </span>
                          </div>
                          
                          {/* Text message */}
                          {msg.message_type === 'text' && (
                            <p className="text-sm text-zinc-300">{msg.message}</p>
                          )}
                          
                          {/* Image message */}
                          {msg.message_type === 'image' && msg.image_url && (
                            <div className="mt-2">
                              <a 
                                href={`${process.env.REACT_APP_BACKEND_URL}${msg.image_url}`}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="block"
                              >
                                <img 
                                  src={`${process.env.REACT_APP_BACKEND_URL}${msg.image_url}`}
                                  alt="Proof"
                                  className="max-w-full max-h-64 rounded-sm border border-white/10 hover:opacity-80 transition-opacity"
                                />
                                <span className="text-xs text-[#00F0FF] mt-1 flex items-center gap-1">
                                  <ExternalLink className="w-3 h-3" /> Click to view full size
                                </span>
                              </a>
                            </div>
                          )}
                          
                          {/* Link message */}
                          {msg.message_type === 'link' && (
                            <a 
                              href={msg.message.startsWith('http') ? msg.message : `https://${msg.message}`}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="text-sm text-[#00F0FF] underline flex items-center gap-1 hover:opacity-80"
                            >
                              <ExternalLink className="w-3 h-3" />
                              {msg.message}
                            </a>
                          )}
                          
                          {/* Fallback for old messages */}
                          {!msg.message_type && msg.message && (
                            <p className="text-sm text-zinc-300">{msg.message}</p>
                          )}
                          
                          {/* Message type badge */}
                          <div className="mt-2">
                            <span className={`text-xs px-2 py-1 rounded-sm ${
                              msg.message_type === 'image' ? 'bg-[#7000FF]/20 text-[#7000FF]' :
                              msg.message_type === 'link' ? 'bg-[#00F0FF]/20 text-[#00F0FF]' :
                              'bg-zinc-500/20 text-zinc-400'
                            }`}>
                              {msg.message_type || 'text'}
                            </span>
                          </div>
                        </div>
                      ))
                    )}
                  </div>
                </CardContent>
              </Card>
            </div>
          </div>
        </div>
      </div>
    );
  }

  // Main Dashboard View
  return (
    <div className="min-h-screen bg-[#050505] grid-pattern" data-testid="support-dashboard">
      {/* Header */}
      <div className="bg-[#121212] border-b border-white/10">
        <div className="max-w-7xl mx-auto px-4 py-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Headphones className="w-6 h-6 text-[#00F0FF]" />
            <span className="font-bold text-xl">PSBET Support</span>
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
                  <div className="w-10 h-10 bg-[#00F0FF]/10 rounded-sm flex items-center justify-center">
                    <Swords className="w-5 h-5 text-[#00F0FF]" />
                  </div>
                  <div>
                    <p className="text-xs text-zinc-500 uppercase">Total Matches</p>
                    <p className="font-mono text-xl font-bold">{stats.total_matches}</p>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card className="bg-[#121212] border-white/10">
              <CardContent className="p-4">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 bg-[#FF3B30]/10 rounded-sm flex items-center justify-center">
                    <Clock className="w-5 h-5 text-[#FF3B30]" />
                  </div>
                  <div>
                    <p className="text-xs text-zinc-500 uppercase">Active Matches</p>
                    <p className="font-mono text-xl font-bold text-[#FF3B30]">{stats.active_matches}</p>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card className="bg-[#121212] border-white/10">
              <CardContent className="p-4">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 bg-[#7000FF]/10 rounded-sm flex items-center justify-center">
                    <AlertTriangle className="w-5 h-5 text-[#7000FF]" />
                  </div>
                  <div>
                    <p className="text-xs text-zinc-500 uppercase">Disputed</p>
                    <p className="font-mono text-xl font-bold text-[#7000FF]">{stats.disputed_matches}</p>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card className="bg-[#121212] border-white/10">
              <CardContent className="p-4">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 bg-[#CCFF00]/10 rounded-sm flex items-center justify-center">
                    <MessageSquare className="w-5 h-5 text-[#CCFF00]" />
                  </div>
                  <div>
                    <p className="text-xs text-zinc-500 uppercase">Total Messages</p>
                    <p className="font-mono text-xl font-bold">{stats.total_messages}</p>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        )}

        {/* Filters */}
        <Card className="bg-[#121212] border-white/10">
          <CardContent className="p-4">
            <div className="flex flex-wrap items-center gap-4">
              <div className="flex items-center gap-2">
                <Filter className="w-4 h-4 text-zinc-500" />
                <span className="text-sm text-zinc-500">Filters:</span>
              </div>
              <Select value={statusFilter} onValueChange={setStatusFilter}>
                <SelectTrigger className="w-40 bg-[#0A0A0A] border-white/10">
                  <SelectValue placeholder="Status" />
                </SelectTrigger>
                <SelectContent className="bg-[#121212] border-white/10">
                  <SelectItem value="all">All Status</SelectItem>
                  <SelectItem value="open">Open</SelectItem>
                  <SelectItem value="in_progress">In Progress</SelectItem>
                  <SelectItem value="disputed">Disputed</SelectItem>
                  <SelectItem value="completed">Completed</SelectItem>
                  <SelectItem value="cancelled">Cancelled</SelectItem>
                </SelectContent>
              </Select>
              <div className="flex-1 max-w-md">
                <div className="relative">
                  <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-zinc-500" />
                  <Input
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    placeholder="Search by game, player, or match ID..."
                    className="pl-10 bg-[#0A0A0A] border-white/10 focus:border-[#00F0FF]"
                  />
                </div>
              </div>
              <Button
                onClick={() => fetchAllData(supportToken)}
                variant="outline"
                className="border-white/20"
              >
                Refresh
              </Button>
            </div>
          </CardContent>
        </Card>

        {/* Matches List */}
        <Card className="bg-[#121212] border-white/10">
          <CardHeader>
            <CardTitle className="text-lg font-bold uppercase">
              Matches ({filteredMatches.length})
            </CardTitle>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="flex items-center justify-center py-8">
                <Loader2 className="w-8 h-8 animate-spin text-[#00F0FF]" />
              </div>
            ) : filteredMatches.length === 0 ? (
              <p className="text-center text-zinc-500 py-8">No matches found</p>
            ) : (
              <div className="space-y-3">
                {filteredMatches.map((match) => (
                  <div
                    key={match.id}
                    className="p-4 bg-[#0A0A0A] border border-white/10 rounded-sm hover:border-[#00F0FF]/30 transition-colors"
                  >
                    <div className="flex items-start justify-between">
                      <div className="flex-1">
                        <div className="flex items-center gap-3 mb-2">
                          <h3 className="font-bold">{match.game_name}</h3>
                          <span className={`text-xs px-2 py-1 rounded-sm ${getStatusBadge(match.status).class}`}>
                            {getStatusBadge(match.status).label}
                          </span>
                        </div>
                        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                          <div>
                            <p className="text-zinc-500">Creator</p>
                            <p>{match.creator_username}</p>
                          </div>
                          <div>
                            <p className="text-zinc-500">Opponent</p>
                            <p>{match.opponent_username || '-'}</p>
                          </div>
                          <div>
                            <p className="text-zinc-500">Bet</p>
                            <p className="text-[#CCFF00]">${match.bet_amount}</p>
                          </div>
                          <div>
                            <p className="text-zinc-500">Created</p>
                            <p>{new Date(match.created_at).toLocaleDateString()}</p>
                          </div>
                        </div>
                        <div className="flex items-center gap-4 mt-3 text-xs text-zinc-500">
                          <span 
                            className="flex items-center gap-1 cursor-pointer hover:text-[#00F0FF] transition-colors"
                            onClick={() => copyToClipboard(match.id)}
                            title="Click to copy Match ID"
                          >
                            <Copy className="w-3 h-3" />
                            {match.id.slice(0, 8)}...
                          </span>
                          <span className="flex items-center gap-1">
                            <MessageSquare className="w-3 h-3" />
                            {match.message_count || 0} messages
                          </span>
                          {match.image_count > 0 && (
                            <span className="flex items-center gap-1 text-[#7000FF]">
                              <Image className="w-3 h-3" />
                              {match.image_count} images
                            </span>
                          )}
                        </div>
                      </div>
                      <Button
                        onClick={() => fetchMatchDetail(match.id)}
                        className="bg-[#00F0FF] text-black hover:bg-[#00F0FF]/80"
                      >
                        <Eye className="w-4 h-4 mr-2" />
                        View Chat
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

export default CustomerSupport;
