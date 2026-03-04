import React, { useEffect, useState } from 'react';
import { getLeaderboard } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { 
  Trophy, 
  Medal,
  TrendingUp,
  DollarSign,
  Crown
} from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';

const Leaderboard = () => {
  const { user } = useAuth();
  const [leaderboard, setLeaderboard] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchLeaderboard = async () => {
      try {
        const data = await getLeaderboard(50);
        setLeaderboard(data);
      } catch (error) {
        console.error('Failed to fetch leaderboard:', error);
      } finally {
        setLoading(false);
      }
    };
    fetchLeaderboard();
  }, []);

  const getRankStyle = (rank) => {
    if (rank === 1) return 'bg-gradient-to-r from-[#CCFF00] to-[#B3E600] text-black';
    if (rank === 2) return 'bg-gradient-to-r from-zinc-400 to-zinc-500 text-black';
    if (rank === 3) return 'bg-gradient-to-r from-amber-600 to-amber-700 text-white';
    return 'bg-zinc-800 text-white';
  };

  const getRankIcon = (rank) => {
    if (rank === 1) return <Crown className="w-5 h-5" />;
    if (rank === 2) return <Medal className="w-5 h-5" />;
    if (rank === 3) return <Medal className="w-5 h-5" />;
    return <span className="font-bold">{rank}</span>;
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="w-8 h-8 border-2 border-[#CCFF00] border-t-transparent rounded-full animate-spin"></div>
      </div>
    );
  }

  // Find user's rank
  const userRank = leaderboard.find(entry => entry.user_id === user?.id);

  return (
    <div className="space-y-6" data-testid="leaderboard-page">
      {/* Header */}
      <div>
        <h1 className="text-2xl sm:text-3xl font-black uppercase">
          <span className="text-[#CCFF00]">Global</span> Leaderboard
        </h1>
        <p className="text-zinc-500 mt-1">Top earners across all games</p>
      </div>

      {/* User's Position */}
      {userRank && (
        <Card className="bg-[#CCFF00]/10 border-[#CCFF00]/30">
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-4">
                <div className={`w-12 h-12 rounded-sm flex items-center justify-center ${getRankStyle(userRank.rank)}`}>
                  {getRankIcon(userRank.rank)}
                </div>
                <div>
                  <p className="text-sm text-zinc-400">Your Position</p>
                  <p className="font-bold text-xl">#{userRank.rank}</p>
                </div>
              </div>
              <div className="text-right">
                <p className="text-sm text-zinc-400">Total Earnings</p>
                <p className="font-mono text-xl text-[#CCFF00]">${userRank.total_earnings.toFixed(2)}</p>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Top 3 Podium */}
      {leaderboard.length >= 3 && (
        <div className="grid grid-cols-3 gap-4 mb-8">
          {/* 2nd Place */}
          <div className="order-1">
            <Card className="bg-[#121212] border-zinc-500/30 pt-8">
              <CardContent className="text-center pb-6">
                <div className="w-16 h-16 mx-auto bg-zinc-400 rounded-sm flex items-center justify-center mb-3">
                  <Medal className="w-8 h-8 text-black" />
                </div>
                <p className="font-bold text-lg mb-1">{leaderboard[1].username}</p>
                <p className="text-sm text-zinc-500 mb-2">{leaderboard[1].total_wins}W / {leaderboard[1].total_losses}L</p>
                <p className="font-mono text-[#CCFF00]">${leaderboard[1].total_earnings.toFixed(0)}</p>
              </CardContent>
            </Card>
          </div>

          {/* 1st Place */}
          <div className="order-2">
            <Card className="bg-[#121212] border-[#CCFF00]/50 relative -mt-4">
              <div className="absolute -top-3 left-1/2 -translate-x-1/2">
                <Crown className="w-8 h-8 text-[#CCFF00]" />
              </div>
              <CardContent className="text-center pt-8 pb-6">
                <div className="w-20 h-20 mx-auto bg-[#CCFF00] rounded-sm flex items-center justify-center mb-3">
                  <Trophy className="w-10 h-10 text-black" />
                </div>
                <p className="font-bold text-xl mb-1">{leaderboard[0].username}</p>
                <p className="text-sm text-zinc-500 mb-2">{leaderboard[0].total_wins}W / {leaderboard[0].total_losses}L</p>
                <p className="font-mono text-2xl text-[#CCFF00]">${leaderboard[0].total_earnings.toFixed(0)}</p>
              </CardContent>
            </Card>
          </div>

          {/* 3rd Place */}
          <div className="order-3">
            <Card className="bg-[#121212] border-amber-600/30 pt-8">
              <CardContent className="text-center pb-6">
                <div className="w-16 h-16 mx-auto bg-amber-600 rounded-sm flex items-center justify-center mb-3">
                  <Medal className="w-8 h-8 text-white" />
                </div>
                <p className="font-bold text-lg mb-1">{leaderboard[2].username}</p>
                <p className="text-sm text-zinc-500 mb-2">{leaderboard[2].total_wins}W / {leaderboard[2].total_losses}L</p>
                <p className="font-mono text-[#CCFF00]">${leaderboard[2].total_earnings.toFixed(0)}</p>
              </CardContent>
            </Card>
          </div>
        </div>
      )}

      {/* Full Leaderboard Table */}
      <Card className="bg-[#121212] border-white/10">
        <CardHeader>
          <CardTitle className="text-lg font-bold uppercase">Rankings</CardTitle>
        </CardHeader>
        <CardContent>
          {leaderboard.length === 0 ? (
            <div className="text-center py-12">
              <Trophy className="w-16 h-16 text-zinc-600 mx-auto mb-4" />
              <h3 className="text-xl font-bold mb-2">No Rankings Yet</h3>
              <p className="text-zinc-500">Start winning matches to appear on the leaderboard!</p>
            </div>
          ) : (
            <div className="space-y-2">
              {leaderboard.map((entry, index) => {
                const isCurrentUser = entry.user_id === user?.id;
                
                return (
                  <div
                    key={entry.user_id}
                    className={`flex items-center justify-between p-4 rounded-sm border transition-colors ${
                      isCurrentUser 
                        ? 'bg-[#CCFF00]/10 border-[#CCFF00]/30' 
                        : 'bg-[#0A0A0A] border-white/5 hover:border-white/10'
                    }`}
                    data-testid={`leaderboard-row-${index}`}
                  >
                    <div className="flex items-center gap-4">
                      <div className={`w-10 h-10 rounded-sm flex items-center justify-center ${getRankStyle(entry.rank)}`}>
                        {getRankIcon(entry.rank)}
                      </div>
                      <div>
                        <p className="font-bold">
                          {entry.username}
                          {isCurrentUser && <span className="text-[#CCFF00] ml-2">(You)</span>}
                        </p>
                        <div className="flex items-center gap-4 text-sm text-zinc-500">
                          <span className="flex items-center gap-1">
                            <Trophy className="w-3 h-3" />
                            {entry.total_wins}W
                          </span>
                          <span>{entry.total_losses}L</span>
                          <span className="flex items-center gap-1">
                            <TrendingUp className="w-3 h-3" />
                            {entry.win_rate}%
                          </span>
                        </div>
                      </div>
                    </div>
                    <div className="text-right">
                      <p className="font-mono text-lg text-[#CCFF00]">
                        ${entry.total_earnings.toFixed(2)}
                      </p>
                      <p className="text-xs text-zinc-500">earnings</p>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
};

export default Leaderboard;
