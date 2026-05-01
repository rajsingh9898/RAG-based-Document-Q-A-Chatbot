import axios from 'axios'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

const api = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json'
  }
})

// Add token to requests
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('firebaseToken')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

export const authAPI = {
  verifyToken: async (token) => {
    const response = await api.post('/api/auth/verify', { token })
    return response.data
  }
}

export const documentsAPI = {
  uploadDocument: async (file) => {
    const formData = new FormData()
    formData.append('file', file)
    const response = await api.post('/api/documents/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    })
    return response.data
  },

  getDocuments: async () => {
    const response = await api.get('/api/documents')
    return response.data
  },

  deleteDocument: async (documentId) => {
    const response = await api.delete(`/api/documents/${documentId}`)
    return response.data
  }
}

export const chatAPI = {
  sendMessage: async (message, conversationId = null, documentIds = null) => {
    const response = await api.post('/api/chat', {
      message,
      conversation_id: conversationId,
      document_ids: documentIds
    })
    return response.data
  },

  getHistory: async (conversationId) => {
    const response = await api.get(`/api/chat/history/${conversationId}`)
    return response.data
  }
}

export const feedbackAPI = {
  submitFeedback: async (messageId, feedbackType, comment = null) => {
    const response = await api.post('/api/feedback', {
      message_id: messageId,
      feedback_type: feedbackType,
      comment
    })
    return response.data
  }
}

export default api
