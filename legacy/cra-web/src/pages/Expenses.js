import React, { useEffect, useState } from 'react';
import {
  Box, Typography, Card, Table, TableBody, TableCell, TableHead, TableRow,
  Button, Dialog, DialogTitle, DialogContent, DialogActions, TextField,
  MenuItem, Chip, IconButton, LinearProgress, Alert,
} from '@mui/material';
import AddIcon from '@mui/icons-material/Add';
import DeleteIcon from '@mui/icons-material/Delete';
import AutoAwesomeIcon from '@mui/icons-material/AutoAwesome';
import { getTransactions, getCategories, addTransaction, deleteTransaction, aiCategorize } from '../api';
import { formatCurrency, formatDate } from '../utils/format';

export default function Expenses() {
  const [txs, setTxs] = useState([]);
  const [categories, setCategories] = useState([]);
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ amount: '', type: 'expense', category_id: '', description: '', date: new Date().toISOString().slice(0, 10) });
  const [aiSuggestion, setAiSuggestion] = useState(null);
  const [loading, setLoading] = useState(true);

  const load = () => {
    Promise.all([getTransactions(), getCategories()])
      .then(([t, c]) => { setTxs(t.data); setCategories(c.data); setLoading(false); })
      .catch(() => setLoading(false));
  };

  useEffect(load, []);

  const handleDescChange = async (desc) => {
    setForm(f => ({ ...f, description: desc }));
    if (desc.length > 3) {
      try {
        const res = await aiCategorize(desc);
        setAiSuggestion(res.data);
        if (res.data.category_id) setForm(f => ({ ...f, category_id: res.data.category_id }));
      } catch { setAiSuggestion(null); }
    }
  };

  const handleSubmit = async () => {
    await addTransaction({ ...form, amount: parseFloat(form.amount), category_id: parseInt(form.category_id) });
    setOpen(false);
    setForm({ amount: '', type: 'expense', category_id: '', description: '', date: new Date().toISOString().slice(0, 10) });
    setAiSuggestion(null);
    load();
  };

  const handleDelete = async (id) => { await deleteTransaction(id); load(); };

  if (loading) return <LinearProgress />;

  return (
    <Box>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
        <Box>
          <Typography variant="h4">Expense Tracking</Typography>
          <Typography color="text.secondary">Track income & expenses with AI auto-categorization</Typography>
        </Box>
        <Button variant="contained" startIcon={<AddIcon />} onClick={() => setOpen(true)}>Add Transaction</Button>
      </Box>

      <Card>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell>Date</TableCell>
              <TableCell>Description</TableCell>
              <TableCell>Category</TableCell>
              <TableCell>Type</TableCell>
              <TableCell align="right">Amount</TableCell>
              <TableCell />
            </TableRow>
          </TableHead>
          <TableBody>
            {txs.map(t => (
              <TableRow key={t.id} hover>
                <TableCell>{formatDate(t.date)}</TableCell>
                <TableCell>{t.description || '—'}</TableCell>
                <TableCell><Chip label={t.category} size="small" sx={{ bgcolor: t.category_color + '33', color: t.category_color }} /></TableCell>
                <TableCell><Chip label={t.type} size="small" color={t.type === 'income' ? 'success' : 'error'} variant="outlined" /></TableCell>
                <TableCell align="right" sx={{ fontWeight: 600, color: t.type === 'income' ? 'success.main' : 'error.main' }}>
                  {t.type === 'income' ? '+' : '-'}{formatCurrency(t.amount)}
                </TableCell>
                <TableCell><IconButton size="small" onClick={() => handleDelete(t.id)}><DeleteIcon fontSize="small" /></IconButton></TableCell>
              </TableRow>
            ))}
            {txs.length === 0 && (
              <TableRow><TableCell colSpan={6} align="center" sx={{ py: 4, color: 'text.secondary' }}>No transactions yet</TableCell></TableRow>
            )}
          </TableBody>
        </Table>
      </Card>

      <Dialog open={open} onClose={() => setOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Add Transaction</DialogTitle>
        <DialogContent sx={{ display: 'flex', flexDirection: 'column', gap: 2, pt: '16px !important' }}>
          <TextField label="Description" value={form.description} onChange={e => handleDescChange(e.target.value)} fullWidth placeholder="e.g. Swiggy order, Uber ride..." />
          {aiSuggestion && (
            <Alert icon={<AutoAwesomeIcon />} severity="info">
              AI suggests: <strong>{aiSuggestion.category}</strong> ({Math.round(aiSuggestion.confidence * 100)}% confidence)
            </Alert>
          )}
          <TextField label="Amount (₹)" type="number" value={form.amount} onChange={e => setForm(f => ({ ...f, amount: e.target.value }))} fullWidth />
          <TextField select label="Type" value={form.type} onChange={e => setForm(f => ({ ...f, type: e.target.value }))} fullWidth>
            <MenuItem value="expense">Expense</MenuItem>
            <MenuItem value="income">Income</MenuItem>
          </TextField>
          <TextField select label="Category" value={form.category_id} onChange={e => setForm(f => ({ ...f, category_id: e.target.value }))} fullWidth>
            {categories.map(c => <MenuItem key={c.id} value={c.id}>{c.name}</MenuItem>)}
          </TextField>
          <TextField label="Date" type="date" value={form.date} onChange={e => setForm(f => ({ ...f, date: e.target.value }))} fullWidth InputLabelProps={{ shrink: true }} />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpen(false)}>Cancel</Button>
          <Button variant="contained" onClick={handleSubmit} disabled={!form.amount || !form.category_id}>Save</Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}
