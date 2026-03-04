import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { getMatches, getGames } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { 
  Plus, 
  Swords, 
  Filter,
  Gamepad2,
  Clock,
  User,
  Smartphone,
  Monitor
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Card, CardContent } from '../components/ui/card';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../components/ui/select';

const Matches = () => {
  const navigate = useNavigate();
  const { user } = useAuth();
  const [matches, setMatches] = useState([]);
  const [games, setGames] = useState([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState('all');
  const [gameFilter, setGameFilter] = useState('all');
  const [platformFilter, setPlatformFilter] = useState('all');

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [matchesData, gamesData] = await Promise.all([
          getMatches(
            statusFilter !== 'all' ? statusFilter : undefined,
            gameFilter !== 'all' ? gameFilter : undefined
          ),
          getGames()
        ]);
        setMatches(matchesData);
        setGames(gamesData);
      } catch (error) {
        console.error('Failed to fetch matches:', error);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, [statusFilter, gameFilter]);

  // Filter games by platform for dropdown
  const filteredGames = platformFilter === 'all' 
    ? games 
    : games.filter(g => g.platform?.toLowerCase() === platformFilter.toLowerCase());

  // Get game platform for display
  const getGamePlatform = (gameId) => {
    const game = games.find(g => g.id === gameId);
    return game?.platform || 'Unknown';
  };

  const getStatusBadge = (status) => {
    const badges = {
      open: { class: 'bg-[#CCFF00]/20 text-[#CCFF00]', label: 'Open' },
      in_progress: { class: 'bg-[#FF3B30]/20 text-[#FF3B30]', label: 'Live' },
      completed: { class: 'bg-[#00F0FF]/20 text-[#00F0FF]', label: 'Done' },
      disputed: { class: 'bg-[#7000FF]/20 text-[#7000FF]', label: 'Disputed' },
      cancelled: { class: 'bg-zinc-500/20 text-zinc-500', label: 'Cancelled' }
    };
    return badges[status] || { class: 'bg-zinc-500/20 text-zinc-500', label: status };
  };

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="w-8 h-8 border-2 border-[#CCFF00] border-t-transparent rounded-full animate-spin"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6" data-testid="matches-page">
      {/* Header */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-black uppercase">
            <span className="text-[#CCFF00]">1v1</span> Matches
          </h1>
          <p className="text-zinc-500 mt-1">Challenge players or join open matches</p>
        </div>
        <Button
          onClick={() => navigate('/create-match')}
          className="bg-[#CCFF00] text-black font-bold hover:bg-[#B3E600]"
          data-testid="create-match-btn"
        >
          <Plus className="w-4 h-4 mr-2" />
          Create Match
        </Button>
      </div>

      {/* Filters */}
      <Card className="bg-[#121212] border-white/10">
        <CardContent className="p-4">
          <div className="flex flex-col gap-4">
            {/* Platform Buttons */}
            <div className="flex gap-2 flex-wrap">
              <Button
                variant={platformFilter === 'all' ? 'default' : 'outline'}
                onClick={() => { setPlatformFilter('all'); setGameFilter('all'); }}
                className={platformFilter === 'all' ? 'bg-[#CCFF00] text-black hover:bg-[#b8e600]' : 'border-white/10'}
                size="sm"
              >
                All Platforms
              </Button>
              <Button
                variant={platformFilter === 'playstation' ? 'default' : 'outline'}
                onClick={() => { setPlatformFilter('playstation'); setGameFilter('all'); }}
                className={platformFilter === 'playstation' ? 'bg-[#CCFF00] text-black hover:bg-[#b8e600]' : 'border-white/10'}
                size="sm"
              >
                <Monitor className="w-4 h-4 mr-1" />
                PlayStation
              </Button>
              <Button
                variant={platformFilter === 'mobile' ? 'default' : 'outline'}
                onClick={() => { setPlatformFilter('mobile'); setGameFilter('all'); }}
                className={platformFilter === 'mobile' ? 'bg-[#CCFF00] text-black hover:bg-[#b8e600]' : 'border-white/10'}
                size="sm"
              >
                <Smartphone className="w-4 h-4 mr-1" />
                Mobile
              </Button>
            </div>
            
            {/* Status and Game Filters */}
            <div className="flex flex-col sm:flex-row gap-4">
              <div className="flex items-center gap-2 flex-1">
                <Filter className="w-4 h-4 text-zinc-500" />
                <Select value={statusFilter} onValueChange={setStatusFilter}>
                  <SelectTrigger className="w-full sm:w-48 bg-[#0A0A0A] border-white/10" data-testid="status-filter">
                    <SelectValue placeholder="Status" />
                  </SelectTrigger>
                  <SelectContent className="bg-[#121212] border-white/10">
                    <SelectItem value="all">All Status</SelectItem>
                    <SelectItem value="open">Open</SelectItem>
                    <SelectItem value="in_progress">In Progress</SelectItem>
                    <SelectItem value="completed">Completed</SelectItem>
                    <SelectItem value="disputed">Disputed</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="flex-1">
                <Select value={gameFilter} onValueChange={setGameFilter}>
                  <SelectTrigger className="w-full sm:w-48 bg-[#0A0A0A] border-white/10" data-testid="game-filter">
                    <SelectValue placeholder="Game" />
                  </SelectTrigger>
                  <SelectContent className="bg-[#121212] border-white/10 max-h-64">
                    <SelectItem value="all">All Games</SelectItem>
                    {filteredGames.map((game) => (
                      <SelectItem key={game.id} value={game.id}>
                        <div className="flex items-center gap-2">
                          {game.platform === 'Mobile' ? (
                            <Smartphone className="w-3 h-3 text-[#00BFFF]" />
                          ) : (
                            <Gamepad2 className="w-3 h-3 text-[#7000FF]" />
                          )}
                          {game.name}
                        </div>
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Matches List */}
      {matches.length === 0 ? (
        <Card className="bg-[#121212] border-white/10">
          <CardContent className="py-16 text-center">
            <Swords className="w-16 h-16 text-zinc-600 mx-auto mb-4" />
            <h3 className="text-xl font-bold mb-2">No Matches Found</h3>
            <p className="text-zinc-500 mb-6">Be the first to create a match!</p>
            <Button
              onClick={() => navigate('/create-match')}
              className="bg-[#CCFF00] text-black font-bold hover:bg-[#B3E600]"
            >
              Create Match
            </Button>
          </CardContent>
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {matches.map((match) => {
            const statusBadge = getStatusBadge(match.status);
            const isCreator = match.creator_id === user?.id;
            const isOpponent = match.opponent_id === user?.id;
            const isParticipant = isCreator || isOpponent;

            return (
              <Link
                key={match.id}
                to={`/matches/${match.id}`}
                className="group"
                data-testid={`match-card-${match.id}`}
              >
                <Card className="bg-[#121212] border-white/10 hover:border-[#CCFF00]/30 transition-all h-full">
                  <CardContent className="p-5">
                    <div className="flex items-start justify-between mb-4">
                      <div className="flex items-center gap-3">
                        <div className="w-12 h-12 bg-[#7000FF]/20 rounded-sm flex items-center justify-center">
                          <Gamepad2 className="w-6 h-6 text-[#7000FF]" />
                        </div>
                        <div>
                          <h3 className="font-bold">{match.game_name}</h3>
                          <span className={`text-xs px-2 py-0.5 rounded-sm uppercase ${statusBadge.class}`}>
                            {statusBadge.label}
                          </span>
                        </div>
                      </div>
                      <div className="text-right">
                        <p className="font-mono text-xl text-[#CCFF00]">${match.bet_amount}</p>
                        <p className="text-xs text-zinc-500">Prize: ${(match.bet_amount * 2 * 0.95).toFixed(2)}</p>
                      </div>
                    </div>

                    <div className="space-y-2 mb-4">
                      <div className="flex items-center gap-2 text-sm">
                        <User className="w-4 h-4 text-zinc-500" />
                        <span className="text-zinc-400">Creator:</span>
                        <span className={isCreator ? 'text-[#CCFF00]' : ''}>
                          {match.creator_username} {isCreator && '(You)'}
                        </span>
                      </div>
                      {match.opponent_username && (
                        <div className="flex items-center gap-2 text-sm">
                          <Swords className="w-4 h-4 text-zinc-500" />
                          <span className="text-zinc-400">Opponent:</span>
                          <span className={isOpponent ? 'text-[#CCFF00]' : ''}>
                            {match.opponent_username} {isOpponent && '(You)'}
                          </span>
                        </div>
                      )}
                    </div>

                    <div className="flex items-center justify-between pt-3 border-t border-white/5">
                      <div className="flex items-center gap-2 text-xs text-zinc-500">
                        <Clock className="w-3 h-3" />
                        {formatDate(match.created_at)}
                      </div>
                      {match.status === 'open' && !isCreator && (
                        <span className="text-xs text-[#CCFF00] font-medium group-hover:underline">
                          Join Match →
                        </span>
                      )}
                      {isParticipant && (
                        <span className="text-xs bg-[#CCFF00]/10 text-[#CCFF00] px-2 py-1 rounded-sm">
                          Your Match
                        </span>
                      )}
                    </div>
                  </CardContent>
                </Card>
              </Link>
            );
          })}
        </div>
      )}
    </div>
  );
};

export default Matches;
