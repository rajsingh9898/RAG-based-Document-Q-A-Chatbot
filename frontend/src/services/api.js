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

  streamMessage: async ({
    message,
    conversationId = null,
    documentIds = null,
    onContent,
    onSources,
    onFollowUps,
    onDone,
    signal,
  }) => {
    const token = localStorage.getItem('firebaseToken')
    const response = await fetch(`${API_URL}/api/chat/stream`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify({
        message,
        conversation_id: conversationId,
        document_ids: documentIds,
      }),
      signal,
    })

    if (!response.ok || !response.body) {
      const details = await response.text().catch(() => '')
      throw new Error(details || `Streaming failed with status ${response.status}`)
    }

    const reader = response.body.getReader()
    const decoder = new TextDecoder('utf-8')
    let buffer = ''

    const processEvent = (rawEvent) => {
      const lines = rawEvent.split('\n')
      const dataLine = lines.find((line) => line.startsWith('data: '))
      if (!dataLine) return

      const payload = dataLine.slice(6)
      if (!payload) return

      const parsed = JSON.parse(payload)
      if (parsed.type === 'content' && typeof onContent === 'function') {
        onContent(parsed.content || '')
      }
      if (parsed.type === 'sources' && typeof onSources === 'function') {
        onSources(Array.isArray(parsed.sources) ? parsed.sources : [])
      }
      if (parsed.type === 'follow_up_suggestions' && typeof onFollowUps === 'function') {
        onFollowUps(Array.isArray(parsed.suggestions) ? parsed.suggestions : [])
      }
      if (parsed.type === 'error') {
        throw new Error(parsed.error || 'Unknown streaming error')
      }
      if (parsed.type === 'done' && typeof onDone === 'function') {
        onDone(parsed)
      }
    }

    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      buffer += decoder.decode(value, { stream: true })
      const events = buffer.split('\n\n')
      buffer = events.pop() || ''
      for (const event of events) {
        processEvent(event)
      }
    }

    if (buffer.trim()) {
      processEvent(buffer)
    }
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
