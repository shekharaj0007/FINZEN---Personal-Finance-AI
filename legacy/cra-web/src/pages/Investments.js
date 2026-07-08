import React, { useEffect, useState } from 'react';
import {
  Box, Typography, Card, CardContent, Grid, Button, Dialog, DialogTitle,
  DialogContent, DialogActions, TextField, MenuItem, LinearProgress, Chip, IconButton,
} from '@mui/material';
import AddIcon from '@mui/icons-material/Add';
import DeleteIcon from '@mui/icons-material/Delete';
import TrendingUpIcon from '@mui/icons-material/TrendingUp';
import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer } from 'recharts';
import { getInvestments, addInvestment, deleteInvestment, getInvestmentInsights } from '../api';
import { formatCurrency } from '../utils/format';

const TYPES = [
  { value: 'mutual_fund', label: 'Mutual Fund' },
  { value: 'equity', label: 'Equity/Stocks' },
  { value: 'debt', label: 'Debt/PPF/FD' },
  { value: 'gold', label: 'Gold' },
  { value: 'crypto', label: 'Crypto' },
];

const COLORS = ['#6366f1', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6'];

export default function Investments() {
  const [investments, setInvestments] = useState([]);
  const [insights, setInsights] = useState(null);
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ name: '', type: 'mutual_fund', amount: '', current_value: '' });
  const [loading, setLoading] = useState(true);

  const load = () => {
    Promise.all([getInvestments(), getInvestmentInsights()])
      .then(([inv, ins]) => { setInvestments(inv.data); setInsights(ins.data); setLoading(false); })
      .catch(() => setLoading(false));
  };

  useEffect(load, []);

  const handleSubmit = async () => {
    await addInvestment({
      ...form,
      amount: parseFloat(form.amount),
      current_value: parseFloat(form.current_value || form.amount),
    });
    setOpen(false);
    setForm({ name: '', type: 'mutual_fund', amount: '', current_value: '' });
    load();
  };

  if (loading) return <LinearProgress />;

  const allocationData = insights?.allocation
    ? Object.entries(insights.allocation).map(([name, value]) => ({ name, value }))
    : [];

  return (
    <Box>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
        <Box>
          <Typography variant="h4">Investment Insights</Typography>
          <Typography color="text.secondary">Track portfolio & get AI-powered investment advice</Typography>
        </Box>
        <Button variant="contained" startIcon={<AddIcon />} onClick={() => setOpen(true)}>Add Investment</Button>
      </Box>

      {insights && (
        <Grid container spacing={2} sx={{ mb: 3 }}>
          {[
            { label: 'Total Invested', value: insights.total_invested },
            { label: 'Portfolio Value', value: insights.total_portfolio_value },
            { label: 'Total Returns', value: insights.total_returns, color: insights.total_returns >= 0 ? 'success.main' : 'error.main' },
            { label: 'Savings Rate', value: `${insights.savings_rate}%` },
          ].map(({ label, value, color }) => (
            <Grid item xs={6} md={3} key={label}>
              <Card>
                <CardContent>
                  <Typography variant="body2" color="text.secondary">{label}</Typography>
                  <Typography variant="h5" fontWeight={700} sx={{ color: color || 'text.primary' }}>
                    {typeof value === 'number' ? formatCurrency(value) : value}
                  </Typography>
                </CardContent>
              </Card>
            </Grid>
          ))}
        </Grid>
      )}

      <Grid container spacing={2}>
        <Grid item xs={12} md={5}>
          <Card sx={{ p: 2 }}>
            <Typography variant="h6" gutterBottom>Asset Allocation</Typography>
            {allocationData.length > 0 ? (
              <ResponsiveContainer width="100%" height={250}>
                <PieChart>
                  <Pie data={allocationData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={90} label={({ name, percent }) => `${name} ${(percent*100).toFixed(0)}%`}>
                    {allocationData.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
                  </Pie>
                  <Tooltip formatter={v => formatCurrency(v)} />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <Typography color="text.secondary" sx={{ py: 4, textAlign: 'center' }}>Add investments to see allocation</Typography>
            )}
          </Card>

          {insights?.recommendations && (
            <Card sx={{ p: 2, mt: 2 }}>
              <Typography variant="h6" gutterBottom>AI Recommendations</Typography>
              {insights.recommendations.map((rec, i) => (
                <Box key={i} sx={{ mb: 1.5, p: 1.5, bgcolor: 'rgba(99,102,241,0.08)', borderRadius: 2 }}>
                  <Typography variant="subtitle2">{rec.title}</Typography>
                  <Typography variant="body2" color="text.secondary">{rec.description}</Typography>
                </Box>
              ))}
            </Card>
          )}
        </Grid>

        <Grid item xs={12} md={7}>
          <Card>
            {investments.map(inv => (
              <Box key={inv.id} sx={{ p: 2, borderBottom: '1px solid rgba(148,163,184,0.1)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                  <TrendingUpIcon color={inv.returns >= 0 ? 'success' : 'error'} />
                  <Box>
                    <Typography variant="subtitle1" fontWeight={600}>{inv.name}</Typography>
                    <Box sx={{ display: 'flex', gap: 1, mt: 0.5 }}>
                      <Chip label={inv.type.replace('_', ' ')} size="small" variant="outlined" />
                      <Typography variant="caption" color="text.secondary">Invested: {formatCurrency(inv.amount)}</Typography>
                    </Box>
                  </Box>
                </Box>
                <Box sx={{ textAlign: 'right' }}>
                  <Typography variant="h6" fontWeight={700}>{formatCurrency(inv.current_value)}</Typography>
                  <Typography variant="caption" color={inv.returns >= 0 ? 'success.main' : 'error.main'}>
                    {inv.returns >= 0 ? '+' : ''}{formatCurrency(inv.returns)} ({inv.returns_pct.toFixed(1)}%)
                  </Typography>
                  <IconButton size="small" onClick={() => deleteInvestment(inv.id).then(load)} sx={{ ml: 1 }}><DeleteIcon fontSize="small" /></IconButton>
                </Box>
              </Box>
            ))}
            {investments.length === 0 && (
              <Box sx={{ p: 4, textAlign: 'center', color: 'text.secondary' }}>No investments tracked yet</Box>
            )}
          </Card>
        </Grid>
      </Grid>

      <Dialog open={open} onClose={() => setOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Add Investment</DialogTitle>
        <DialogContent sx={{ display: 'flex', flexDirection: 'column', gap: 2, pt: '16px !important' }}>
          <TextField label="Name" value={form.name} onChange={e => setForm(f => ({ ...f, name: e.target.value }))} fullWidth placeholder="e.g. Nifty 50 Index Fund" />
          <TextField select label="Type" value={form.type} onChange={e => setForm(f => ({ ...f, type: e.target.value }))} fullWidth>
            {TYPES.map(t => <MenuItem key={t.value} value={t.value}>{t.label}</MenuItem>)}
          </TextField>
          <TextField label="Invested Amount (₹)" type="number" value={form.amount} onChange={e => setForm(f => ({ ...f, amount: e.target.value }))} fullWidth />
          <TextField label="Current Value (₹)" type="number" value={form.current_value} onChange={e => setForm(f => ({ ...f, current_value: e.target.value }))} fullWidth placeholder="Leave blank if same as invested" />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpen(false)}>Cancel</Button>
          <Button variant="contained" onClick={handleSubmit} disabled={!form.name || !form.amount}>Save</Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}
