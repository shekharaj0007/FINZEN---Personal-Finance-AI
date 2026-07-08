import React, { useEffect, useState, useRef } from 'react';
import {
  Box, Typography, Grid, Card, CardContent, Chip, LinearProgress, TextField,
  Button, List, ListItem, ListItemIcon, ListItemText, Paper, Avatar,
} from '@mui/material';
import PsychologyIcon from '@mui/icons-material/Psychology';
import TrendingUpIcon from '@mui/icons-material/TrendingUp';
import TrendingDownIcon from '@mui/icons-material/TrendingDown';
import LightbulbIcon from '@mui/icons-material/Lightbulb';
import FlagIcon from '@mui/icons-material/Flag';
import WarningIcon from '@mui/icons-material/Warning';
import SendIcon from '@mui/icons-material/Send';
import SmartToyIcon from '@mui/icons-material/SmartToy';
import PersonIcon from '@mui/icons-material/Person';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { getAdvisor, aiChat } from '../api';
import { formatCurrency, trendColor, trendIcon } from '../utils/format';

export default function AIAdvisor() {
  const [data, setData] = useState(null);
  const [messages, setMessages] = useState([
    { role: 'bot', text: 'Hi! I\'m your FinZen AI Advisor. Ask me about spending, budgets, savings, or investments.' },
  ]);
  const [input, setInput] = useState('');
  const [chatLoading, setChatLoading] = useState(false);
  const chatEnd = useRef(null);

  useEffect(() => {
    getAdvisor().then(r => setData(r.data)).catch(() => {});
  }, []);

  useEffect(() => { chatEnd.current?.scrollIntoView({ behavior: 'smooth' }); }, [messages]);

  const sendMessage = async () => {
    if (!input.trim()) return;
    const msg = input.trim();
    setInput('');
    setMessages(m => [...m, { role: 'user', text: msg }]);
    setChatLoading(true);
    try {
      const res = await aiChat(msg);
      setMessages(m => [...m, { role: 'bot', text: res.data.response }]);
    } catch {
      setMessages(m => [...m, { role: 'bot', text: 'Sorry, I couldn\'t process that. Make sure the backend is running.' }]);
    }
    setChatLoading(false);
  };

  if (!data) return <LinearProgress />;

  const forecast = data.spending_forecast;
  const balance = data.balance_forecast;
  const invest = data.investment_insights;

  return (
    <Box>
      <Box sx={{ mb: 3 }}>
        <Typography variant="h4" sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          <PsychologyIcon color="primary" /> AI Finance Advisor
        </Typography>
        <Typography color="text.secondary">Smart insights powered by your real financial data</Typography>
      </Box>

      <Grid container spacing={2} sx={{ mb: 3 }}>
        <Grid item xs={12} sm={6} md={3}>
          <Card sx={{ bgcolor: 'rgba(99,102,241,0.1)', border: '1px solid rgba(99,102,241,0.3)' }}>
            <CardContent>
              <Typography variant="body2" color="text.secondary">Next Month Forecast</Typography>
              <Typography variant="h5" fontWeight={700}>{formatCurrency(forecast.next_month_expense)}</Typography>
              <Chip label={`${trendIcon(forecast.trend)} ${forecast.trend}`} size="small" sx={{ mt: 1, bgcolor: trendColor(forecast.trend), color: '#fff' }} />
              <Typography variant="caption" display="block" sx={{ mt: 0.5 }}>{Math.round(forecast.confidence * 100)}% confidence</Typography>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <Card sx={{ bgcolor: 'rgba(16,185,129,0.1)', border: '1px solid rgba(16,185,129,0.3)' }}>
            <CardContent>
              <Typography variant="body2" color="text.secondary">Predicted Balance</Typography>
              <Typography variant="h5" fontWeight={700}>{formatCurrency(balance.predicted_balance)}</Typography>
              <Chip label={`${trendIcon(balance.trend)} ${balance.trend}`} size="small" sx={{ mt: 1, bgcolor: trendColor(balance.trend === 'increasing' ? 'decreasing' : balance.trend === 'decreasing' ? 'increasing' : 'stable'), color: '#fff' }} />
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <Card sx={{ bgcolor: 'rgba(245,158,11,0.1)', border: '1px solid rgba(245,158,11,0.3)' }}>
            <CardContent>
              <Typography variant="body2" color="text.secondary">Savings Rate</Typography>
              <Typography variant="h5" fontWeight={700}>{invest.savings_rate}%</Typography>
              <Typography variant="caption" color="text.secondary">Monthly surplus: {formatCurrency(invest.monthly_surplus)}</Typography>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <Card sx={{ bgcolor: 'rgba(139,92,246,0.1)', border: '1px solid rgba(139,92,246,0.3)' }}>
            <CardContent>
              <Typography variant="body2" color="text.secondary">Portfolio Value</Typography>
              <Typography variant="h5" fontWeight={700}>{formatCurrency(invest.total_portfolio_value)}</Typography>
              <Typography variant="caption" color={invest.total_returns >= 0 ? 'success.main' : 'error.main'}>
                {invest.total_returns >= 0 ? '+' : ''}{formatCurrency(invest.total_returns)} returns
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      <Grid container spacing={2}>
        <Grid item xs={12} md={7}>
          <Card sx={{ p: 2, mb: 2 }}>
            <Typography variant="h6" gutterBottom>Spending Prediction</Typography>
            <ResponsiveContainer width="100%" height={220}>
              <AreaChart data={forecast.historical}>
                <defs>
                  <linearGradient id="expGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#6366f1" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#6366f1" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.1)" />
                <XAxis dataKey="month" stroke="#94a3b8" fontSize={11} />
                <YAxis stroke="#94a3b8" fontSize={11} tickFormatter={v => `₹${(v/1000).toFixed(0)}k`} />
                <Tooltip formatter={v => formatCurrency(v)} contentStyle={{ background: '#1e293b', border: 'none', borderRadius: 8 }} />
                <Area type="monotone" dataKey="expense" stroke="#6366f1" fill="url(#expGrad)" strokeWidth={2} name="Expenses" />
              </AreaChart>
            </ResponsiveContainer>
          </Card>

          <Card sx={{ p: 2 }}>
            <Typography variant="h6" gutterBottom sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <LightbulbIcon color="warning" /> Investment Insights
            </Typography>
            {invest.insights.map((tip, i) => (
              <Typography key={i} variant="body2" sx={{ mb: 1, pl: 1, borderLeft: '3px solid', borderColor: 'primary.main' }}>{tip}</Typography>
            ))}
            <Box sx={{ mt: 2 }}>
              {invest.recommendations.map((rec, i) => (
                <Card key={i} variant="outlined" sx={{ mb: 1, p: 1.5 }}>
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <Box>
                      <Typography variant="subtitle2">{rec.title}</Typography>
                      <Typography variant="body2" color="text.secondary">{rec.description}</Typography>
                    </Box>
                    <Chip label={rec.priority} size="small" color={rec.priority === 'high' ? 'error' : rec.priority === 'medium' ? 'warning' : 'default'} />
                  </Box>
                </Card>
              ))}
            </Box>
          </Card>
        </Grid>

        <Grid item xs={12} md={5}>
          <Card sx={{ p: 2, mb: 2 }}>
            <Typography variant="h6" gutterBottom sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <FlagIcon color="secondary" /> Suggested Goals
            </Typography>
            <List dense>
              {data.suggested_goals.map((g, i) => (
                <ListItem key={i}><ListItemIcon sx={{ minWidth: 32 }}><TrendingUpIcon fontSize="small" color="secondary" /></ListItemIcon><ListItemText primary={g} /></ListItem>
              ))}
            </List>
          </Card>

          {data.anomalies.length > 0 && (
            <Card sx={{ p: 2, mb: 2 }}>
              <Typography variant="h6" gutterBottom sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                <WarningIcon color="warning" /> Unusual Transactions
              </Typography>
              {data.anomalies.map(a => (
                <Box key={a.id} sx={{ mb: 1, p: 1, bgcolor: 'rgba(245,158,11,0.1)', borderRadius: 1 }}>
                  <Typography variant="subtitle2">{formatCurrency(a.amount)} — {a.category}</Typography>
                  <Typography variant="caption" color="text.secondary">{a.reason}</Typography>
                </Box>
              ))}
            </Card>
          )}

          <Paper sx={{ p: 2, display: 'flex', flexDirection: 'column', height: 360 }}>
            <Typography variant="h6" gutterBottom sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <SmartToyIcon color="primary" /> Chat with Advisor
            </Typography>
            <Box sx={{ flex: 1, overflow: 'auto', mb: 2 }}>
              {messages.map((m, i) => (
                <Box key={i} sx={{ display: 'flex', gap: 1, mb: 1.5, flexDirection: m.role === 'user' ? 'row-reverse' : 'row' }}>
                  <Avatar sx={{ width: 28, height: 28, bgcolor: m.role === 'user' ? 'primary.main' : 'secondary.dark' }}>
                    {m.role === 'user' ? <PersonIcon sx={{ fontSize: 16 }} /> : <SmartToyIcon sx={{ fontSize: 16 }} />}
                  </Avatar>
                  <Box sx={{ bgcolor: m.role === 'user' ? 'primary.dark' : 'background.paper', p: 1.5, borderRadius: 2, maxWidth: '80%', whiteSpace: 'pre-wrap' }}>
                    <Typography variant="body2">{m.text}</Typography>
                  </Box>
                </Box>
              ))}
              {chatLoading && <LinearProgress sx={{ mb: 1 }} />}
              <div ref={chatEnd} />
            </Box>
            <Box sx={{ display: 'flex', gap: 1 }}>
              <TextField size="small" fullWidth placeholder="Ask about spending, budgets, savings..." value={input} onChange={e => setInput(e.target.value)} onKeyDown={e => e.key === 'Enter' && sendMessage()} />
              <Button variant="contained" onClick={sendMessage} disabled={chatLoading}><SendIcon /></Button>
            </Box>
          </Paper>
        </Grid>
      </Grid>
    </Box>
  );
}
