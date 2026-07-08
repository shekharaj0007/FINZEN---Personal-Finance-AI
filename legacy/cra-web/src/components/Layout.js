import React, { useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import {
  Box, Drawer, List, ListItemButton, ListItemIcon, ListItemText,
  AppBar, Toolbar, Typography, IconButton, useMediaQuery, useTheme,
} from '@mui/material';
import DashboardIcon from '@mui/icons-material/Dashboard';
import ReceiptIcon from '@mui/icons-material/Receipt';
import AccountBalanceWalletIcon from '@mui/icons-material/AccountBalanceWallet';
import PsychologyIcon from '@mui/icons-material/Psychology';
import TrendingUpIcon from '@mui/icons-material/TrendingUp';
import MenuIcon from '@mui/icons-material/Menu';

const NAV = [
  { path: '/', label: 'Dashboard', icon: <DashboardIcon /> },
  { path: '/expenses', label: 'Expenses', icon: <ReceiptIcon /> },
  { path: '/budgets', label: 'Budgets', icon: <AccountBalanceWalletIcon /> },
  { path: '/advisor', label: 'AI Advisor', icon: <PsychologyIcon /> },
  { path: '/investments', label: 'Investments', icon: <TrendingUpIcon /> },
];

const DRAWER_WIDTH = 240;

export default function Layout({ children }) {
  const navigate = useNavigate();
  const location = useLocation();
  const theme = useTheme();
  const mobile = useMediaQuery(theme.breakpoints.down('md'));
  const [open, setOpen] = useState(false);

  const drawer = (
    <Box sx={{ pt: 2 }}>
      <Box sx={{ px: 2.5, pb: 3 }}>
        <Typography variant="h5" sx={{ fontWeight: 800, background: 'linear-gradient(135deg, #6366f1, #10b981)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent' }}>
          FinZen
        </Typography>
        <Typography variant="caption" color="text.secondary">Personal Finance AI</Typography>
      </Box>
      <List>
        {NAV.map(({ path, label, icon }) => (
          <ListItemButton
            key={path}
            selected={location.pathname === path}
            onClick={() => { navigate(path); if (mobile) setOpen(false); }}
            sx={{
              mx: 1, borderRadius: 2, mb: 0.5,
              '&.Mui-selected': { bgcolor: 'primary.main', '&:hover': { bgcolor: 'primary.dark' } },
            }}
          >
            <ListItemIcon sx={{ color: location.pathname === path ? '#fff' : 'text.secondary', minWidth: 40 }}>{icon}</ListItemIcon>
            <ListItemText primary={label} primaryTypographyProps={{ fontWeight: location.pathname === path ? 600 : 400 }} />
          </ListItemButton>
        ))}
      </List>
    </Box>
  );

  return (
    <Box sx={{ display: 'flex', minHeight: '100vh' }}>
      {mobile ? (
        <>
          <AppBar position="fixed" sx={{ bgcolor: 'background.paper', borderBottom: '1px solid rgba(148,163,184,0.1)' }}>
            <Toolbar>
              <IconButton edge="start" onClick={() => setOpen(true)} sx={{ color: 'text.primary' }}>
                <MenuIcon />
              </IconButton>
              <Typography variant="h6" sx={{ fontWeight: 700, ml: 1 }}>FinZen</Typography>
            </Toolbar>
          </AppBar>
          <Drawer open={open} onClose={() => setOpen(false)}>{drawer}</Drawer>
        </>
      ) : (
        <Drawer variant="permanent" sx={{ width: DRAWER_WIDTH, '& .MuiDrawer-paper': { width: DRAWER_WIDTH, bgcolor: 'background.default', borderRight: '1px solid rgba(148,163,184,0.1)' } }}>
          {drawer}
        </Drawer>
      )}
      <Box component="main" sx={{ flexGrow: 1, p: { xs: 2, md: 3 }, mt: mobile ? 7 : 0, maxWidth: '100%', overflow: 'hidden' }}>
        {children}
      </Box>
    </Box>
  );
}
