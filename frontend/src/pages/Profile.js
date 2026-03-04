import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { updateProfile } from '../services/api';
import { toast } from 'sonner';
import { 
  User,
  Mail,
  Gamepad2,
  Trophy,
  TrendingUp,
  DollarSign,
  Save,
  Loader2
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';

const Profile = () => {
  const { user, refreshUser } = useAuth();
  const [loading, setLoading] = useState(false);
  const [psnId, setPsnId] = useState(user?.psn_id || '');

  const handleSave = async () => {
    setLoading(true);
    try {
      await updateProfile({ psn_id: psnId });
      await refreshUser();
      toast.success('Profile updated!');
    } catch (error) {
      toast.error('Failed to update profile');
    } finally {
      setLoading(false);
    }
  };

  const totalGames = (user?.total_wins || 0) + (user?.total_losses || 0);
  const winRate = totalGames > 0 ? ((user?.total_wins || 0) / totalGames * 100).toFixed(1) : 0;

  return (
    <div className="max-w-4xl mx-auto space-y-6" data-testid="profile-page">
      {/* Header */}
      <div>
        <h1 className="text-2xl sm:text-3xl font-black uppercase">
          <span className="text-[#CCFF00]">Profile</span>
        </h1>
        <p className="text-zinc-500 mt-1">Manage your account settings</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Profile Info */}
        <div className="lg:col-span-2 space-y-6">
          <Card className="bg-[#121212] border-white/10">
            <CardHeader>
              <CardTitle className="text-lg font-bold uppercase">Account Details</CardTitle>
            </CardHeader>
            <CardContent className="space-y-6">
              {/* Avatar & Username */}
              <div className="flex items-center gap-4">
                <div className="w-20 h-20 bg-[#7000FF] rounded-sm flex items-center justify-center">
                  <span className="text-3xl font-bold">
                    {user?.username?.charAt(0).toUpperCase()}
                  </span>
                </div>
                <div>
                  <p className="font-bold text-xl">{user?.username}</p>
                  <p className="text-sm text-zinc-500">Member since {new Date(user?.created_at).toLocaleDateString()}</p>
                </div>
              </div>

              {/* Email (Read-only) */}
              <div className="space-y-2">
                <Label className="text-zinc-400 flex items-center gap-2">
                  <Mail className="w-4 h-4" />
                  Email
                </Label>
                <Input
                  type="email"
                  value={user?.email || ''}
                  disabled
                  className="bg-[#0A0A0A] border-white/10 opacity-50"
                />
              </div>

              {/* Username (Read-only) */}
              <div className="space-y-2">
                <Label className="text-zinc-400 flex items-center gap-2">
                  <User className="w-4 h-4" />
                  Username
                </Label>
                <Input
                  type="text"
                  value={user?.username || ''}
                  disabled
                  className="bg-[#0A0A0A] border-white/10 opacity-50"
                />
              </div>

              {/* PSN ID (Editable) */}
              <div className="space-y-2">
                <Label className="text-zinc-400 flex items-center gap-2">
                  <Gamepad2 className="w-4 h-4" />
                  PlayStation Network ID
                </Label>
                <Input
                  type="text"
                  value={psnId}
                  onChange={(e) => setPsnId(e.target.value)}
                  placeholder="Your PSN ID"
                  className="bg-[#0A0A0A] border-white/10 focus:border-[#CCFF00]"
                  data-testid="psn-id-input"
                />
                <p className="text-xs text-zinc-500">
                  This will be visible to your opponents
                </p>
              </div>

              <Button
                onClick={handleSave}
                disabled={loading}
                className="bg-[#CCFF00] text-black font-bold hover:bg-[#B3E600]"
                data-testid="save-profile-btn"
              >
                {loading ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <>
                    <Save className="w-4 h-4 mr-2" />
                    Save Changes
                  </>
                )}
              </Button>
            </CardContent>
          </Card>
        </div>

        {/* Stats Sidebar */}
        <div className="space-y-6">
          <Card className="bg-[#121212] border-white/10">
            <CardHeader>
              <CardTitle className="text-lg font-bold uppercase">Your Stats</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center justify-between p-3 bg-[#0A0A0A] rounded-sm">
                <div className="flex items-center gap-2">
                  <Trophy className="w-5 h-5 text-[#CCFF00]" />
                  <span className="text-zinc-400">Wins</span>
                </div>
                <span className="font-mono font-bold text-[#CCFF00]">{user?.total_wins || 0}</span>
              </div>

              <div className="flex items-center justify-between p-3 bg-[#0A0A0A] rounded-sm">
                <div className="flex items-center gap-2">
                  <User className="w-5 h-5 text-[#FF3B30]" />
                  <span className="text-zinc-400">Losses</span>
                </div>
                <span className="font-mono font-bold">{user?.total_losses || 0}</span>
              </div>

              <div className="flex items-center justify-between p-3 bg-[#0A0A0A] rounded-sm">
                <div className="flex items-center gap-2">
                  <TrendingUp className="w-5 h-5 text-[#7000FF]" />
                  <span className="text-zinc-400">Win Rate</span>
                </div>
                <span className="font-mono font-bold">{winRate}%</span>
              </div>

              <div className="flex items-center justify-between p-3 bg-[#0A0A0A] rounded-sm">
                <div className="flex items-center gap-2">
                  <DollarSign className="w-5 h-5 text-[#00F0FF]" />
                  <span className="text-zinc-400">Earnings</span>
                </div>
                <span className="font-mono font-bold text-[#00F0FF]">
                  ${user?.total_earnings?.toFixed(2) || '0.00'}
                </span>
              </div>
            </CardContent>
          </Card>

          <Card className="bg-[#7000FF]/10 border-[#7000FF]/30">
            <CardContent className="p-4">
              <h3 className="font-bold text-sm mb-2">Quick Tips</h3>
              <ul className="text-xs text-zinc-400 space-y-2">
                <li>• Keep your PSN ID updated for opponents to find you</li>
                <li>• Check the leaderboard to see your ranking</li>
                <li>• Withdraw earnings from the Wallet page</li>
              </ul>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
};

export default Profile;
