import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { getMyMatches, getMatches, getTournaments, getLeaderboard } from '../services/api';
import { 
  Plus, 
  Swords, 
  Trophy, 
  TrendingUp, 
  Wallet,
  ArrowRight,
  Gamepad2,
  Clock
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';

const Dashboard = () => {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [myMatches, setMyMatches] = useState([]);
  const [openMatches, setOpenMatches] = useState([]);
  const [tournaments, setTournaments] = useState([]);
  const [leaderboard, setLeaderboard] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [myMatchesData, openMatchesData, tournamentsData, leaderboardData] = await Promise.all([
          getMyMatches(),
          getMatches('open'),
          getTournaments('open'),
          getLeaderboard(5)
        ]);
        setMyMatches(myMatchesData.slice(0, 5));
        setOpenMatches(openMatchesData.slice(0, 5));
        setTournaments(tournamentsData.slice(0, 3));
        setLeaderboard(leaderboardData);
      } catch (error) {
        console.error('Failed to fetch dashboard data:', error);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  const totalGames = (user?.total_wins || 0) + (user?.total_losses || 0);
  const winRate = totalGames > 0 ? ((user?.total_wins || 0) / totalGames * 100).toFixed(1) : 0;

  const getStatusBadge = (status) => {
    const badges = {
      open: 'bg-[#CCFF00]/20 text-[#CCFF00]',
      in_progress: 'bg-[#FF3B30]/20 text-[#FF3B30]',
      completed: 'bg-[#00F0FF]/20 text-[#00F0FF]',
      disputed: 'bg-[#7000FF]/20 text-[#7000FF]'
    };
    return badges[status] || 'bg-zinc-500/20 text-zinc-500';
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="w-8 h-8 border-2 border-[#CCFF00] border-t-transparent rounded-full animate-spin"></div>
      </div>
    );
  }

  return (
    <div className="space-y-8" data-testid="dashboard-page">
      {/* Welcome Header */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-black uppercase">
            Welcome, <span className="text-[#CCFF00]">{user?.username}</span>
          </h1>
          <p className="text-zinc-500 mt-1">Ready to compete?</p>
        </div>
        <div className="flex gap-3">
          <Button
            onClick={() => navigate('/create-match')}
            className="bg-[#CCFF00] text-black font-bold hover:bg-[#B3E600]"
            data-testid="create-match-btn"
          >
            <Plus className="w-4 h-4 mr-2" />
            New Match
          </Button>
          <Button
            variant="outline"
            onClick={() => navigate('/wallet')}
            className="border-white/20 hover:border-[#CCFF00] hover:text-[#CCFF00]"
            data-testid="deposit-btn"
          >
            <Wallet className="w-4 h-4 mr-2" />
            Deposit
          </Button>
        </div>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <Card className="bg-[#121212] border-white/10">
          <CardContent className="p-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-[#CCFF00]/10 rounded-sm flex items-center justify-center">
                <Wallet className="w-5 h-5 text-[#CCFF00]" />
              </div>
              <div>
                <p className="text-xs text-zinc-500 uppercase">Balance</p>
                <p className="font-mono text-xl font-bold text-[#CCFF00]" data-testid="stat-balance">
                  ${user?.wallet_balance?.toFixed(2) || '0.00'}
                </p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card className="bg-[#121212] border-white/10">
          <CardContent className="p-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-[#00F0FF]/10 rounded-sm flex items-center justify-center">
                <Trophy className="w-5 h-5 text-[#00F0FF]" />
              </div>
              <div>
                <p className="text-xs text-zinc-500 uppercase">Wins</p>
                <p className="font-mono text-xl font-bold" data-testid="stat-wins">
                  {user?.total_wins || 0}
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
                <p className="text-xs text-zinc-500 uppercase">Win Rate</p>
                <p className="font-mono text-xl font-bold" data-testid="stat-winrate">
                  {winRate}%
                </p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card className="bg-[#121212] border-white/10">
          <CardContent className="p-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-[#FF3B30]/10 rounded-sm flex items-center justify-center">
                <Swords className="w-5 h-5 text-[#FF3B30]" />
              </div>
              <div>
                <p className="text-xs text-zinc-500 uppercase">Earnings</p>
                <p className="font-mono text-xl font-bold" data-testid="stat-earnings">
                  ${user?.total_earnings?.toFixed(2) || '0.00'}
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* My Matches */}
        <Card className="bg-[#121212] border-white/10 lg:col-span-2">
          <CardHeader className="flex flex-row items-center justify-between pb-4">
            <CardTitle className="text-lg font-bold uppercase">My Matches</CardTitle>
            <Link to="/matches" className="text-sm text-[#CCFF00] hover:underline flex items-center gap-1">
              View All <ArrowRight className="w-4 h-4" />
            </Link>
          </CardHeader>
          <CardContent>
            {myMatches.length === 0 ? (
              <div className="text-center py-8">
                <Gamepad2 className="w-12 h-12 text-zinc-600 mx-auto mb-3" />
                <p className="text-zinc-500 mb-4">No matches yet</p>
                <Button
                  onClick={() => navigate('/create-match')}
                  className="bg-[#CCFF00] text-black font-bold hover:bg-[#B3E600]"
                >
                  Create Your First Match
                </Button>
              </div>
            ) : (
              <div className="space-y-3">
                {myMatches.map((match) => (
                  <Link
                    key={match.id}
                    to={`/matches/${match.id}`}
                    className="flex items-center justify-between p-4 bg-[#0A0A0A] border border-white/5 rounded-sm hover:border-white/20 transition-colors"
                    data-testid={`my-match-${match.id}`}
                  >
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 bg-[#7000FF]/20 rounded-sm flex items-center justify-center">
                        <Gamepad2 className="w-5 h-5 text-[#7000FF]" />
                      </div>
                      <div>
                        <p className="font-medium">{match.game_name}</p>
                        <p className="text-xs text-zinc-500">
                          vs {match.opponent_username || 'Waiting...'}
                        </p>
                      </div>
                    </div>
                    <div className="text-right">
                      <p className="font-mono text-[#CCFF00]">${match.bet_amount}</p>
                      <span className={`text-xs px-2 py-0.5 rounded-sm uppercase ${getStatusBadge(match.status)}`}>
                        {match.status.replace('_', ' ')}
                      </span>
                    </div>
                  </Link>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Leaderboard */}
        <Card className="bg-[#121212] border-white/10">
          <CardHeader className="flex flex-row items-center justify-between pb-4">
            <CardTitle className="text-lg font-bold uppercase">Top Players</CardTitle>
            <Link to="/leaderboard" className="text-sm text-[#CCFF00] hover:underline flex items-center gap-1">
              Full Board <ArrowRight className="w-4 h-4" />
            </Link>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {leaderboard.map((entry, index) => (
                <div
                  key={entry.user_id}
                  className="flex items-center justify-between p-3 bg-[#0A0A0A] border border-white/5 rounded-sm"
                  data-testid={`leaderboard-entry-${index}`}
                >
                  <div className="flex items-center gap-3">
                    <span className={`w-6 h-6 flex items-center justify-center text-sm font-bold rounded-sm ${
                      index === 0 ? 'bg-[#CCFF00] text-black' :
                      index === 1 ? 'bg-zinc-400 text-black' :
                      index === 2 ? 'bg-amber-700 text-white' :
                      'bg-zinc-700 text-white'
                    }`}>
                      {entry.rank}
                    </span>
                    <span className="font-medium text-sm">{entry.username}</span>
                  </div>
                  <span className="font-mono text-sm text-[#CCFF00]">${entry.total_earnings.toFixed(0)}</span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Open Matches & Tournaments */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Open Matches */}
        <Card className="bg-[#121212] border-white/10">
          <CardHeader className="flex flex-row items-center justify-between pb-4">
            <CardTitle className="text-lg font-bold uppercase flex items-center gap-2">
              <Swords className="w-5 h-5 text-[#CCFF00]" />
              Open Matches
            </CardTitle>
            <Link to="/matches" className="text-sm text-[#CCFF00] hover:underline">
              Browse All
            </Link>
          </CardHeader>
          <CardContent>
            {openMatches.length === 0 ? (
              <p className="text-center text-zinc-500 py-4">No open matches available</p>
            ) : (
              <div className="space-y-3">
                {openMatches.map((match) => (
                  <Link
                    key={match.id}
                    to={`/matches/${match.id}`}
                    className="flex items-center justify-between p-3 bg-[#0A0A0A] border border-white/5 rounded-sm hover:border-[#CCFF00]/30 transition-colors"
                    data-testid={`open-match-${match.id}`}
                  >
                    <div>
                      <p className="font-medium text-sm">{match.game_name}</p>
                      <p className="text-xs text-zinc-500">by {match.creator_username}</p>
                    </div>
                    <span className="font-mono text-[#CCFF00]">${match.bet_amount}</span>
                  </Link>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Tournaments */}
        <Card className="bg-[#121212] border-white/10">
          <CardHeader className="flex flex-row items-center justify-between pb-4">
            <CardTitle className="text-lg font-bold uppercase flex items-center gap-2">
              <Trophy className="w-5 h-5 text-[#7000FF]" />
              Open Tournaments
            </CardTitle>
            <Link to="/tournaments" className="text-sm text-[#CCFF00] hover:underline">
              Browse All
            </Link>
          </CardHeader>
          <CardContent>
            {tournaments.length === 0 ? (
              <div className="text-center py-4">
                <p className="text-zinc-500 mb-3">No tournaments available</p>
                <Button
                  onClick={() => navigate('/create-tournament')}
                  variant="outline"
                  className="border-white/20"
                >
                  Create Tournament
                </Button>
              </div>
            ) : (
              <div className="space-y-3">
                {tournaments.map((tournament) => (
                  <Link
                    key={tournament.id}
                    to={`/tournaments/${tournament.id}`}
                    className="block p-3 bg-[#0A0A0A] border border-white/5 rounded-sm hover:border-[#7000FF]/30 transition-colors"
                    data-testid={`tournament-${tournament.id}`}
                  >
                    <div className="flex items-center justify-between mb-2">
                      <p className="font-medium text-sm">{tournament.name}</p>
                      <span className="font-mono text-[#CCFF00]">${tournament.prize_pool}</span>
                    </div>
                    <div className="flex items-center justify-between text-xs text-zinc-500">
                      <span>{tournament.game_name}</span>
                      <span>{tournament.participants.length}/{tournament.max_participants} players</span>
                    </div>
                  </Link>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

export default Dashboard;
