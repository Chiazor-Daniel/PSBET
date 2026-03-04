import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { createTournament, getGames } from '../services/api';
import { toast } from 'sonner';
import { 
  ArrowLeft,
  Trophy,
  DollarSign,
  Users,
  Loader2,
  Info,
  Smartphone,
  Monitor,
  Gamepad2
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

const CreateTournament = () => {
  const navigate = useNavigate();
  const { user, refreshUser } = useAuth();
  const [games, setGames] = useState([]);
  const [loading, setLoading] = useState(false);
  const [platformFilter, setPlatformFilter] = useState('all');
  const [formData, setFormData] = useState({
    name: '',
    game_id: '',
    entry_fee: '',
    max_participants: '8',
    description: ''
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
    
    if (!formData.name.trim()) {
      toast.error('Please enter a tournament name');
      return;
    }
    
    if (!formData.game_id) {
      toast.error('Please select a game');
      return;
    }
    
    const entryFee = parseFloat(formData.entry_fee);
    if (isNaN(entryFee) || entryFee <= 0) {
      toast.error('Please enter a valid entry fee');
      return;
    }

    if (entryFee > (user?.wallet_balance || 0)) {
      toast.error('Insufficient balance for entry fee');
      return;
    }

    setLoading(true);
    try {
      const tournament = await createTournament({
        name: formData.name,
        game_id: formData.game_id,
        entry_fee: entryFee,
        max_participants: parseInt(formData.max_participants),
        description: formData.description || null
      });
      toast.success('Tournament created!');
      await refreshUser();
      navigate(`/tournaments/${tournament.id}`);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to create tournament');
    } finally {
      setLoading(false);
    }
  };

  const entryFee = parseFloat(formData.entry_fee) || 0;
  const maxPlayers = parseInt(formData.max_participants) || 8;
  const potentialPrizePool = entryFee * maxPlayers;

  return (
    <div className="max-w-2xl mx-auto space-y-6" data-testid="create-tournament-page">
      <Button
        variant="ghost"
        onClick={() => navigate('/tournaments')}
        className="text-zinc-400 hover:text-white"
      >
        <ArrowLeft className="w-4 h-4 mr-2" />
        Back to Tournaments
      </Button>

      <div>
        <h1 className="text-2xl sm:text-3xl font-black uppercase">
          Create <span className="text-[#7000FF]">Tournament</span>
        </h1>
        <p className="text-zinc-500 mt-1">Organize a multi-player competition</p>
      </div>

      <Card className="bg-[#121212] border-white/10">
        <CardContent className="p-6">
          <form onSubmit={handleSubmit} className="space-y-6">
            {/* Tournament Name */}
            <div className="space-y-2">
              <Label className="text-zinc-400">Tournament Name</Label>
              <Input
                type="text"
                placeholder="e.g., Friday Night FIFA Championship"
                value={formData.name}
                onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                className="bg-[#0A0A0A] border-white/10 focus:border-[#7000FF] h-12"
                data-testid="tournament-name-input"
              />
            </div>

            {/* Platform Selection */}
            <div className="space-y-2">
              <Label className="text-zinc-400">Platform</Label>
              <div className="flex gap-2 flex-wrap">
                <Button
                  type="button"
                  variant={platformFilter === 'all' ? 'default' : 'outline'}
                  onClick={() => { setPlatformFilter('all'); setFormData({ ...formData, game_id: '' }); }}
                  className={platformFilter === 'all' ? 'bg-[#7000FF] text-white hover:bg-[#5c00cc]' : 'border-white/10'}
                  size="sm"
                >
                  All Games
                </Button>
                <Button
                  type="button"
                  variant={platformFilter === 'playstation' ? 'default' : 'outline'}
                  onClick={() => { setPlatformFilter('playstation'); setFormData({ ...formData, game_id: '' }); }}
                  className={platformFilter === 'playstation' ? 'bg-[#7000FF] text-white hover:bg-[#5c00cc]' : 'border-white/10'}
                  size="sm"
                >
                  <Monitor className="w-4 h-4 mr-1" />
                  PlayStation
                </Button>
                <Button
                  type="button"
                  variant={platformFilter === 'mobile' ? 'default' : 'outline'}
                  onClick={() => { setPlatformFilter('mobile'); setFormData({ ...formData, game_id: '' }); }}
                  className={platformFilter === 'mobile' ? 'bg-[#7000FF] text-white hover:bg-[#5c00cc]' : 'border-white/10'}
                  size="sm"
                >
                  <Smartphone className="w-4 h-4 mr-1" />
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

            {/* Entry Fee */}
            <div className="space-y-2">
              <Label className="text-zinc-400">Entry Fee (USD)</Label>
              <div className="relative">
                <DollarSign className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-zinc-600" />
                <Input
                  type="number"
                  step="0.01"
                  min="1"
                  placeholder="5.00"
                  value={formData.entry_fee}
                  onChange={(e) => setFormData({ ...formData, entry_fee: e.target.value })}
                  className="pl-10 bg-[#0A0A0A] border-white/10 focus:border-[#7000FF] h-12"
                  data-testid="entry-fee-input"
                />
              </div>
              <p className="text-xs text-zinc-500">
                Your balance: <span className="text-[#CCFF00]">${user?.wallet_balance?.toFixed(2) || '0.00'}</span>
              </p>
            </div>

            {/* Max Participants */}
            <div className="space-y-2">
              <Label className="text-zinc-400">Max Participants</Label>
              <Select
                value={formData.max_participants}
                onValueChange={(value) => setFormData({ ...formData, max_participants: value })}
              >
                <SelectTrigger className="bg-[#0A0A0A] border-white/10 h-12" data-testid="max-participants-select">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent className="bg-[#121212] border-white/10">
                  <SelectItem value="4">4 Players</SelectItem>
                  <SelectItem value="8">8 Players</SelectItem>
                  <SelectItem value="16">16 Players</SelectItem>
                  <SelectItem value="32">32 Players</SelectItem>
                  <SelectItem value="64">64 Players</SelectItem>
                </SelectContent>
              </Select>
            </div>

            {/* Description */}
            <div className="space-y-2">
              <Label className="text-zinc-400">Description (Optional)</Label>
              <Textarea
                placeholder="Tournament rules, schedule, etc..."
                value={formData.description}
                onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                className="bg-[#0A0A0A] border-white/10 focus:border-[#7000FF] min-h-[100px]"
                data-testid="description-input"
              />
            </div>

            {/* Summary */}
            {entryFee > 0 && (
              <div className="bg-[#0A0A0A] border border-[#7000FF]/30 rounded-sm p-4 space-y-3">
                <h3 className="font-bold text-sm uppercase text-zinc-500">Tournament Summary</h3>
                <div className="flex justify-between">
                  <span className="text-zinc-400">Entry Fee</span>
                  <span className="font-mono text-[#7000FF]">${entryFee.toFixed(2)}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-zinc-400">Max Players</span>
                  <span>{maxPlayers}</span>
                </div>
                <div className="flex justify-between pt-3 border-t border-white/10">
                  <span className="font-bold">Potential Prize Pool</span>
                  <span className="font-mono text-xl text-[#CCFF00]">${potentialPrizePool.toFixed(2)}</span>
                </div>
                <p className="text-xs text-zinc-500">
                  Prize pool grows as more players join
                </p>
              </div>
            )}

            {/* Info */}
            <div className="flex items-start gap-3 p-4 bg-[#7000FF]/10 border border-[#7000FF]/30 rounded-sm">
              <Info className="w-5 h-5 text-[#7000FF] flex-shrink-0 mt-0.5" />
              <div className="text-sm text-zinc-400">
                <p className="font-medium text-white mb-1">As the organizer:</p>
                <ul className="space-y-1">
                  <li>• You'll be automatically entered (entry fee deducted)</li>
                  <li>• You can manage the tournament bracket</li>
                  <li>• Prize pool is winner-take-all</li>
                </ul>
              </div>
            </div>

            <Button
              type="submit"
              disabled={loading || !formData.name || !formData.game_id || !formData.entry_fee}
              className="w-full h-12 bg-[#7000FF] text-white font-bold uppercase tracking-wide hover:bg-[#7000FF]/80"
              data-testid="create-tournament-submit-btn"
            >
              {loading ? (
                <Loader2 className="w-5 h-5 animate-spin" />
              ) : (
                <>
                  <Trophy className="w-5 h-5 mr-2" />
                  Create Tournament
                </>
              )}
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
};

export default CreateTournament;
