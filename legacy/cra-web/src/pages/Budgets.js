import React, { useEffect, useState } from 'react';
import {
  Box, Typography, Card, CardContent, Grid, Button, Dialog, DialogTitle,
  DialogContent, DialogActions, TextField, MenuItem, LinearProgress, LinearProgress as MuiLinear,
  Chip, Alert,
} from '@mui/material';
import AddIcon from '@mui/icons-material/Add';
import AutoAwesomeIcon from '@mui/icons-material/AutoAwesome';
import { getBudgets, getCategories, addBudget, deleteBudget, getBudgetSuggestions } from '../api';
import { formatCurrency } from '../utils/format';

export default function Budgets() {
  const [budgets, setBudgets] = useState([]);
  const [categories, setCategories] = useState([]);
  const [suggestions, setSuggestions] = useState([]);
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ category_id: '', amount: '', period: 'monthly' });
  const [loading, setLoading] = useState(true);

  const load = () => {
    Promise.all([getBudgets(), getCategories(), getBudgetSuggestions()])
      .then(([b, c, s]) => { setBudgets(b.data); setCategories(c.data); setSuggestions(s.data.suggestions || []); setLoading(false); })
      .catch(() => setLoading(false));
  };

  useEffect(load, []);

  const handleSubmit = async () => {
    await addBudget({ ...form, amount: parseFloat(form.amount), category_id: parseInt(form.category_id) });
    setOpen(false);
    load();
  };

  const applySuggestion = (s) => {
    setForm({ category_id: s.category_id, amount: s.recommended_amount, period: 'monthly' });
    setOpen(true);
  };

  if (loading) return <LinearProgress />;

  return (
    <Box>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
        <Box>
          <Typography variant="h4">Budget Planning</Typography>
          <Typography color="text.secondary">Set limits & get AI-powered budget recommendations</Typography>
        </Box>
        <Button variant="contained" startIcon={<AddIcon />} onClick={() => setOpen(true)}>Add Budget</Button>
      </Box>

      {suggestions.length > 0 && (
        <Alert icon={<AutoAwesomeIcon />} severity="info" sx={{ mb: 3 }}>
          <Typography variant="subtitle2" gutterBottom>AI Budget Suggestions (based on your spending history)</Typography>
          <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap', mt: 1 }}>
            {suggestions.slice(0, 4).map(s => (
              <Chip
                key={s.category_id}
                label={`${s.category_name}: ${formatCurrency(s.recommended_amount)}/mo`}
                onClick={() => applySuggestion(s)}
                clickable
                variant="outlined"
              />
            ))}
          </Box>
        </Alert>
      )}

      <Grid container spacing={2}>
        {budgets.map(b => {
          const pct = b.amount > 0 ? Math.min((b.spent / b.amount) * 100, 100) : 0;
          const over = b.spent > b.amount;
          return (
            <Grid item xs={12} sm={6} md={4} key={b.id}>
              <Card>
                <CardContent>
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                    <Typography variant="h6">{b.category_name}</Typography>
                    <Chip label={b.period} size="small" variant="outlined" />
                  </Box>
                  <Typography variant="body2" color="text.secondary" gutterBottom>
                    {formatCurrency(b.spent)} / {formatCurrency(b.amount)}
                  </Typography>
                  <MuiLinear
                    variant="determinate"
                    value={pct}
                    sx={{
                      height: 8, borderRadius: 4, mb: 1,
                      '& .MuiLinearProgress-bar': { bgcolor: over ? 'error.main' : pct > 80 ? 'warning.main' : 'success.main' },
                    }}
                  />
                  <Box sx={{ display: 'flex', justifyContent: 'space-between' }}>
                    <Typography variant="caption" color={over ? 'error.main' : 'text.secondary'}>
                      {over ? `Over by ${formatCurrency(b.spent - b.amount)}` : `${(100 - pct).toFixed(0)}% remaining`}
                    </Typography>
                    <Button size="small" color="error" onClick={() => deleteBudget(b.id).then(load)}>Remove</Button>
                  </Box>
                </CardContent>
              </Card>
            </Grid>
          );
        })}
        {budgets.length === 0 && (
          <Grid item xs={12}>
            <Card><CardContent sx={{ textAlign: 'center', py: 4, color: 'text.secondary' }}>No budgets set. Use AI suggestions above or create one.</CardContent></Card>
          </Grid>
        )}
      </Grid>

      <Dialog open={open} onClose={() => setOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Create Budget</DialogTitle>
        <DialogContent sx={{ display: 'flex', flexDirection: 'column', gap: 2, pt: '16px !important' }}>
          <TextField select label="Category" value={form.category_id} onChange={e => setForm(f => ({ ...f, category_id: e.target.value }))} fullWidth>
            {categories.map(c => <MenuItem key={c.id} value={c.id}>{c.name}</MenuItem>)}
          </TextField>
          <TextField label="Amount (₹)" type="number" value={form.amount} onChange={e => setForm(f => ({ ...f, amount: e.target.value }))} fullWidth />
          <TextField select label="Period" value={form.period} onChange={e => setForm(f => ({ ...f, period: e.target.value }))} fullWidth>
            <MenuItem value="weekly">Weekly</MenuItem>
            <MenuItem value="monthly">Monthly</MenuItem>
            <MenuItem value="yearly">Yearly</MenuItem>
          </TextField>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpen(false)}>Cancel</Button>
          <Button variant="contained" onClick={handleSubmit} disabled={!form.amount || !form.category_id}>Save</Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}
