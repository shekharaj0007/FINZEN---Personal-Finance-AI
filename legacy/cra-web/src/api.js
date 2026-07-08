import axios from 'axios';

const API = axios.create({ baseURL: 'http://localhost:5000' });

export const getSummary = () => API.get('/analytics/summary');
export const getTrends = () => API.get('/analytics/trends');
export const getCategoryBreakdown = () => API.get('/analytics/category-breakdown');
export const getTransactions = () => API.get('/transactions');
export const addTransaction = (data) => API.post('/transactions', data);
export const deleteTransaction = (id) => API.delete(`/transactions/${id}`);
export const getCategories = () => API.get('/categories');
export const addCategory = (data) => API.post('/categories', data);
export const getBudgets = () => API.get('/budgets');
export const addBudget = (data) => API.post('/budgets', data);
export const deleteBudget = (id) => API.delete(`/budgets/${id}`);
export const getInvestments = () => API.get('/investments');
export const addInvestment = (data) => API.post('/investments', data);
export const deleteInvestment = (id) => API.delete(`/investments/${id}`);
export const getAdvisor = () => API.get('/ai/advisor');
export const getForecastExpenses = () => API.get('/ai/forecast-expenses');
export const getForecastBalance = () => API.get('/ai/forecast-balance');
export const getInvestmentInsights = () => API.get('/ai/investment-insights');
export const getBudgetSuggestions = () => API.get('/ai/budget-suggestion');
export const aiChat = (message) => API.post('/ai/chat', { message });
export const aiCategorize = (description) => API.post('/ai/categorize', { description });
export const seedDemo = () => API.post('/seed/demo');

export default API;
