import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import axios from 'axios';
import { toast } from 'sonner';
import { Gamepad2, Mail, ArrowLeft, Loader2, CheckCircle } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';

const API = process.env.REACT_APP_BACKEND_URL || 'http://127.0.0.1:8000';

const ForgotPassword = () => {
  const [email, setEmail] = useState('');
  const [loading, setLoading] = useState(false);
  const [emailSent, setEmailSent] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!email) return;

    setLoading(true);
    try {
      await axios.post(`${API}/api/auth/forgot-password`, { email });
      setEmailSent(true);
      toast.success('Reset email sent! Check your inbox.');
    } catch (error) {
      // Even on error, show success to prevent email enumeration
      setEmailSent(true);
      toast.success('If an account exists with that email, a reset link has been sent.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#050505] grid-pattern flex items-center justify-center px-4">
      <div className="w-full max-w-md">
        {/* Logo */}
        <Link to="/" className="flex items-center justify-center gap-2 mb-8">
          <Gamepad2 className="w-8 h-8 text-[#CCFF00]" />
          <span className="font-black text-2xl">
            PS<span className="text-[#CCFF00]">BET</span>
          </span>
        </Link>

        <Card className="bg-[#121212] border-white/10">
          <CardHeader className="text-center">
            <CardTitle className="text-2xl font-bold uppercase">
              {emailSent ? 'Check Your Email' : 'Forgot Password'}
            </CardTitle>
            <p className="text-zinc-400 text-sm mt-2">
              {emailSent 
                ? 'We sent you a password reset link'
                : 'Enter your email to receive a reset link'
              }
            </p>
          </CardHeader>
          <CardContent>
            {emailSent ? (
              <div className="text-center space-y-6">
                <div className="w-16 h-16 bg-[#CCFF00]/20 rounded-full flex items-center justify-center mx-auto">
                  <CheckCircle className="w-8 h-8 text-[#CCFF00]" />
                </div>
                <div className="space-y-2">
                  <p className="text-zinc-300">
                    If an account exists for <strong className="text-white">{email}</strong>, you'll receive a password reset link shortly.
                  </p>
                  <p className="text-zinc-500 text-sm">
                    The link will expire in 1 hour.
                  </p>
                </div>
                <div className="space-y-3 pt-4">
                  <Button
                    onClick={() => setEmailSent(false)}
                    variant="outline"
                    className="w-full border-white/20"
                  >
                    Try another email
                  </Button>
                  <Link to="/login">
                    <Button className="w-full bg-[#CCFF00] text-black font-bold hover:bg-[#B3E600]">
                      Back to Login
                    </Button>
                  </Link>
                </div>
              </div>
            ) : (
              <form onSubmit={handleSubmit} className="space-y-6">
                <div className="space-y-2">
                  <Label htmlFor="email" className="text-zinc-400">Email Address</Label>
                  <div className="relative">
                    <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-zinc-500" />
                    <Input
                      id="email"
                      type="email"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      placeholder="you@example.com"
                      className="pl-10 bg-[#0A0A0A] border-white/10 focus:border-[#CCFF00] h-12"
                      required
                      data-testid="forgot-password-email"
                    />
                  </div>
                </div>

                <Button
                  type="submit"
                  disabled={loading || !email}
                  className="w-full bg-[#CCFF00] text-black font-bold hover:bg-[#B3E600] h-12 text-lg"
                  data-testid="send-reset-link-btn"
                >
                  {loading ? (
                    <Loader2 className="w-5 h-5 animate-spin" />
                  ) : (
                    <>
                      Send Reset Link
                    </>
                  )}
                </Button>

                <Link 
                  to="/login" 
                  className="flex items-center justify-center gap-2 text-zinc-400 hover:text-white transition-colors"
                >
                  <ArrowLeft className="w-4 h-4" />
                  Back to Login
                </Link>
              </form>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

export default ForgotPassword;
