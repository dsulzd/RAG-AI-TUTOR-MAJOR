import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:5000/api';

// Create axios instance with default config
const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add auth token to requests
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('authToken');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Handle response errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error && error.response && error.response.status === 401) {
      // Token expired or invalid
      localStorage.removeItem('authToken');
      localStorage.removeItem('user');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// Auth API
export const authAPI = {
  register: (username, email, password) =>
    api.post('/auth/register', { username, email, password }),
  
  login: (email, password) =>
    api.post('/auth/login', { email, password }),
  
  logout: () =>
    api.post('/auth/logout'),
  
  verify: () =>
    api.get('/auth/verify'),
};

// Documents API
export const documentsAPI = {
  upload: (formData) =>
    api.post('/documents/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),
  
  list: () =>
    api.get('/documents'),
  
  delete: (documentId) =>
    api.delete(`/documents/${documentId}`),
  
  get: (documentId) =>
    api.get(`/documents/${documentId}`),
};

// Chat API
export const chatAPI = {
  query: (question, conversationId) =>
    api.post('/chat/query', { question, conversation_id: conversationId }),
  
  assessmentResponse: (messageId, studentAnswer, assessmentData) =>
    api.post('/chat/assessment-response', {
      message_id: messageId,
      student_answer: studentAnswer,
      assessment_data: assessmentData,
    }),
  
  regenerate: (question, conversationId) =>
    api.post('/chat/regenerate', { question, conversation_id: conversationId }),
};

// Conversations API
export const conversationsAPI = {
  list: (limit = 50, offset = 0) =>
    api.get(`/conversations?limit=${limit}&offset=${offset}`),
  
  get: (conversationId) =>
    api.get(`/conversations/${conversationId}/messages`),
  
  create: (title) =>
    api.post('/conversations', { title }),
  
  delete: (conversationId) =>
    api.delete(`/conversations/${conversationId}`),
  
  update: (conversationId, title) =>
    api.put(`/conversations/${conversationId}`, { title }),
};

// User API
export const userAPI = {
  getPreferences: () =>
    api.get('/user/preferences'),
  
  updatePreferences: (preferences) =>
    api.put('/user/preferences', preferences),
  
  getProfile: () =>
    api.get('/user/profile'),
};

export default api;
