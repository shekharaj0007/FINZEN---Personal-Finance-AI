export const formatCurrency = (amount) =>
  new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(amount || 0);

export const formatDate = (dateStr) =>
  new Date(dateStr).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });

export const trendColor = (trend) => {
  if (trend === 'increasing') return '#ef4444';
  if (trend === 'decreasing') return '#10b981';
  return '#94a3b8';
};

export const trendIcon = (trend) => {
  if (trend === 'increasing') return '↑';
  if (trend === 'decreasing') return '↓';
  return '→';
};
