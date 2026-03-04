import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL || 'http://127.0.0.1:8000'}/api`;

const getAuthHeaders = () => {
  const token = localStorage.getItem('token');
  return token ? { Authorization: `Bearer ${token}` } : {};
};

// Games
export const getGames = async () => {
  const response = await axios.get(`${API}/games`);
  return response.data;
};

// Matches
export const getMatches = async (status, gameId) => {
  const params = new URLSearchParams();
  if (status) params.append('status', status);
  if (gameId) params.append('game_id', gameId);
  const response = await axios.get(`${API}/matches?${params}`);
  return response.data;
};

export const getMatch = async (id) => {
  const response = await axios.get(`${API}/matches/${id}`, { headers: getAuthHeaders() });
  return response.data;
};

export const getMyMatches = async () => {
  const response = await axios.get(`${API}/my/matches`, { headers: getAuthHeaders() });
  return response.data;
};

export const createMatch = async (data) => {
  const response = await axios.post(`${API}/matches`, data, { headers: getAuthHeaders() });
  return response.data;
};

export const joinMatch = async (id) => {
  const response = await axios.post(`${API}/matches/${id}/join`, {}, { headers: getAuthHeaders() });
  return response.data;
};

export const reportWinner = async (matchId, winnerId) => {
  const response = await axios.post(
    `${API}/matches/${matchId}/report-winner?winner_id=${winnerId}`,
    {},
    { headers: getAuthHeaders() }
  );
  return response.data;
};

export const cancelMatch = async (id) => {
  const response = await axios.post(`${API}/matches/${id}/cancel`, {}, { headers: getAuthHeaders() });
  return response.data;
};

// Tournaments
export const getTournaments = async (status, gameId) => {
  const params = new URLSearchParams();
  if (status) params.append('status', status);
  if (gameId) params.append('game_id', gameId);
  const response = await axios.get(`${API}/tournaments?${params}`);
  return response.data;
};

export const getTournament = async (id) => {
  const response = await axios.get(`${API}/tournaments/${id}`, { headers: getAuthHeaders() });
  return response.data;
};

export const createTournament = async (data) => {
  const response = await axios.post(`${API}/tournaments`, data, { headers: getAuthHeaders() });
  return response.data;
};

export const joinTournament = async (id) => {
  const response = await axios.post(`${API}/tournaments/${id}/join`, {}, { headers: getAuthHeaders() });
  return response.data;
};

// Chat
export const getChatMessages = async (matchId) => {
  const response = await axios.get(`${API}/chat/${matchId}`, { headers: getAuthHeaders() });
  return response.data;
};

export const sendChatMessage = async (matchId, message) => {
  const response = await axios.post(
    `${API}/chat`,
    { match_id: matchId, message },
    { headers: getAuthHeaders() }
  );
  return response.data;
};

// Disputes
export const getDisputes = async () => {
  const response = await axios.get(`${API}/disputes`, { headers: getAuthHeaders() });
  return response.data;
};

export const getDispute = async (id) => {
  const response = await axios.get(`${API}/disputes/${id}`, { headers: getAuthHeaders() });
  return response.data;
};

export const createDispute = async (data) => {
  const response = await axios.post(`${API}/disputes`, data, { headers: getAuthHeaders() });
  return response.data;
};

export const getDisputeForMatch = async (matchId) => {
  const response = await axios.get(`${API}/disputes/match/${matchId}`, { headers: getAuthHeaders() });
  return response.data;
};

export const submitDisputeEvidence = async (disputeId, formData) => {
  const response = await axios.post(
    `${API}/disputes/${disputeId}/submit-evidence`,
    formData,
    { 
      headers: { 
        ...getAuthHeaders(),
        'Content-Type': 'multipart/form-data'
      } 
    }
  );
  return response.data;
};

export const getMatchResultStatus = async (matchId) => {
  const response = await axios.get(`${API}/matches/${matchId}/result-status`, { headers: getAuthHeaders() });
  return response.data;
};

// Leaderboard
export const getLeaderboard = async (limit = 20) => {
  const response = await axios.get(`${API}/leaderboard?limit=${limit}`);
  return response.data;
};

// Wallet
export const getDepositPackages = async () => {
  const response = await axios.get(`${API}/wallet/packages`);
  return response.data;
};

export const createDeposit = async (packageId, paymentMethod = 'card') => {
  const response = await axios.post(
    `${API}/wallet/deposit`,
    { package_id: packageId, origin_url: window.location.origin, payment_method: paymentMethod },
    { headers: getAuthHeaders() }
  );
  return response.data;
};

export const checkPaymentStatus = async (sessionId) => {
  const response = await axios.get(`${API}/wallet/status/${sessionId}`, { headers: getAuthHeaders() });
  return response.data;
};

export const getTransactions = async () => {
  const response = await axios.get(`${API}/wallet/transactions`, { headers: getAuthHeaders() });
  return response.data;
};

// Profile
export const updateProfile = async (data) => {
  const params = new URLSearchParams();
  if (data.psn_id !== undefined) params.append('psn_id', data.psn_id);
  const response = await axios.put(`${API}/profile?${params}`, {}, { headers: getAuthHeaders() });
  return response.data;
};

// Stats
export const getPlatformStats = async () => {
  const response = await axios.get(`${API}/stats`);
  return response.data;
};
