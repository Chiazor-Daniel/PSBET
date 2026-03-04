import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { getDisputes } from '../services/api';
import { 
  AlertTriangle,
  Clock,
  CheckCircle,
  XCircle,
  ArrowRight
} from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';

const Disputes = () => {
  const [disputes, setDisputes] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchDisputes = async () => {
      try {
        const data = await getDisputes();
        setDisputes(data);
      } catch (error) {
        console.error('Failed to fetch disputes:', error);
      } finally {
        setLoading(false);
      }
    };
    fetchDisputes();
  }, []);

  const getStatusStyle = (status) => {
    const styles = {
      pending: { 
        bg: 'bg-yellow-500/20', 
        text: 'text-yellow-500', 
        icon: Clock,
        label: 'Under Review'
      },
      resolved: { 
        bg: 'bg-green-500/20', 
        text: 'text-green-500', 
        icon: CheckCircle,
        label: 'Resolved'
      },
      rejected: { 
        bg: 'bg-red-500/20', 
        text: 'text-red-500', 
        icon: XCircle,
        label: 'Rejected'
      }
    };
    return styles[status] || styles.pending;
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="w-8 h-8 border-2 border-[#CCFF00] border-t-transparent rounded-full animate-spin"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6" data-testid="disputes-page">
      {/* Header */}
      <div>
        <h1 className="text-2xl sm:text-3xl font-black uppercase">
          <span className="text-[#FF3B30]">Disputes</span>
        </h1>
        <p className="text-zinc-500 mt-1">Track your filed disputes</p>
      </div>

      {/* Info Card */}
      <Card className="bg-[#FF3B30]/10 border-[#FF3B30]/30">
        <CardContent className="p-4">
          <div className="flex items-start gap-3">
            <AlertTriangle className="w-5 h-5 text-[#FF3B30] flex-shrink-0 mt-0.5" />
            <div className="text-sm text-zinc-400">
              <p className="font-medium text-white mb-1">How Disputes Work</p>
              <p>When you file a dispute, our team reviews the match details and evidence provided. Resolution typically takes 24-48 hours. Both parties will be notified of the outcome.</p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Disputes List */}
      <Card className="bg-[#121212] border-white/10">
        <CardHeader>
          <CardTitle className="text-lg font-bold uppercase">Your Disputes</CardTitle>
        </CardHeader>
        <CardContent>
          {disputes.length === 0 ? (
            <div className="text-center py-12">
              <AlertTriangle className="w-16 h-16 text-zinc-600 mx-auto mb-4" />
              <h3 className="text-xl font-bold mb-2">No Disputes</h3>
              <p className="text-zinc-500">You haven't filed any disputes yet.</p>
            </div>
          ) : (
            <div className="space-y-4">
              {disputes.map((dispute) => {
                const statusStyle = getStatusStyle(dispute.status);
                const StatusIcon = statusStyle.icon;

                return (
                  <div
                    key={dispute.id}
                    className="bg-[#0A0A0A] border border-white/10 rounded-sm p-5"
                    data-testid={`dispute-${dispute.id}`}
                  >
                    <div className="flex items-start justify-between mb-4">
                      <div>
                        <div className="flex items-center gap-2 mb-1">
                          <StatusIcon className={`w-5 h-5 ${statusStyle.text}`} />
                          <span className={`text-sm font-medium ${statusStyle.text}`}>
                            {statusStyle.label}
                          </span>
                        </div>
                        <p className="text-xs text-zinc-500">
                          Filed on {new Date(dispute.created_at).toLocaleString()}
                        </p>
                      </div>
                      <Link
                        to={`/matches/${dispute.match_id}`}
                        className="text-sm text-[#CCFF00] hover:underline flex items-center gap-1"
                      >
                        View Match <ArrowRight className="w-4 h-4" />
                      </Link>
                    </div>

                    <div className="mb-4">
                      <p className="text-sm text-zinc-500 mb-1">Reason</p>
                      <p className="text-white">{dispute.reason}</p>
                    </div>

                    {dispute.evidence && (
                      <div className="mb-4">
                        <p className="text-sm text-zinc-500 mb-1">Evidence</p>
                        <p className="text-zinc-400">{dispute.evidence}</p>
                      </div>
                    )}

                    {dispute.resolution && (
                      <div className="bg-[#121212] border border-white/10 rounded-sm p-4">
                        <p className="text-sm text-zinc-500 mb-1">Resolution</p>
                        <p className="text-white">{dispute.resolution}</p>
                      </div>
                    )}

                    <div className="flex items-center gap-2 mt-4 pt-4 border-t border-white/5">
                      <span className="text-xs text-zinc-500">Dispute ID:</span>
                      <span className="font-mono text-xs">{dispute.id.slice(0, 8)}...</span>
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

export default Disputes;
