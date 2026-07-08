import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Grid, Card, CardContent, Typography, Box, LinearProgress, Chip, Button } from '@mui/material';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';
import PsychologyIcon from '@mui/icons-material/Psychology';
import { getSummary, getTrends, getAdvisor } from '../api';
import { formatCurrency, trendColor } from '../utils/format';

const PIE_COLORS = ['#6366f1', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#06b6d4'];

export default function Dashboard() {
  const [summary, setSummary] = useState(null);
  const [trends, setTrends] = useState([]);
  const [advisor, setAdvisor] = useState(null);
  const navigate = useNavigate();

  useEffect(() => {
    Promise.all([getSummary(), getTrends(), getAdvisor()])
      .then(([s, t, a]) => { setSummary(s.data); setTrends(t.data); setAdvisor(a.data); })
      .catch(() => {});
  }, []);

  if (!summary) return <LinearProgress />;

  const pieData = trends.length > 0
    ? Object.entries(trends[trends.length - 1]?.category_expenses || {}).map(([name, val]) => ({ name, value: val }))
    : [];

  return (
    <Box>
      <Typography variant="h4" gutterBottom>Dashboard</Typography>
      <Typography color="text.secondary" sx={{ mb: 3 }}>Your financial overview at a glance</Typography>

      <Grid container spacing={2} sx={{ mb: 3 }}>
        {[
          { label: 'Balance', value: summary.balance, color: '#6366f1' },
          { label: 'Monthly Income', value: summary.monthly_income, color: '#10b981' },
          { label: 'Monthly Expenses', value: summary.monthly_expenses, color: '#ef4444' },
          { label: 'Monthly Savings', value: summary.monthly_balance, color: '#f59e0b' },
        ].map(({ label, value, color }) => (
          <Grid item xs={6} md={3} key={label}>
            <Card>
              <CardContent>
                <Typography variant="body2" color="text.secondary">{label}</Typography>
                <Typography variant="h5" sx={{ color, fontWeight: 700 }}>{formatCurrency(value)}</Typography>
              </CardContent>
            </Card>
          </Grid>
        ))}
      </Grid>

      <Grid container spacing={2}>
        <Grid item xs={12} md={8}>
          <Card sx={{ p: 2 }}>
            <Typography variant="h6" gutterBottom>Income vs Expenses (6 months)</Typography>
            <ResponsiveContainer width="100%" height={280}>
              <LineChart data={trends}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.1)" />
                <XAxis dataKey="month" stroke="#94a3b8" fontSize={12} />
                <YAxis stroke="#94a3b8" fontSize={12} tickFormatter={v => `₹${(v/1000).toFixed(0)}k`} />
                <Tooltip formatter={v => formatCurrency(v)} contentStyle={{ background: '#1e293b', border: 'none', borderRadius: 8 }} />
                <Line type="monotone" dataKey="income" stroke="#10b981" strokeWidth={2} dot={false} name="Income" />
                <Line type="monotone" dataKey="expense" stroke="#ef4444" strokeWidth={2} dot={false} name="Expense" />
              </LineChart>
            </ResponsiveContainer>
          </Card>
        </Grid>

        <Grid item xs={12} md={4}>
          <Card sx={{ p: 2, height: '100%' }}>
            <Typography variant="h6" gutterBottom>Top Categories</Typography>
            {pieData.length > 0 ? (
              <ResponsiveContainer width="100%" height={200}>
                <PieChart>
                  <Pie data={pieData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={80} label={({ name, percent }) => `${name} ${(percent*100).toFixed(0)}%`}>
                    {pieData.map((_, i) => <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />)}
                  </Pie>
                  <Tooltip formatter={v => formatCurrency(v)} />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <Typography color="text.secondary" sx={{ py: 4, textAlign: 'center' }}>Add expenses to see breakdown</Typography>
            )}
          </Card>
        </Grid>

        {advisor && (
          <Grid item xs={12}>
            <Card sx={{ p: 2, background: 'linear-gradient(135deg, rgba(99,102,241,0.15), rgba(16,185,129,0.1))' }}>
              <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 2 }}>
                <Box>
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
                    <PsychologyIcon color="primary" />
                    <Typography variant="h6">AI Advisor Insight</Typography>
                    <Chip label={`Next month: ${formatCurrency(advisor.spending_forecast?.next_month_expense)}`} size="small" sx={{ bgcolor: trendColor(advisor.spending_forecast?.trend), color: '#fff' }} />
                  </Box>
                  <Typography color="text.secondary">{advisor.tips?.[0]}</Typography>
                </Box>
                <Button variant="contained" onClick={() => navigate('/advisor')}>Open AI Advisor</Button>
              </Box>
            </Card>
          </Grid>
        )}
      </Grid>
    </Box>
  );
}
