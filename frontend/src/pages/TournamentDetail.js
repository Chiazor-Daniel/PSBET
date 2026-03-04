import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { getTournament, joinTournament } from '../services/api';
import { toast } from 'sonner';
import axios from 'axios';
import { 
  ArrowLeft,
  Trophy,
  Users,
  DollarSign,
  Clock,
  Loader2,
  User,
  Crown,
  XCircle,
  Play,
  Swords,
  ChevronRight,
  Check,
  AlertTriangle,
  Upload,
  Image as ImageIcon,
  Brain,
  Camera,
  Timer,
  Scale
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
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

const API = process.env.REACT_APP_BACKEND_URL || 'http://127.0.0.1:8000';

const TournamentDetail = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user, refreshUser } = useAuth();
  const [tournament, setTournament] = useState(null);
  const [bracket, setBracket] = useState(null);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  const [showCancelDialog, setShowCancelDialog] = useState(false);
  const [showStartDialog, setShowStartDialog] = useState(false);
  const [showReportDialog, setShowReportDialog] = useState(false);
  const [showEvidenceDialog, setShowEvidenceDialog] = useState(false);
  const [selectedMatch, setSelectedMatch] = useState(null);
  const [selectedWinner, setSelectedWinner] = useState('');
  const [evidenceDescription, setEvidenceDescription] = useState('');
  const [evidenceFile, setEvidenceFile] = useState(null);
  const [uploadingEvidence, setUploadingEvidence] = useState(false);
  const fileInputRef = React.useRef(null);

  useEffect(() => {
    fetchTournament();
  }, [id]);

  const fetchTournament = async () => {
    try {
      const data = await getTournament(id);
      setTournament(data);
      
      // Fetch bracket if tournament has started
      if (data.status === 'in_progress' || data.status === 'completed') {
        await fetchBracket();
      }
    } catch (error) {
      toast.error('Tournament not found');
      navigate('/tournaments');
    } finally {
      setLoading(false);
    }
  };

  const fetchBracket = async () => {
    try {
      const token = localStorage.getItem('token');
      const response = await axios.get(`${API}/api/tournaments/${id}/bracket`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {}
      });
      setBracket(response.data);
    } catch (error) {
      console.error('Failed to fetch bracket:', error);
    }
  };

  const handleEndMatch = async (match) => {
    try {
      const token = localStorage.getItem('token');
      await axios.post(`${API}/api/tournaments/${id}/matches/${match.id}/end`, {}, {
        headers: { Authorization: `Bearer ${token}` }
      });
      toast.info("Waiting for opponent to also click end...");
      await fetchBracket();
    } catch (err) {
      toast.error(err.response?.data?.detail || "Failed to end match");
    }
  };

  const handleJoin = async () => {
    setActionLoading(true);
    try {
      await joinTournament(id);
      toast.success('Successfully joined tournament!');
      await fetchTournament();
      await refreshUser();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to join tournament');
    } finally {
      setActionLoading(false);
    }
  };

  const handleCancel = async () => {
    setActionLoading(true);
    try {
      const token = localStorage.getItem('token');
      const response = await axios.post(
        `${API}/api/tournaments/${id}/cancel`,
        {},
        { headers: { Authorization: `Bearer ${token}` } }
      );
      toast.success(`Tournament cancelled! ${response.data.refunded_participants} participants refunded.`);
      setShowCancelDialog(false);
      await refreshUser();
      navigate('/tournaments');
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to cancel tournament');
    } finally {
      setActionLoading(false);
    }
  };

  const handleStart = async () => {
    setActionLoading(true);
    try {
      const token = localStorage.getItem('token');
      const response = await axios.post(
        `${API}/api/tournaments/${id}/start`,
        {},
        { headers: { Authorization: `Bearer ${token}` } }
      );
      toast.success(`Tournament started! ${response.data.total_rounds} rounds created.`);
      setShowStartDialog(false);
      await fetchTournament();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to start tournament');
    } finally {
      setActionLoading(false);
    }
  };

  const handleReportResult = async () => {
    if (!selectedMatch || !selectedWinner) return;
    
    setActionLoading(true);
    try {
      const token = localStorage.getItem('token');
      const response = await axios.post(
        `${API}/api/tournaments/${id}/matches/${selectedMatch.id}/report?reported_winner=${selectedWinner === user.id ? 'self' : 'opponent'}`,
        {},
        { headers: { Authorization: `Bearer ${token}` } }
      );
      
      if (response.data.status === 'evidence_collection') {
        toast.success("Results conflict! Entering AI Mode.");
        setShowReportDialog(false);
        setShowEvidenceDialog(true);
      } else {
        toast.success(response.data.message);
        setShowReportDialog(false);
      }
      
      setSelectedMatch(null);
      setSelectedWinner('');
      await fetchTournament();
      await fetchBracket();
      await refreshUser();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to report result');
    } finally {
      setActionLoading(false);
    }
  };

  const handleEvidenceSubmit = async () => {
    if (!selectedMatch || !evidenceFile) {
      toast.error('Please select a screenshot');
      return;
    }

    setUploadingEvidence(true);
    try {
      const token = localStorage.getItem('token');
      const formData = new FormData();
      formData.append('file', evidenceFile);
      if (evidenceDescription) {
        formData.append('description', evidenceDescription);
      }

      await axios.post(
        `${API}/api/tournaments/${id}/matches/${selectedMatch.id}/evidence`,
        formData,
        { 
          headers: { 
            Authorization: `Bearer ${token}`,
            'Content-Type': 'multipart/form-data'
          } 
        }
      );

      toast.success('Evidence submitted successfully!');
      setShowEvidenceDialog(false);
      setEvidenceFile(null);
      setEvidenceDescription('');
      await fetchBracket();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to submit evidence');
    } finally {
      setUploadingEvidence(false);
    }
  };

  const openReportDialog = (match) => {
    setSelectedMatch(match);
    if (match.status === 'disputed') {
      setShowEvidenceDialog(true);
    } else {
      setShowReportDialog(true);
    }
  };

  const BracketMatch = ({ match, onReportResult }) => {
    const isUserMatch = match.player1_id === user?.id || match.player2_id === user?.id;
    const hasUserEnded = match.player1_id === user?.id ? match.player1_ended_match : match.player2_ended_match;
    const bothEnded = match.player1_ended_match && match.player2_ended_match;

    const getStatusColor = (status) => {
      switch (status) {
        case 'completed': return 'border-[#00F0FF]';
        case 'ready': return 'border-[#CCFF00]';
        case 'in_progress': return 'border-[#FF3B30]';
        case 'disputed': return 'border-orange-500';
        default: return 'border-white/10';
      }
    };

    return (
      <div className={`bg-[#0A0A0A] border-2 ${getStatusColor(match.status)} rounded-sm p-3 w-48 relative shadow-lg`}>
        {match.status === 'disputed' && (
          <div className="absolute -top-2 -right-2 bg-orange-500 text-white rounded-full p-1 shadow-lg animate-pulse z-10">
            <AlertTriangle className="w-3 h-3" />
          </div>
        )}
        
        {/* Player 1 */}
        <div className={`flex items-center justify-between p-2 rounded-sm mb-1 ${
          match.winner_id === match.player1_id ? 'bg-[#CCFF00]/20' : 'bg-white/5'
        }`}>
          <span className={`text-[11px] truncate uppercase font-bold ${
            match.winner_id === match.player1_id ? 'text-[#CCFF00]' : 'text-zinc-400'
          }`}>
            {match.player1_username || 'TBD'}
          </span>
          {match.winner_id === match.player1_id && (
            <Trophy className="w-3 h-3 text-[#CCFF00] flex-shrink-0" />
          )}
        </div>
        
        {/* VS Divider */}
        <div className="text-center text-[10px] font-black text-zinc-700 py-1 italic tracking-tighter">VS</div>
        
        {/* Player 2 */}
        <div className={`flex items-center justify-between p-2 rounded-sm ${
          match.winner_id === match.player2_id ? 'bg-[#CCFF00]/20' : 'bg-white/5'
        }`}>
          <span className={`text-[11px] truncate uppercase font-bold ${
            match.winner_id === match.player2_id ? 'text-[#CCFF00]' : 'text-zinc-400'
          }`}>
            {match.player2_username || 'TBD'}
          </span>
          {match.winner_id === match.player2_id && (
            <Trophy className="w-3 h-3 text-[#CCFF00] flex-shrink-0" />
          )}
        </div>
        
        {/* Status/Action */}
        <div className="mt-3">
          {match.status === 'completed' ? (
            <div className="text-center text-[10px] font-black uppercase text-[#00F0FF] italic tracking-widest">Completed</div>
          ) : match.status === 'disputed' && isUserMatch ? (
            <Button
              size="sm"
              onClick={() => onReportResult(match)}
              className="w-full bg-orange-600 text-white text-[10px] font-black uppercase italic h-7 rounded-none hover:bg-orange-700"
            >
              SUBMIT PROOF
            </Button>
          ) : match.status === 'disputed' ? (
            <div className="text-center text-[10px] font-black uppercase text-orange-500 italic">Disputed</div>
          ) : (match.status === 'ready' || match.status === 'in_progress') && isUserMatch ? (
            <div className="space-y-2">
              {!bothEnded ? (
                <Button
                  size="sm"
                  onClick={() => handleEndMatch(match)}
                  disabled={hasUserEnded}
                  className={`w-full text-[10px] font-black uppercase italic h-7 rounded-none ${
                    hasUserEnded ? 'bg-zinc-800 text-zinc-500' : 'bg-red-600 text-white hover:bg-red-700'
                  }`}
                >
                  {hasUserEnded ? 'WAITING...' : 'END MATCH'}
                </Button>
              ) : (
                <Button
                  size="sm"
                  onClick={() => onReportResult(match)}
                  className="w-full bg-[#CCFF00] text-black text-[10px] font-black uppercase italic h-7 rounded-none hover:bg-[#B3E600] animate-bounce"
                >
                  REPORT RESULT
                </Button>
              )}
            </div>
          ) : (match.status === 'ready' || match.status === 'in_progress') ? (
            <div className="text-center text-[10px] font-black uppercase text-[#CCFF00] italic">Live</div>
          ) : (
            <div className="text-center text-[10px] font-black uppercase text-zinc-600 italic">Pending</div>
          )}
        </div>
      </div>
    );
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="w-8 h-8 border-2 border-[#CCFF00] border-t-transparent rounded-full animate-spin"></div>
      </div>
    );
  }

  if (!tournament) return null;

  const isCreator = tournament.creator_id === user?.id;
  const isParticipant = tournament.participants?.some(p => p.id === user?.id);
  const canJoin = !isParticipant && tournament.participants?.length < tournament.max_participants;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div className="space-y-4">
          <Button
            variant="ghost"
            onClick={() => navigate('/tournaments')}
            className="text-zinc-400 hover:text-white p-0 h-auto"
          >
            <ArrowLeft className="w-4 h-4 mr-2" />
            Back to Tournaments
          </Button>
          <div>
            <div className="flex items-center gap-3 mb-2">
              <h1 className="text-3xl font-black uppercase italic italic">{tournament.name}</h1>
              <div className="bg-[#CCFF00]/20 text-[#CCFF00] text-[10px] font-bold px-2 py-1 rounded-sm uppercase italic">
                {tournament.status}
              </div>
            </div>
            <p className="text-zinc-500 text-sm max-w-2xl">{tournament.description}</p>
          </div>
        </div>
        
        <div className="bg-[#121212] border border-white/10 p-4 rounded-sm min-w-[200px] text-right">
          <p className="text-xs text-zinc-500 uppercase font-bold mb-1">Total Prize Pool</p>
          <p className="text-4xl font-black italic text-[#CCFF00]">${tournament.prize_pool}</p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Main Content - Bracket */}
        <div className="lg:col-span-3">
          <Card className="bg-[#121212] border-white/10 overflow-hidden">
            <CardHeader className="border-b border-white/5 bg-white/5">
              <div className="flex items-center justify-between">
                <CardTitle className="text-sm font-black uppercase italic flex items-center gap-2">
                  <Swords className="w-4 h-4 text-[#CCFF00]" /> Tournament Bracket
                </CardTitle>
                {tournament.status === 'in_progress' && (
                  <div className="text-[10px] font-bold text-zinc-400 flex items-center gap-4">
                    <div className="flex items-center gap-1"><div className="w-2 h-2 rounded-full bg-[#CCFF00]" /> READY</div>
                    <div className="flex items-center gap-1"><div className="w-2 h-2 rounded-full bg-red-600" /> LIVE</div>
                    <div className="flex items-center gap-1"><div className="w-2 h-2 rounded-full bg-[#00F0FF]" /> DONE</div>
                  </div>
                )}
              </div>
            </CardHeader>
            <CardContent className="p-0 overflow-x-auto">
              {bracket ? (
                <div className="p-8 flex gap-12 min-w-max">
                  {Object.entries(bracket.rounds).map(([roundNum, matches]) => (
                    <div key={roundNum} className="flex flex-col justify-around gap-8">
                      <div className="text-center mb-4">
                        <span className="text-[10px] font-black uppercase text-zinc-500 bg-white/5 px-3 py-1 rounded-full border border-white/10 italic">
                          Round {roundNum}
                        </span>
                      </div>
                      {matches.map((match) => (
                        <BracketMatch 
                          key={match.id} 
                          match={match} 
                          onReportResult={openReportDialog}
                        />
                      ))}
                    </div>
                  ))}
                </div>
              ) : (
                <div className="p-12 text-center text-zinc-500">
                  {tournament.status === 'open' ? (
                    <div className="space-y-4">
                      <Users className="w-12 h-12 text-zinc-800 mx-auto" />
                      <p className="text-sm uppercase font-bold">Bracket will appear once tournament starts</p>
                    </div>
                  ) : (
                    <Loader2 className="w-8 h-8 animate-spin mx-auto" />
                  )}
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Sidebar */}
        <div className="space-y-6">
          {/* Quick Stats */}
          <Card className="bg-[#121212] border-white/10">
            <CardContent className="p-4 space-y-4">
              <div className="flex items-center justify-between">
                <span className="text-xs text-zinc-500 uppercase font-bold">Entry Fee</span>
                <span className="font-black italic text-[#CCFF00]">${tournament.entry_fee}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-xs text-zinc-500 uppercase font-bold">Format</span>
                <span className="text-xs font-bold uppercase italic">Single Elim</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-xs text-zinc-500 uppercase font-bold">Creator</span>
                <span className="text-xs font-bold uppercase italic">{tournament.creator_username}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-xs text-zinc-500 uppercase font-bold">Participants</span>
                <span className="text-xs font-bold uppercase italic">{tournament.participants?.length}/{tournament.max_participants}</span>
              </div>
            </CardContent>
          </Card>

          {/* Actions */}
          {tournament.status === 'open' && (
            <div className="space-y-3">
              {canJoin && (
                <Button
                  onClick={handleJoin}
                  disabled={actionLoading}
                  className="w-full h-12 bg-[#CCFF00] text-black font-black uppercase italic hover:bg-[#B3E600] shadow-[0_0_15px_rgba(204,255,0,0.2)]"
                >
                  {actionLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : `JOIN TOURNAMENT`}
                </Button>
              )}

              {isParticipant && (
                <div className="bg-[#CCFF00]/10 border border-[#CCFF00]/30 rounded-sm p-4 text-center">
                  <p className="text-[#CCFF00] font-black uppercase italic italic">YOU ARE REGISTERED</p>
                </div>
              )}

              {isCreator && tournament.participants?.length >= 2 && (
                <Button
                  onClick={() => setShowStartDialog(true)}
                  className="w-full h-12 bg-[#7000FF] text-white font-black uppercase italic hover:bg-[#7000FF]/80"
                >
                  <Play className="w-4 h-4 mr-2" />
                  START TOURNAMENT
                </Button>
              )}

              {isCreator && tournament.participants?.length <= 1 && (
                <Button
                  onClick={() => setShowCancelDialog(true)}
                  variant="outline"
                  className="w-full h-12 border-[#FF3B30]/50 text-[#FF3B30] font-black uppercase italic hover:bg-[#FF3B30]/10"
                >
                  <XCircle className="w-4 h-4 mr-2" />
                  CANCEL
                </Button>
              )}
            </div>
          )}

          {/* Rules Card */}
          <Card className="bg-[#121212] border-white/10">
            <CardHeader className="p-4 border-b border-white/5">
              <CardTitle className="text-xs font-black uppercase italic">Rules & Info</CardTitle>
            </CardHeader>
            <CardContent className="p-4 space-y-3">
              <div className="flex items-start gap-2">
                <div className="w-4 h-4 rounded-full bg-[#CCFF00]/20 flex items-center justify-center text-[10px] text-[#CCFF00] font-bold">1</div>
                <p className="text-[10px] text-zinc-500 uppercase font-bold">Single elimination format</p>
              </div>
              <div className="flex items-start gap-2">
                <div className="w-4 h-4 rounded-full bg-[#CCFF00]/20 flex items-center justify-center text-[10px] text-[#CCFF00] font-bold">2</div>
                <p className="text-[10px] text-zinc-500 uppercase font-bold">Winner takes entire pool</p>
              </div>
              <div className="flex items-start gap-2">
                <div className="w-4 h-4 rounded-full bg-[#CCFF00]/20 flex items-center justify-center text-[10px] text-[#CCFF00] font-bold">3</div>
                <p className="text-[10px] text-zinc-500 uppercase font-bold">AI Spectator active in bracket</p>
              </div>
              <div className="flex items-start gap-2">
                <div className="w-4 h-4 rounded-full bg-red-500/20 flex items-center justify-center text-[10px] text-red-500 font-bold">!</div>
                <p className="text-[10px] text-red-500 uppercase font-bold">5-minute reporting deadline</p>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>

      {/* Cancel Dialog */}
      <Dialog open={showCancelDialog} onOpenChange={setShowCancelDialog}>
        <DialogContent className="bg-[#0A0A0A] border-2 border-[#FF3B30] p-0 overflow-hidden max-w-md">
          <div className="bg-[#FF3B30] p-4 text-center">
            <h2 className="text-2xl font-black italic uppercase text-white tracking-tighter">CANCEL TOURNAMENT?</h2>
          </div>
          <div className="p-6 text-center space-y-6">
            <p className="text-sm font-bold uppercase text-zinc-400">This will refund your entry fee and delete the tournament.</p>
            <div className="flex gap-3">
              <Button variant="outline" onClick={() => setShowCancelDialog(false)} className="flex-1 rounded-none border-white/20 uppercase font-black">NO, KEEP IT</Button>
              <Button onClick={handleCancel} disabled={actionLoading} className="flex-1 rounded-none bg-[#FF3B30] text-white uppercase font-black hover:bg-red-700">YES, CANCEL</Button>
            </div>
          </div>
        </DialogContent>
      </Dialog>

      {/* Start Dialog */}
      <Dialog open={showStartDialog} onOpenChange={setShowStartDialog}>
        <DialogContent className="bg-[#0A0A0A] border-2 border-[#7000FF] p-0 overflow-hidden max-w-md">
          <div className="bg-[#7000FF] p-4 text-center">
            <h2 className="text-2xl font-black italic uppercase text-white tracking-tighter">START THE ARENA?</h2>
          </div>
          <div className="p-6 space-y-6">
            <div className="bg-white/5 p-4 border border-white/10">
              <div className="flex justify-between mb-2">
                <span className="text-xs uppercase font-bold text-zinc-500">Participants</span>
                <span className="text-xs uppercase font-black text-white">{tournament?.participants?.length} Players</span>
              </div>
              <div className="flex justify-between">
                <span className="text-xs uppercase font-bold text-zinc-500">Prize Pool</span>
                <span className="text-xs uppercase font-black text-[#CCFF00]">${tournament?.prize_pool}</span>
              </div>
            </div>
            <Button onClick={handleStart} disabled={actionLoading} className="w-full h-12 rounded-none bg-[#CCFF00] text-black uppercase font-black italic hover:bg-[#B3E600]">GENERATE BRACKET & START</Button>
          </div>
        </DialogContent>
      </Dialog>

      {/* Report Result Dialog - High Stakes Style */}
      <Dialog open={showReportDialog} onOpenChange={setShowReportDialog}>
        <DialogContent className="bg-[#0A0A0A] border-2 border-[#CCFF00] p-0 overflow-hidden max-w-md">
          <div className="bg-[#CCFF00] p-4 text-center">
            <h2 className="text-2xl font-black italic uppercase text-black tracking-tighter">WHO WON THE ROUND?</h2>
            <p className="text-black/70 text-[10px] font-black uppercase">Winners advance. Losers are eliminated.</p>
          </div>
          
          <div className="p-8 space-y-4">
            <Button 
              onClick={() => setSelectedWinner(user.id)}
              className={`w-full h-16 text-lg font-black uppercase italic border-2 transition-all rounded-none ${
                selectedWinner === user.id ? 'bg-[#CCFF00] text-black border-[#CCFF00]' : 'bg-transparent text-white border-white/20 hover:border-[#CCFF00]'
              }`}
            >
              I WON THIS ROUND
            </Button>
            
            <div className="text-center text-zinc-600 font-bold uppercase text-[10px]">OR</div>
            
            <Button 
              onClick={() => setSelectedWinner(selectedMatch?.player1_id === user.id ? selectedMatch?.player2_id : selectedMatch?.player1_id)}
              className={`w-full h-16 text-lg font-black uppercase italic border-2 transition-all rounded-none ${
                selectedWinner && selectedWinner !== user.id ? 'bg-red-600 text-white border-red-600' : 'bg-transparent text-white border-white/20 hover:border-red-600'
              }`}
            >
              OPPONENT WON
            </Button>

            <div className="pt-4">
              <Button 
                onClick={handleReportResult}
                disabled={!selectedWinner || actionLoading}
                className="w-full bg-white text-black h-12 font-black uppercase tracking-widest hover:bg-[#CCFF00] transition-colors"
              >
                {actionLoading ? <Loader2 className="w-5 h-5 animate-spin" /> : 'CONFIRM RESULT'}
              </Button>
              <p className="text-[9px] text-zinc-500 mt-3 text-center uppercase tracking-tight">
                If opponent doesn't respond in 5 minutes, you advance automatically.
              </p>
            </div>
          </div>
        </DialogContent>
      </Dialog>

      {/* AI Mode Evidence Dialog */}
      <Dialog open={showEvidenceDialog} onOpenChange={setShowEvidenceDialog}>
        <DialogContent className="bg-[#0A0A0A] border-2 border-red-600 p-0 overflow-hidden max-w-lg">
          <div className="bg-red-600 p-4 text-center">
            <h2 className="text-2xl font-black italic uppercase text-white tracking-tighter flex items-center justify-center gap-2">
              <Brain className="w-6 h-6" /> AI MODE ACTIVE
            </h2>
            <p className="text-white/70 text-xs font-bold uppercase">Bracket dispute detected. AI requires proof to advance the winner.</p>
          </div>
          
          <div className="p-6 space-y-6">
            <div 
              onClick={() => fileInputRef.current?.click()}
              className="aspect-video border-2 border-dashed border-white/10 rounded-none flex flex-col items-center justify-center cursor-pointer hover:border-red-500/50 hover:bg-white/5 transition-all overflow-hidden relative group"
            >
              {evidenceFile ? (
                <>
                  <img 
                    src={URL.createObjectURL(evidenceFile)} 
                    alt="Evidence" 
                    className="w-full h-full object-cover"
                  />
                  <div className="absolute inset-0 bg-black/60 flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity">
                    <p className="text-xs font-black uppercase italic">CHANGE SCREENSHOT</p>
                  </div>
                </>
              ) : (
                <>
                  <Camera className="w-10 h-10 text-zinc-700 mb-2" />
                  <p className="text-sm font-black text-zinc-500 uppercase italic">CLICK TO UPLOAD VICTORY SCREENSHOT</p>
                  <p className="text-[10px] text-zinc-600 mt-1 uppercase">JPG, PNG (Max 10MB)</p>
                </>
              )}
            </div>
            
            <input 
              type="file" 
              ref={fileInputRef}
              onChange={(e) => setEvidenceFile(e.target.files[0])}
              className="hidden" 
              accept="image/*"
            />

            <div className="space-y-2">
              <Label className="text-[10px] font-black text-zinc-500 uppercase tracking-widest">Match Notes (Optional)</Label>
              <Textarea
                value={evidenceDescription}
                onChange={(e) => setEvidenceDescription(e.target.value)}
                placeholder="e.g. My FIFA team won 3-1, My score is on the left..."
                className="bg-[#121212] border-white/10 rounded-none min-h-[80px] text-sm focus:border-red-500 outline-none"
              />
            </div>

            <Button 
              onClick={handleEvidenceSubmit}
              disabled={!evidenceFile || uploadingEvidence}
              className="w-full bg-red-600 text-white h-14 font-black uppercase tracking-widest hover:bg-red-700 shadow-[0_0_20px_rgba(220,38,38,0.3)]"
            >
              {uploadingEvidence ? <Loader2 className="w-6 h-6 animate-spin" /> : 'SUBMIT PROOF TO AI'}
            </Button>
            
            <div className="bg-red-600/10 border border-red-600/30 p-3">
              <p className="text-[9px] text-red-400 font-bold uppercase leading-tight">
                <AlertTriangle className="w-3 h-3 inline mr-1" />
                False reporting in a tournament will result in a PERMANENT BAN.
              </p>
            </div>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default TournamentDetail;
