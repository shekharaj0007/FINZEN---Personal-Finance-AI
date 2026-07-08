import React, { useEffect, useState } from 'react';
import { Routes, Route } from 'react-router-dom';
import Layout from './components/Layout';
import Dashboard from './pages/Dashboard';
import Expenses from './pages/Expenses';
import Budgets from './pages/Budgets';
import AIAdvisor from './pages/AIAdvisor';
import Investments from './pages/Investments';
import { seedDemo } from './api';
import { Box, Button, Snackbar, Alert } from '@mui/material';

export default function App() {
  const [showSeed, setShowSeed] = useState(false);
  const [snack, setSnack] = useState('');

  useEffect(() => {
    fetch('http://localhost:5000/analytics/summary')
      .then(r => r.json())
      .then(d => { if (d.total_income === 0 && d.total_expenses === 0) setShowSeed(true); })
      .catch(() => {});
  }, []);

  const handleSeed = async () => {
    try {
      await seedDemo();
      setSnack('Demo data loaded! Refresh to see AI insights.');
      setShowSeed(false);
      setTimeout(() => window.location.reload(), 1500);
    } catch {
      setSnack('Could not load demo data.');
    }
  };

  return (
    <Layout>
      {showSeed && (
        <Box sx={{ mb: 2, p: 2, bgcolor: 'primary.dark', borderRadius: 2, display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 1 }}>
          <Box sx={{ color: '#fff', fontWeight: 500 }}>No data yet — load demo data to explore the AI Advisor</Box>
          <Button variant="contained" color="secondary" onClick={handleSeed}>Load Demo Data</Button>
        </Box>
      )}
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/expenses" element={<Expenses />} />
        <Route path="/budgets" element={<Budgets />} />
        <Route path="/advisor" element={<AIAdvisor />} />
        <Route path="/investments" element={<Investments />} />
      </Routes>
      <Snackbar open={!!snack} autoHideDuration={4000} onClose={() => setSnack('')}>
        <Alert severity="success">{snack}</Alert>
      </Snackbar>
    </Layout>
  );
}
