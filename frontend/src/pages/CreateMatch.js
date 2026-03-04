import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { createMatch, getGames } from '../services/api';
import { toast } from 'sonner';
import {
  ArrowLeft,
  Gamepad2,
  DollarSign,
  Loader2,
  Info,
  Smartphone,
  Monitor,
  Link,
  Brain
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Card, CardContent } from '../components/ui/card';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../components/ui/select';

const CreateMatch = () => {
  const navigate = useNavigate();
  const { user, refreshUser } = useAuth();
  const [games, setGames] = useState([]);
  const [loading, setLoading] = useState(false);
  const [platformFilter, setPlatformFilter] = useState('all');
  const [formData, setFormData] = useState({
    game_id: '',
    bet_amount: '',
    description: '',
    stream_url: ''
  });

  useEffect(() => {
    const fetchGames = async () => {
      try {
        const gamesData = await getGames();
        setGames(gamesData);
      } catch (error) {
        toast.error('Failed to load games');
      }
    };
    fetchGames();
  }, []);

  const filteredGames = platformFilter === 'all' 
    ? games 
    : games.filter(g => g.platform?.toLowerCase() === platformFilter.toLowerCase());

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!formData.game_id) {
      toast.error('Please select a game');
      return;
    }
    
    const betAmount = parseFloat(formData.bet_amount);
    if (isNaN(betAmount) || betAmount <= 0) {
      toast.error('Please enter a valid bet amount');
      return;
    }

    if (betAmount > (user?.wallet_balance || 0)) {
      toast.error('Insufficient balance');
      return;
    }

    setLoading(true);
    try {
      const match = await createMatch({
        game_id: formData.game_id,
        bet_amount: betAmount,
        match_type: '1v1',
        description: formData.description || null,
        stream_url: formData.stream_url || null
      });
      toast.success('Match created!');
      await refreshUser();
      navigate(`/matches/${match.id}`);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to create match');
    } finally {
      setLoading(false);
    }
  };

  const selectedGame = games.find(g => g.id === formData.game_id);
  const betAmount = parseFloat(formData.bet_amount) || 0;
  const potentialPrize = betAmount * 2 * 0.95;

  return (
    <div className="max-w-2xl mx-auto space-y-6" data-testid="create-match-page">
      <Button
        variant="ghost"
        onClick={() => navigate('/matches')}
        className="text-zinc-400 hover:text-white"
      >
        <ArrowLeft className="w-4 h-4 mr-2" />
        Back to Matches
      </Button>

      <div>
        <h1 className="text-2xl sm:text-3xl font-black uppercase">
          Create <span className="text-[#CCFF00]">Match</span>
        </h1>
        <p className="text-zinc-500 mt-1">Set up a 1v1 challenge</p>
      </div>

      <Card className="bg-[#121212] border-white/10">
        <CardContent className="p-6">
          <form onSubmit={handleSubmit} className="space-y-6">
            {/* Platform Selection */}
            <div className="space-y-2">
              <Label className="text-zinc-400">Platform</Label>
              <div className="flex gap-2">
                <Button
                  type="button"
                  variant={platformFilter === 'all' ? 'default' : 'outline'}
                  onClick={() => { setPlatformFilter('all'); setFormData({ ...formData, game_id: '' }); }}
                  className={platformFilter === 'all' ? 'bg-[#CCFF00] text-black hover:bg-[#b8e600]' : 'border-white/10'}
                >
                  All Games
                </Button>
                <Button
                  type="button"
                  variant={platformFilter === 'playstation' ? 'default' : 'outline'}
                  onClick={() => { setPlatformFilter('playstation'); setFormData({ ...formData, game_id: '' }); }}
                  className={platformFilter === 'playstation' ? 'bg-[#CCFF00] text-black hover:bg-[#b8e600]' : 'border-white/10'}
                >
                  <Monitor className="w-4 h-4 mr-2" />
                  PlayStation
                </Button>
                <Button
                  type="button"
                  variant={platformFilter === 'mobile' ? 'default' : 'outline'}
                  onClick={() => { setPlatformFilter('mobile'); setFormData({ ...formData, game_id: '' }); }}
                  className={platformFilter === 'mobile' ? 'bg-[#CCFF00] text-black hover:bg-[#b8e600]' : 'border-white/10'}
                >
                  <Smartphone className="w-4 h-4 mr-2" />
                  Mobile
                </Button>
              </div>
            </div>

            {/* Game Selection */}
            <div className="space-y-2">
              <Label className="text-zinc-400">Select Game</Label>
              <Select
                value={formData.game_id}
                onValueChange={(value) => setFormData({ ...formData, game_id: value })}
              >
                <SelectTrigger className="bg-[#0A0A0A] border-white/10 h-12" data-testid="game-select">
                  <SelectValue placeholder="Choose a game" />
                </SelectTrigger>
                <SelectContent className="bg-[#121212] border-white/10 max-h-64">
                  {filteredGames.map((game) => (
                    <SelectItem key={game.id} value={game.id}>
                      <div className="flex items-center gap-2">
                        {game.platform === 'Mobile' ? (
                          <Smartphone className="w-4 h-4 text-[#00BFFF]" />
                        ) : (
                          <Gamepad2 className="w-4 h-4 text-[#7000FF]" />
                        )}
                        {game.name}
                        <span className="text-xs text-zinc-500">({game.category})</span>
                      </div>
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            {/* Bet Amount */}
            <div className="space-y-2">
              <Label className="text-zinc-400">Bet Amount (USD)</Label>
              <div className="relative">
                <DollarSign className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-zinc-600" />
                <Input
                  type="number"
                  step="0.01"
                  min="1"
                  placeholder="10.00"
                  value={formData.bet_amount}
                  onChange={(e) => setFormData({ ...formData, bet_amount: e.target.value })}
                  className="pl-10 bg-[#0A0A0A] border-white/10 focus:border-[#CCFF00] h-12"
                  data-testid="bet-amount-input"
                />
              </div>
              <p className="text-xs text-zinc-500">
                Your balance: <span className="text-[#CCFF00]">${user?.wallet_balance?.toFixed(2) || '0.00'}</span>
              </p>
            </div>

            {/* Description */}
            <div className="space-y-2">
              <Label className="text-zinc-400">Rules / Description (Optional)</Label>
              <Textarea
                placeholder="e.g. No special characters, First to 10 points..."
                value={formData.description}
                onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                className="bg-[#0A0A0A] border-white/10 focus:border-[#CCFF00] min-h-[100px]"
                data-testid="description-input"
              />
            </div>

            {/* Stream URL */}
            <div className="space-y-2">
              <div className="flex items-center gap-2">
                <Label className="text-zinc-400">Live Stream URL (Optional)</Label>
                <div className="group relative">
                  <Info className="w-4 h-4 text-zinc-500 cursor-help" />
                  <div className="absolute bottom-full left-1/2 -translate-x-1/2 mb-2 w-48 p-2 bg-black border border-white/10 rounded text-[10px] text-zinc-400 hidden group-hover:block z-50">
                    Provide your Twitch, YouTube, or Kick stream URL for automatic AI win allocation!
                  </div>
                </div>
              </div>
              <div className="relative">
                <Link className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-zinc-600" />
                <Input
                  placeholder="https://twitch.tv/yourchannel"
                  value={formData.stream_url}
                  onChange={(e) => setFormData({ ...formData, stream_url: e.target.value })}
                  className="pl-10 bg-[#0A0A0A] border-white/10 focus:border-[#CCFF00] h-12"
                />
              </div>
              <p className="text-[10px] text-zinc-500 flex items-center gap-1">
                <Brain className="w-3 h-3 text-[#CCFF00]" />
                Enables AI Spectator for automatic winner detection
              </p>
            </div>

            {/* Summary */}
            {betAmount > 0 && selectedGame && (
              <div className="bg-[#0A0A0A] border border-white/10 rounded-sm p-4 space-y-3">
                <h3 className="font-bold text-sm uppercase text-zinc-500">Match Summary</h3>
                <div className="flex justify-between">
                  <span className="text-zinc-400">Game</span>
                  <span>{selectedGame.name}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-zinc-400">Your Stake</span>
                  <span className="font-mono text-[#CCFF00]">${betAmount.toFixed(2)}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-zinc-400">Total Pot</span>
                  <span className="font-mono">${(betAmount * 2).toFixed(2)}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-zinc-400">Platform Fee (10%)</span>
                  <span className="font-mono text-zinc-500">-${(betAmount * 2 * 0.05).toFixed(2)}</span>
                </div>
                <div className="flex justify-between pt-3 border-t border-white/10">
                  <span className="font-bold">Winner Prize</span>
                  <span className="font-mono text-xl text-[#CCFF00]">${potentialPrize.toFixed(2)}</span>
                </div>
              </div>
            )}

            {/* Info */}
            <div className="flex items-start gap-3 p-4 bg-[#7000FF]/10 border border-[#7000FF]/30 rounded-sm">
              <Info className="w-5 h-5 text-[#7000FF] flex-shrink-0 mt-0.5" />
              <div className="text-sm text-zinc-400">
                <p className="font-medium text-white mb-1">How it works:</p>
                <ul className="space-y-1">
                  <li>• Your bet amount will be locked until the match ends</li>
                  <li>• Wait for an opponent to join your match</li>
                  <li>• Play your game on PlayStation</li>
                  <li>• Both players report the winner to release funds</li>
                </ul>
              </div>
            </div>

            <Button
              type="submit"
              disabled={loading || !formData.game_id || !formData.bet_amount}
              className="w-full h-12 bg-[#CCFF00] text-black font-bold uppercase tracking-wide hover:bg-[#B3E600]"
              data-testid="create-match-submit-btn"
            >
              {loading ? (
                <Loader2 className="w-5 h-5 animate-spin" />
              ) : (
                'Create Match'
              )}
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
};

export default CreateMatch;
