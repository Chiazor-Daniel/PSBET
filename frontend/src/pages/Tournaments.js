import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { getTournaments, getGames } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { 
  Plus, 
  Trophy, 
  Filter,
  Users,
  DollarSign,
  Clock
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
import { Progress } from '../components/ui/progress';

const Tournaments = () => {
  const navigate = useNavigate();
  const { user } = useAuth();
  const [tournaments, setTournaments] = useState([]);
  const [games, setGames] = useState([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState('all');
  const [gameFilter, setGameFilter] = useState('all');

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [tournamentsData, gamesData] = await Promise.all([
          getTournaments(
            statusFilter !== 'all' ? statusFilter : undefined,
            gameFilter !== 'all' ? gameFilter : undefined
          ),
          getGames()
        ]);
        setTournaments(tournamentsData);
        setGames(gamesData);
      } catch (error) {
        console.error('Failed to fetch tournaments:', error);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, [statusFilter, gameFilter]);

  const getStatusBadge = (status) => {
    const badges = {
      open: { class: 'bg-[#CCFF00]/20 text-[#CCFF00]', label: 'Open' },
      in_progress: { class: 'bg-[#FF3B30]/20 text-[#FF3B30]', label: 'Live' },
      completed: { class: 'bg-[#00F0FF]/20 text-[#00F0FF]', label: 'Finished' }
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

  return (
    <div className="space-y-6" data-testid="tournaments-page">
      {/* Header */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-black uppercase">
            <span className="text-[#7000FF]">Tournaments</span>
          </h1>
          <p className="text-zinc-500 mt-1">Join tournaments for bigger prize pools</p>
        </div>
        <Button
          onClick={() => navigate('/create-tournament')}
          className="bg-[#7000FF] text-white font-bold hover:bg-[#7000FF]/80"
          data-testid="create-tournament-btn"
        >
          <Plus className="w-4 h-4 mr-2" />
          Create Tournament
        </Button>
      </div>

      {/* Filters */}
      <Card className="bg-[#121212] border-white/10">
        <CardContent className="p-4">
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
                </SelectContent>
              </Select>
            </div>
            <div className="flex-1">
              <Select value={gameFilter} onValueChange={setGameFilter}>
                <SelectTrigger className="w-full sm:w-48 bg-[#0A0A0A] border-white/10" data-testid="game-filter">
                  <SelectValue placeholder="Game" />
                </SelectTrigger>
                <SelectContent className="bg-[#121212] border-white/10">
                  <SelectItem value="all">All Games</SelectItem>
                  {games.map((game) => (
                    <SelectItem key={game.id} value={game.id}>{game.name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Tournaments List */}
      {tournaments.length === 0 ? (
        <Card className="bg-[#121212] border-white/10">
          <CardContent className="py-16 text-center">
            <Trophy className="w-16 h-16 text-zinc-600 mx-auto mb-4" />
            <h3 className="text-xl font-bold mb-2">No Tournaments Found</h3>
            <p className="text-zinc-500 mb-6">Be the first to create a tournament!</p>
            <Button
              onClick={() => navigate('/create-tournament')}
              className="bg-[#7000FF] text-white font-bold hover:bg-[#7000FF]/80"
            >
              Create Tournament
            </Button>
          </CardContent>
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {tournaments.map((tournament) => {
            const statusBadge = getStatusBadge(tournament.status);
            const isParticipant = tournament.participants.includes(user?.id);
            const fillPercentage = (tournament.participants.length / tournament.max_participants) * 100;

            return (
              <Link
                key={tournament.id}
                to={`/tournaments/${tournament.id}`}
                className="group"
                data-testid={`tournament-card-${tournament.id}`}
              >
                <Card className="bg-[#121212] border-white/10 hover:border-[#7000FF]/30 transition-all h-full">
                  <CardContent className="p-5">
                    <div className="flex items-start justify-between mb-4">
                      <div>
                        <h3 className="font-bold text-lg line-clamp-1">{tournament.name}</h3>
                        <p className="text-sm text-zinc-500">{tournament.game_name}</p>
                      </div>
                      <span className={`text-xs px-2 py-1 rounded-sm uppercase ${statusBadge.class}`}>
                        {statusBadge.label}
                      </span>
                    </div>

                    {/* Prize Pool */}
                    <div className="bg-[#7000FF]/10 border border-[#7000FF]/30 rounded-sm p-4 mb-4">
                      <div className="flex items-center justify-between">
                        <span className="text-sm text-zinc-400">Prize Pool</span>
                        <div className="flex items-center gap-1">
                          <DollarSign className="w-5 h-5 text-[#CCFF00]" />
                          <span className="font-mono text-2xl text-[#CCFF00]">
                            {tournament.prize_pool.toFixed(0)}
                          </span>
                        </div>
                      </div>
                    </div>

                    {/* Entry Fee & Participants */}
                    <div className="space-y-3">
                      <div className="flex items-center justify-between text-sm">
                        <span className="text-zinc-400">Entry Fee</span>
                        <span className="font-mono text-[#CCFF00]">${tournament.entry_fee}</span>
                      </div>

                      <div>
                        <div className="flex items-center justify-between text-sm mb-2">
                          <span className="text-zinc-400 flex items-center gap-1">
                            <Users className="w-4 h-4" />
                            Players
                          </span>
                          <span>{tournament.participants.length}/{tournament.max_participants}</span>
                        </div>
                        <Progress value={fillPercentage} className="h-2" />
                      </div>
                    </div>

                    <div className="flex items-center justify-between pt-4 border-t border-white/5 mt-4">
                      {isParticipant && (
                        <span className="text-xs bg-[#7000FF]/20 text-[#7000FF] px-2 py-1 rounded-sm">
                          Joined
                        </span>
                      )}
                      {tournament.status === 'open' && !isParticipant && (
                        <span className="text-xs text-[#CCFF00] font-medium group-hover:underline ml-auto">
                          Join Now →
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

export default Tournaments;
