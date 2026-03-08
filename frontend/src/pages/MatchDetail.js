import React, { useEffect, useState, useRef, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import {
  getMatch,
  joinMatch,
  cancelMatch,
  getChatMessages,
  sendChatMessage,
  createDispute,
  getMatchResultStatus,
  getDisputeForMatch,
  submitDisputeEvidence
} from '../services/api';
import { toast } from 'sonner';
import axios from 'axios';
import { useMatchWebSocket } from '../hooks/useWebSocket';
import {
  ArrowLeft,
  Gamepad2,
  User,
  Swords,
  Trophy,
  Clock,
  Send,
  AlertTriangle,
  Loader2,
  MessageSquare,
  Upload,
  Check,
  Camera,
  Image,
  Link,
  X,
  Wifi,
  WifiOff,
  Timer,
  Brain,
  Scale
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Input } from '../components/ui/input';
import { Textarea } from '../components/ui/textarea';
import { Label } from '../components/ui/label';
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

const MatchDetail = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user, token, refreshUser } = useAuth();
  const [match, setMatch] = useState(null);
  const [messages, setMessages] = useState([]);
  const [newMessage, setNewMessage] = useState('');
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  const [showDisputeDialog, setShowDisputeDialog] = useState(false);
  const [showResultDialog, setShowResultDialog] = useState(false);
  const [disputeReason, setDisputeReason] = useState('');
  const [reportedWinner, setReportedWinner] = useState('');
  const [proofDescription, setProofDescription] = useState('');
  const [uploadingImage, setUploadingImage] = useState(false);
  const [showLinkInput, setShowLinkInput] = useState(false);
  const [linkUrl, setLinkUrl] = useState('');
  const fileInputRef = useRef(null);
  const evidenceFileRef = useRef(null);

  // New state for AI dispute resolution
  const [resultStatus, setResultStatus] = useState(null);
  const [dispute, setDispute] = useState(null);
  const [responseTimeRemaining, setResponseTimeRemaining] = useState(null);
  const [evidenceTimeRemaining, setEvidenceTimeRemaining] = useState(null);
  const [spectatorFrame, setSpectatorFrame] = useState(null);
  const [selectedWinner, setSelectedWinner] = useState('');
  const [evidenceDescription, setEvidenceDescription] = useState('');
  const [evidenceFile, setEvidenceFile] = useState(null);
  const [disputeId, setDisputeId] = useState(null);
  const [showWinnerSelection, setShowWinnerSelection] = useState(false);
  const [showEvidenceDialog, setShowEvidenceDialog] = useState(false);
  const [uploadingEvidence, setUploadingEvidence] = useState(false);

  // WebSocket message handler
  const handleWebSocketMessage = useCallback((data) => {
    console.log('WS Message:', data);

    if (data.type === 'new_message') {
      setMessages(prev => {
        if (prev.some(m => m.id === data.data.id)) {
          return prev;
        }
        return [...prev, data.data];
      });
    } else if (data.type === 'match_update' || data.type === 'result_submitted' || data.type === 'match_auto_completed' || data.type === 'match_ended_signal') {
      fetchMatchData();
      if (data.type === 'result_submitted') {
        toast.info("Opponent submitted a result");
      }
      if (data.type === 'match_ended_signal' && data.data.user_id !== user?.id) {
        toast.info("Opponent signaled match end. Please click END MATCH as well.");
      }
    } else if (data.type === 'show_result_popup') {
      setShowWinnerSelection(true);
    } else if (data.type === 'enter_ai_mode') {
      setDisputeId(data.data.dispute_id);
      setShowEvidenceDialog(true);
      fetchMatchData();
    } else if (data.type === 'match_cancelled') {
      toast.error(data.data.message || "Match has been cancelled");
      setTimeout(() => navigate('/matches'), 3000);
    }
  }, [user?.id, navigate]);

  // Connect to WebSocket
  const { isConnected } = useMatchWebSocket(
    id,
    handleWebSocketMessage
  );

  useEffect(() => {
    fetchMatchData();
    const interval = setInterval(() => {
      if (!isConnected) {
        fetchMessages();
      }
    }, 10000);
    return () => clearInterval(interval);
  }, [id, isConnected]);

  const chatContainerRef = useRef(null);

  useEffect(() => {
    if (chatContainerRef.current) {
      chatContainerRef.current.scrollTop = chatContainerRef.current.scrollHeight;
    }
  }, [messages]);

  useEffect(() => {
    if (!resultStatus?.time_remaining_seconds) {
      setResponseTimeRemaining(null);
      return;
    }

    setResponseTimeRemaining(resultStatus.time_remaining_seconds);
    const timer = setInterval(() => {
      setResponseTimeRemaining(prev => {
        if (prev <= 1) {
          clearInterval(timer);
          fetchMatchData();
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => clearInterval(timer);
  }, [resultStatus?.time_remaining_seconds]);

  useEffect(() => {
    if (!dispute?.evidence_deadline) {
      setEvidenceTimeRemaining(null);
      return;
    }

    const deadline = new Date(dispute.evidence_deadline);
    const updateTimer = () => {
      const now = new Date();
      const remaining = Math.max(0, Math.floor((deadline - now) / 1000));
      setEvidenceTimeRemaining(remaining);
      if (remaining <= 0) fetchMatchData();
    };

    updateTimer();
    const timer = setInterval(updateTimer, 1000);
    return () => clearInterval(timer);
  }, [dispute?.evidence_deadline]);

  const formatTimeRemaining = (seconds) => {
    if (!seconds || seconds <= 0) return '0:00';
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  useEffect(() => {
    let interval;
    if (match?.status === 'in_progress' && match?.stream_url) {
      const fetchFrame = async () => {
        try {
          const response = await axios.get(`${API}/matches/${id}/spectator-frame`, {
            headers: { Authorization: `Bearer ${token}` }
          });
          if (response.data.frame) {
            setSpectatorFrame(response.data.frame);
          }
        } catch (err) {
          console.error('Failed to fetch spectator frame:', err);
        }
      };

      fetchFrame();
      interval = setInterval(fetchFrame, 10000);
    }
    return () => {
      if (interval) clearInterval(interval);
    };
  }, [match?.status, match?.stream_url, id, token]);

  const handleEndMatch = async () => {
    try {
      await axios.post(`${API}/matches/${id}/end`, {}, {
        headers: { Authorization: `Bearer ${token}` }
      });
      fetchMatchData();
      toast.info("Waiting for opponent to also click end...");
    } catch (err) {
      toast.error(err.response?.data?.detail || "Failed to end match");
    }
  };

  const handleSubmitResult = async () => {
    if (!selectedWinner) return;
    try {
      const res = await axios.post(`${API}/matches/${id}/submit-result?reported_winner=${selectedWinner}`, {}, {
        headers: { Authorization: `Bearer ${token}` }
      });

      toast.success(res.data.message);
      setShowWinnerSelection(false);

      if (res.data.status === 'evidence_collection') {
        setDisputeId(res.data.dispute_id);
        setShowEvidenceDialog(true);
      }

      fetchMatchData();
    } catch (err) {
      toast.error(err.response?.data?.detail || "Failed to submit result");
    }
  };

  const handleEvidenceSubmit = async () => {
    if (!evidenceFile) {
      toast.error("Please select a victory screenshot");
      return;
    }

    setUploadingEvidence(true);
    try {
      const formData = new FormData();
      formData.append('file', evidenceFile);
      if (evidenceDescription) {
        formData.append('description', evidenceDescription);
      }

      await axios.post(`${API}/matches/${id}/disputes/${disputeId}/evidence`, formData, {
        headers: {
          Authorization: `Bearer ${token}`,
          'Content-Type': 'multipart/form-data'
        }
      });

      toast.success("Evidence submitted! AI is analyzing...");
      setShowEvidenceDialog(false);
      fetchMatchData();
    } catch (err) {
      toast.error(err.response?.data?.detail || "Failed to upload evidence");
    } finally {
      setUploadingEvidence(false);
    }
  };

  const fetchMatchData = async () => {
    try {
      const matchData = await getMatch(id);
      setMatch(matchData);
      if (matchData.status !== 'open') {
        await fetchMessages();
      }

      if (matchData.status === 'in_progress') {
        try {
          const status = await getMatchResultStatus(id);
          setResultStatus(status);
        } catch (e) { }
      }

      if (matchData.status === 'disputed') {
        try {
          const disputeData = await getDisputeForMatch(id);
          setDispute(disputeData);
        } catch (e) { }
      }
    } catch (error) {
      toast.error('Match not found');
      navigate('/matches');
    } finally {
      setLoading(false);
    }
  };

  const fetchMessages = async () => {
    try {
      const data = await getChatMessages(id);
      setMessages(data);
    } catch (error) {
      console.error('Failed to fetch messages:', error);
    }
  };

  const handleSendMessage = async (e) => {
    e.preventDefault();
    if (!newMessage.trim() || actionLoading) return;

    try {
      await sendChatMessage(id, newMessage);
      setNewMessage('');
      await fetchMessages();
    } catch (error) {
      toast.error('Failed to send message');
    }
  };

  const handleJoin = async () => {
    setActionLoading(true);
    try {
      await joinMatch(id);
      toast.success('Joined match! Good luck!');
      await fetchMatchData();
      await refreshUser();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to join match');
    } finally {
      setActionLoading(false);
    }
  };

  const handleCancel = async () => {
    setActionLoading(true);
    try {
      await cancelMatch(id);
      toast.success('Match cancelled');
      navigate('/matches');
    } catch (error) {
      toast.error('Failed to cancel match');
    } finally {
      setActionLoading(false);
    }
  };

  const getStatusBadge = (status) => {
    const badges = {
      open: { class: 'bg-[#CCFF00]/20 text-[#CCFF00]', label: 'Waiting for Opponent' },
      in_progress: { class: 'bg-[#FF3B30]/20 text-[#FF3B30]', label: 'In Progress - Play Your Game!' },
      completed: { class: 'bg-[#00F0FF]/20 text-[#00F0FF]', label: 'Completed' },
      disputed: { class: 'bg-[#7000FF]/20 text-[#7000FF]', label: 'Disputed - Submit Evidence' },
      cancelled: { class: 'bg-zinc-500/20 text-zinc-500', label: 'Cancelled' }
    };
    return badges[status] || { class: 'bg-zinc-500/20 text-zinc-500', label: status };
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="w-8 h-8 border-2 border-[#CCFF00] border-t-transparent rounded-full animate-spin"></div>
      </div>
    );
  }

  if (!match) return null;

  const isCreator = match.creator_id === user?.id;
  const isOpponent = match.opponent_id === user?.id;
  const isParticipant = isCreator || isOpponent;
  const statusBadge = getStatusBadge(match.status);

  const hasEndedMatch = isCreator ? match.creator_ended_match : match.opponent_ended_match;
  const opponentEndedMatch = isCreator ? match.opponent_ended_match : match.creator_ended_match;

  const userHasSubmitted = isCreator ? match.creator_reported_winner : match.opponent_reported_winner;
  const opponentHasSubmitted = isCreator ? match.opponent_reported_winner : match.creator_reported_winner;

  return (
    <div className="space-y-6" data-testid="match-detail-page">
      <Button
        variant="ghost"
        onClick={() => navigate('/matches')}
        className="text-zinc-400 hover:text-white"
        data-testid="back-btn"
      >
        <ArrowLeft className="w-4 h-4 mr-2" />
        Back to Matches
      </Button>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          <Card className="bg-[#121212] border-white/10">
            <CardContent className="p-6">
              <div className="flex items-start justify-between mb-6">
                <div className="flex items-center gap-4">
                  <div className="w-16 h-16 bg-[#7000FF]/20 rounded-sm flex items-center justify-center">
                    <Gamepad2 className="w-8 h-8 text-[#7000FF]" />
                  </div>
                  <div>
                    <h1 className="text-2xl font-black uppercase">{match.game_name}</h1>
                    <span className={`inline-block mt-2 text-sm px-3 py-1 rounded-sm uppercase ${statusBadge.class}`}>
                      {statusBadge.label}
                    </span>
                  </div>
                </div>
                <div className="text-right">
                  <p className="text-sm text-zinc-500">Bet Amount</p>
                  <p className="font-mono text-3xl text-[#CCFF00]">${match.bet_amount}</p>
                  <p className="text-sm text-zinc-500">Prize: ${(match.bet_amount * 2 * 0.95).toFixed(2)}</p>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-6">
                <div className={`p-4 rounded-sm border ${isCreator ? 'bg-[#CCFF00]/5 border-[#CCFF00]/30' : 'bg-[#0A0A0A] border-white/10'}`}>
                  <div className="flex items-center gap-3 mb-2">
                    <div className="w-10 h-10 bg-[#7000FF] rounded-sm flex items-center justify-center">
                      <User className="w-5 h-5" />
                    </div>
                    <div>
                      <p className="text-xs text-zinc-500 uppercase">Creator</p>
                      <p className="font-bold">{match.creator_username}</p>
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {isCreator && (
                      <span className="text-xs bg-[#CCFF00]/20 text-[#CCFF00] px-2 py-1 rounded-sm">You</span>
                    )}
                    {match.winner_id === match.creator_id && (
                      <span className="text-xs bg-[#00F0FF]/20 text-[#00F0FF] px-2 py-1 rounded-sm">Winner</span>
                    )}
                  </div>
                </div>

                <div className={`p-4 rounded-sm border ${isOpponent ? 'bg-[#CCFF00]/5 border-[#CCFF00]/30' : 'bg-[#0A0A0A] border-white/10'}`}>
                  <div className="flex items-center gap-3 mb-2">
                    <div className={`w-10 h-10 rounded-sm flex items-center justify-center ${match.opponent_id ? 'bg-[#FF3B30]' : 'bg-zinc-700'}`}>
                      {match.opponent_id ? <Swords className="w-5 h-5" /> : <Clock className="w-5 h-5" />}
                    </div>
                    <div>
                      <p className="text-xs text-zinc-500 uppercase">Opponent</p>
                      <p className="font-bold">{match.opponent_username || 'Waiting...'}</p>
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {isOpponent && (
                      <span className="text-xs bg-[#CCFF00]/20 text-[#CCFF00] px-2 py-1 rounded-sm">You</span>
                    )}
                    {match.winner_id === match.opponent_id && (
                      <span className="text-xs bg-[#00F0FF]/20 text-[#00F0FF] px-2 py-1 rounded-sm">Winner</span>
                    )}
                  </div>
                </div>
              </div>

              {match.status === 'in_progress' && (
                <div className="mb-6 flex flex-col gap-3">
                  <div className="flex items-center justify-between bg-zinc-900/50 p-4 rounded-lg border border-white/5">
                    <div className="flex items-center gap-2 text-zinc-400">
                      <Clock className="w-4 h-4 text-[#CCFF00] animate-pulse" />
                      <span className="text-sm font-bold uppercase tracking-wider">Match Live</span>
                    </div>
                    <Button
                      onClick={handleEndMatch}
                      disabled={hasEndedMatch}
                      className={`h-10 px-6 font-black uppercase italic ${hasEndedMatch ? 'bg-zinc-800 text-zinc-500' : 'bg-red-600 hover:bg-red-700 text-white shadow-[0_0_15px_rgba(220,38,38,0.4)]'} border-none rounded-none transition-all`}
                    >
                      {hasEndedMatch ? 'Waiting for Opponent...' : (opponentEndedMatch ? 'OPPONENT READY - END NOW' : 'END MATCH')}
                    </Button>
                  </div>

                  {match.stream_url && (
                    <div className="flex flex-col gap-2 bg-[#CCFF00]/10 p-3 rounded-lg border border-[#CCFF00]/20">
                      <div className="flex items-center justify-between gap-2">
                        <div className="flex items-center gap-2">
                          <Brain className="w-4 h-4 text-[#CCFF00]" />
                          <div className="flex flex-col">
                            <span className="text-xs font-bold text-[#CCFF00] uppercase tracking-wider">AI Spectator Active</span>
                            <span className="text-[10px] text-zinc-400">Monitoring stream for automatic win allocation</span>
                          </div>
                        </div>
                        <a href={match.stream_url} target="_blank" rel="noopener noreferrer" className="text-[10px] bg-[#CCFF00] text-black px-2 py-1 rounded font-bold hover:bg-[#b8e600] transition-colors">WATCH STREAM</a>
                      </div>
                      <div className="mt-2 relative aspect-video bg-black rounded-md overflow-hidden border border-white/10 group">
                        {spectatorFrame ? (
                          <img src={`data:image/jpeg;base64,${spectatorFrame}`} alt="AI View" className="w-full h-full object-cover opacity-80 group-hover:opacity-100 transition-opacity" />
                        ) : (
                          <div className="absolute inset-0 flex flex-col items-center justify-center text-zinc-600">
                            <Loader2 className="w-6 h-6 animate-spin mb-2" />
                            <span className="text-[10px] uppercase tracking-widest">Waiting for stream frame...</span>
                          </div>
                        )}
                        <div className="absolute top-2 left-2 bg-black/60 px-2 py-0.5 rounded text-[8px] font-mono text-[#CCFF00] flex items-center gap-1 border border-[#CCFF00]/30">
                          <div className="w-1.5 h-1.5 rounded-full bg-red-500 animate-pulse" />AI_VIEW_LIVE
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              )}

              <div className="flex flex-wrap gap-3">
                {match.status === 'open' && !isCreator && (
                  <Button onClick={handleJoin} disabled={actionLoading} className="bg-[#CCFF00] text-black font-bold hover:bg-[#B3E600]">
                    {actionLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Join Match'}
                  </Button>
                )}
                {match.status === 'open' && isCreator && (
                  <Button onClick={handleCancel} disabled={actionLoading} variant="outline" className="border-[#FF3B30] text-[#FF3B30] hover:bg-[#FF3B30]/10">
                    {actionLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Cancel Match'}
                  </Button>
                )}
              </div>
            </CardContent>
          </Card>

          {/* Chat Section */}
          <Card className="bg-[#121212] border-white/10 flex flex-col h-[400px]">
            <CardHeader className="p-4 border-b border-white/5 flex flex-row items-center justify-between">
              <CardTitle className="text-sm font-black uppercase italic flex items-center gap-2">
                <MessageSquare className="w-4 h-4 text-[#7000FF]" /> Match Chat
              </CardTitle>
              <div className="flex items-center gap-1">
                <div className={`w-2 h-2 rounded-full ${isConnected ? 'bg-green-500' : 'bg-red-500'}`} />
                <span className="text-[10px] uppercase text-zinc-500">{isConnected ? 'Live' : 'Offline'}</span>
              </div>
            </CardHeader>
            <CardContent className="flex-1 p-0 flex flex-col overflow-hidden">
              <div ref={chatContainerRef} className="flex-1 overflow-y-auto p-4 space-y-4">
                {messages.length === 0 ? (
                  <div className="h-full flex flex-col items-center justify-center text-zinc-600 italic">
                    <p className="text-xs">No messages yet. Say hello!</p>
                  </div>
                ) : (
                  messages.map((msg, i) => (
                    <div key={msg.id || i} className={`flex flex-col ${msg.user_id === user?.id ? 'items-end' : 'items-start'}`}>
                      <div className={`max-w-[80%] px-3 py-2 rounded-sm text-sm ${msg.user_id === user?.id ? 'bg-[#7000FF] text-white' : 'bg-white/5 text-zinc-300'}`}>
                        <p className="text-[10px] font-bold opacity-50 mb-1">{msg.username}</p>
                        <p>{msg.text}</p>
                      </div>
                    </div>
                  ))
                )}
              </div>
              <form onSubmit={handleSendMessage} className="p-4 border-t border-white/5 bg-black/20 flex gap-2">
                <Input value={newMessage} onChange={(e) => setNewMessage(e.target.value)} placeholder="Type a message..." className="bg-transparent border-white/10 focus:border-[#7000FF] h-10" />
                <Button type="submit" disabled={!newMessage.trim()} className="bg-[#7000FF] hover:bg-[#7000FF]/80 h-10 px-4"><Send className="w-4 h-4" /></Button>
              </form>
            </CardContent>
          </Card>
        </div>

        {/* Info Sidebar */}
        <div className="space-y-6">
          <Card className="bg-[#121212] border-white/10">
            <CardHeader className="p-4 border-b border-white/5">
              <CardTitle className="text-xs font-black uppercase italic">Match Rules</CardTitle>
            </CardHeader>
            <CardContent className="p-4 space-y-3 text-[11px] text-zinc-500 font-bold uppercase tracking-tight">
              <div className="flex items-start gap-2">
                <div className="w-4 h-4 rounded-full bg-[#CCFF00]/20 flex items-center justify-center text-[#CCFF00]">1</div>
                <p>Both players must click "END MATCH" when done.</p>
              </div>
              <div className="flex items-start gap-2">
                <div className="w-4 h-4 rounded-full bg-[#CCFF00]/20 flex items-center justify-center text-[#CCFF00]">2</div>
                <p>Agreement on winner leads to instant payout.</p>
              </div>
              <div className="flex items-start gap-2">
                <div className="w-4 h-4 rounded-full bg-red-500/20 flex items-center justify-center text-red-500">3</div>
                <p>Conflicts trigger AI MODE - screenshots required.</p>
              </div>
              <div className="flex items-start gap-2">
                <div className="w-4 h-4 rounded-full bg-red-500/20 flex items-center justify-center text-red-500">4</div>
                <p>False reports result in a permanent ban.</p>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>

      {/* Popups */}
      <Dialog open={showWinnerSelection} onOpenChange={setShowWinnerSelection}>
        <DialogContent className="bg-[#0A0A0A] border-2 border-[#CCFF00] p-0 overflow-hidden max-w-md">
          <div className="bg-[#CCFF00] p-4 text-center">
            <h2 className="text-2xl font-black italic uppercase text-black tracking-tighter">WHO WON THE MATCH?</h2>
            <p className="text-black/70 text-xs font-bold uppercase">Honesty is key - Opponent must agree or AI will decide</p>
          </div>
          <div className="p-8 space-y-4">
            <Button onClick={() => setSelectedWinner(user.id)} className={`w-full h-16 text-lg font-black uppercase italic border-2 transition-all rounded-none ${selectedWinner === user.id ? 'bg-[#CCFF00] text-black border-[#CCFF00]' : 'bg-transparent text-white border-white/20 hover:border-[#CCFF00]'}`}>I WON THIS MATCH</Button>
            <div className="text-center text-zinc-600 font-bold uppercase text-[10px]">OR</div>
            <Button onClick={() => setSelectedWinner(isCreator ? match.opponent_id : match.creator_id)} className={`w-full h-16 text-lg font-black uppercase italic border-2 transition-all rounded-none ${selectedWinner && selectedWinner !== user.id ? 'bg-red-600 text-white border-red-600' : 'bg-transparent text-white border-white/20 hover:border-red-600'}`}>OPPONENT WON</Button>
            <div className="pt-4">
              <Button onClick={handleSubmitResult} disabled={!selectedWinner || actionLoading} className="w-full bg-white text-black h-12 font-black uppercase tracking-widest hover:bg-[#CCFF00] transition-colors">{actionLoading ? <Loader2 className="w-5 h-5 animate-spin" /> : 'CONFIRM RESULT'}</Button>
              <p className="text-[9px] text-zinc-500 mt-3 text-center uppercase tracking-tight">If opponent doesn't respond in 5 minutes, you win automatically.</p>
            </div>
          </div>
        </DialogContent>
      </Dialog>

      <Dialog open={showEvidenceDialog} onOpenChange={setShowEvidenceDialog}>
        <DialogContent className="bg-[#0A0A0A] border-2 border-red-600 p-0 overflow-hidden max-w-lg">
          <div className="bg-red-600 p-4 text-center">
            <h2 className="text-2xl font-black italic uppercase text-white tracking-tighter flex items-center justify-center gap-2"><Brain className="w-6 h-6" /> AI MODE ACTIVE</h2>
            <p className="text-white/70 text-xs font-bold uppercase">Conflicting results detected. AI Spectator requires proof.</p>
          </div>
          <div className="p-6 space-y-6">
            <div onClick={() => fileInputRef.current?.click()} className="aspect-video border-2 border-dashed border-white/10 rounded-none flex flex-col items-center justify-center cursor-pointer hover:border-red-500/50 hover:bg-white/5 transition-all overflow-hidden relative group">
              {evidenceFile ? (
                <><img src={URL.createObjectURL(evidenceFile)} alt="Evidence" className="w-full h-full object-cover" /><div className="absolute inset-0 bg-black/60 flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity"><p className="text-xs font-black uppercase italic">CHANGE SCREENSHOT</p></div></>
              ) : (
                <><Camera className="w-10 h-10 text-zinc-700 mb-2" /><p className="text-sm font-black text-zinc-500 uppercase italic">CLICK TO UPLOAD VICTORY SCREENSHOT</p><p className="text-[10px] text-zinc-600 mt-1 uppercase">JPG, PNG (Max 10MB)</p></>
              )}
            </div>
            <input type="file" ref={fileInputRef} onChange={(e) => setEvidenceFile(e.target.files[0])} className="hidden" accept="image/*" />
            <div className="space-y-2">
              <Label className="text-[10px] font-black text-zinc-500 uppercase tracking-widest">Additional Details (Optional)</Label>
              <Textarea value={evidenceDescription} onChange={(e) => setEvidenceDescription(e.target.value)} placeholder="e.g. My score is on the left, opponent disconnected..." className="bg-[#121212] border-white/10 rounded-none min-h-[80px] text-sm focus:border-red-500 outline-none" />
            </div>
            <Button onClick={handleEvidenceSubmit} disabled={!evidenceFile || uploadingEvidence} className="w-full bg-red-600 text-white h-14 font-black uppercase tracking-widest hover:bg-red-700 shadow-[0_0_20px_rgba(220,38,38,0.3)]">{uploadingEvidence ? <Loader2 className="w-6 h-6 animate-spin" /> : 'SUBMIT PROOF TO AI'}</Button>
            <div className="bg-red-600/10 border border-red-600/30 p-3">
              <p className="text-[9px] text-red-400 font-bold uppercase leading-tight"><AlertTriangle className="w-3 h-3 inline mr-1" />False reporting will result in a PERMANENT BAN. AI analysis takes 1 hour to complete.</p>
            </div>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default MatchDetail;
