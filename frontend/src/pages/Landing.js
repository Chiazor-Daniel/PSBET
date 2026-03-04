import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { getPlatformStats } from '../services/api';
import { 
  Gamepad2, 
  Users, 
  Trophy, 
  Swords,
  ArrowRight,
  Shield,
  Zap,
  DollarSign,
  ChevronRight
} from 'lucide-react';
import { Button } from '../components/ui/button';

const Landing = () => {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [stats, setStats] = useState(null);

  useEffect(() => {
    const fetchStats = async () => {
      try {
        const data = await getPlatformStats();
        setStats(data);
      } catch (error) {
        console.error('Failed to fetch stats:', error);
      }
    };
    fetchStats();
  }, []);

  const features = [
    {
      icon: Swords,
      title: '1v1 WAGERS',
      description: 'Challenge anyone to head-to-head matches. Winner takes all.'
    },
    {
      icon: Trophy,
      title: 'TOURNAMENTS',
      description: 'Join bracket tournaments with massive prize pools.'
    },
    {
      icon: Shield,
      title: 'SECURE ESCROW',
      description: 'Funds held safely until match completion.'
    },
    {
      icon: DollarSign,
      title: 'INSTANT PAYOUTS',
      description: 'Withdraw winnings instantly via Stripe or crypto.'
    }
  ];

  const games = [
    'EA FC 24', 'NBA 2K24', 'Madden NFL 24', 'Call of Duty: MW3',
    'Gran Turismo 7', 'Tekken 8', 'Street Fighter 6', 'UFC 5'
  ];

  return (
    <div className="min-h-screen bg-[#050505]">
      {/* Navigation */}
      <nav className="fixed top-0 w-full z-50 bg-[#050505]/80 backdrop-blur-md border-b border-white/10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <Link to="/" className="flex items-center gap-2" data-testid="landing-logo">
              <Gamepad2 className="w-8 h-8 text-[#CCFF00]" />
              <span className="font-bold text-xl tracking-tight">
                PS<span className="text-[#CCFF00]">BET</span>
              </span>
            </Link>
            <div className="flex items-center gap-4">
              {user ? (
                <Button
                  onClick={() => navigate('/dashboard')}
                  className="bg-[#CCFF00] text-black font-bold hover:bg-[#B3E600]"
                  data-testid="go-dashboard-btn"
                >
                  Dashboard
                  <ArrowRight className="w-4 h-4 ml-2" />
                </Button>
              ) : (
                <>
                  <Link
                    to="/login"
                    className="text-zinc-400 hover:text-white transition-colors"
                    data-testid="login-link"
                  >
                    Login
                  </Link>
                  <Button
                    onClick={() => navigate('/register')}
                    className="bg-[#CCFF00] text-black font-bold hover:bg-[#B3E600]"
                    data-testid="get-started-btn"
                  >
                    Get Started
                  </Button>
                </>
              )}
            </div>
          </div>
        </div>
      </nav>

      {/* Hero Section */}
      <section className="relative pt-32 pb-20 px-4 overflow-hidden" data-testid="hero-section">
        {/* Background Effects */}
        <div className="absolute inset-0 bg-gradient-to-b from-[#7000FF]/10 via-transparent to-transparent"></div>
        <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[800px] h-[800px] bg-[#CCFF00]/5 rounded-full blur-3xl"></div>
        
        <div className="relative max-w-7xl mx-auto text-center">
          <div className="inline-flex items-center gap-2 px-4 py-2 bg-[#CCFF00]/10 border border-[#CCFF00]/30 rounded-sm mb-8">
            <Zap className="w-4 h-4 text-[#CCFF00]" />
            <span className="text-[#CCFF00] text-sm font-medium uppercase tracking-wide">
              PlayStation Betting Platform
            </span>
          </div>
          
          <h1 className="text-4xl sm:text-5xl lg:text-7xl font-black uppercase tracking-tight mb-6">
            BET ON YOUR<br />
            <span className="text-[#CCFF00]">GAMING SKILLS</span>
          </h1>
          
          <p className="text-lg text-zinc-400 max-w-2xl mx-auto mb-10">
            Challenge players worldwide in head-to-head matches or join tournaments. 
            Secure escrow system. Instant payouts. Real competition.
          </p>

          <div className="flex flex-col sm:flex-row items-center justify-center gap-4 mb-16">
            <Button
              onClick={() => navigate('/register')}
              className="w-full sm:w-auto px-8 py-6 bg-[#CCFF00] text-black font-black text-lg uppercase tracking-wide hover:bg-[#B3E600] transition-all"
              data-testid="hero-cta-btn"
            >
              Start Betting
              <ChevronRight className="w-5 h-5 ml-2" />
            </Button>
            <Button
              variant="outline"
              onClick={() => navigate('/login')}
              className="w-full sm:w-auto px-8 py-6 border-white/20 text-white hover:border-[#CCFF00] hover:text-[#CCFF00]"
              data-testid="hero-login-btn"
            >
              I Have An Account
            </Button>
          </div>

          {/* Stats */}
          {stats && (
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 max-w-3xl mx-auto" data-testid="platform-stats">
              <div className="bg-[#121212] border border-white/10 p-4 rounded-sm">
                <Users className="w-6 h-6 text-[#CCFF00] mb-2" />
                <p className="font-mono text-2xl font-bold">{stats.total_users}</p>
                <p className="text-xs text-zinc-500 uppercase">Players</p>
              </div>
              <div className="bg-[#121212] border border-white/10 p-4 rounded-sm">
                <Swords className="w-6 h-6 text-[#00F0FF] mb-2" />
                <p className="font-mono text-2xl font-bold">{stats.active_matches}</p>
                <p className="text-xs text-zinc-500 uppercase">Active Matches</p>
              </div>
              <div className="bg-[#121212] border border-white/10 p-4 rounded-sm">
                <Trophy className="w-6 h-6 text-[#7000FF] mb-2" />
                <p className="font-mono text-2xl font-bold">{stats.total_tournaments}</p>
                <p className="text-xs text-zinc-500 uppercase">Tournaments</p>
              </div>
              <div className="bg-[#121212] border border-white/10 p-4 rounded-sm">
                <Gamepad2 className="w-6 h-6 text-[#FF3B30] mb-2" />
                <p className="font-mono text-2xl font-bold">{stats.total_matches}</p>
                <p className="text-xs text-zinc-500 uppercase">Total Matches</p>
              </div>
            </div>
          )}
        </div>
      </section>

      {/* Games Section */}
      <section className="py-20 px-4 border-t border-white/10" data-testid="games-section">
        <div className="max-w-7xl mx-auto">
          <h2 className="text-2xl sm:text-3xl font-black uppercase text-center mb-4">
            SUPPORTED <span className="text-[#CCFF00]">GAMES</span>
          </h2>
          <p className="text-zinc-500 text-center mb-12">
            Compete in the most popular PlayStation titles
          </p>
          
          <div className="flex flex-wrap justify-center gap-3">
            {games.map((game) => (
              <div
                key={game}
                className="px-6 py-3 bg-[#121212] border border-white/10 rounded-sm text-sm font-medium hover:border-[#CCFF00]/50 transition-colors"
              >
                {game}
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section className="py-20 px-4 bg-[#0A0A0A]" data-testid="features-section">
        <div className="max-w-7xl mx-auto">
          <h2 className="text-2xl sm:text-3xl font-black uppercase text-center mb-4">
            WHY <span className="text-[#CCFF00]">PSBET</span>?
          </h2>
          <p className="text-zinc-500 text-center mb-12">
            The ultimate platform for competitive PlayStation gaming
          </p>
          
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            {features.map((feature, index) => (
              <div
                key={index}
                className="bg-[#121212] border border-white/10 p-6 rounded-sm hover:border-[#CCFF00]/30 transition-all group"
              >
                <div className="w-12 h-12 bg-[#CCFF00]/10 rounded-sm flex items-center justify-center mb-4 group-hover:bg-[#CCFF00]/20 transition-colors">
                  <feature.icon className="w-6 h-6 text-[#CCFF00]" />
                </div>
                <h3 className="font-bold text-lg mb-2">{feature.title}</h3>
                <p className="text-sm text-zinc-500">{feature.description}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="py-20 px-4 border-t border-white/10" data-testid="cta-section">
        <div className="max-w-3xl mx-auto text-center">
          <h2 className="text-3xl sm:text-4xl font-black uppercase mb-6">
            READY TO <span className="text-[#CCFF00]">COMPETE</span>?
          </h2>
          <p className="text-zinc-400 mb-8">
            Join thousands of players already betting on their skills. Create your account and start winning today.
          </p>
          <Button
            onClick={() => navigate('/register')}
            className="px-10 py-6 bg-[#CCFF00] text-black font-black text-lg uppercase tracking-wide hover:bg-[#B3E600]"
            data-testid="cta-signup-btn"
          >
            Create Free Account
          </Button>
        </div>
      </section>

      {/* Footer */}
      <footer className="py-8 px-4 border-t border-white/10">
        <div className="max-w-7xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <Gamepad2 className="w-6 h-6 text-[#CCFF00]" />
            <span className="font-bold">
              PS<span className="text-[#CCFF00]">BET</span>
            </span>
          </div>
          <p className="text-sm text-zinc-600">
            © 2026 PSBET Arena. All rights reserved.
          </p>
        </div>
      </footer>
    </div>
  );
};

export default Landing;
