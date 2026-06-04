import http from '@/api/scheduling'
import { getCsrfToken } from '@/utils/schedulingAppPaths'

export function fetchRagStats() {
  return http.get('/scheduling/api/rag/stats/')
}

export function fetchRagEntries(params = {}) {
  return http.get('/scheduling/api/rag/list/', { params })
}

export function searchRag(payload) {
  return http.post('/scheduling/api/rag/search/', payload)
}

export function addRagEntry(payload) {
  return http.post('/scheduling/api/rag/add/', payload)
}

export function fetchChatSessions() {
  return http.get('/scheduling/api/chat/sessions/')
}

export function fetchChatSession(sessionId) {
  return http.get(`/scheduling/api/chat/sessions/${encodeURIComponent(sessionId)}/`)
}

export function createChatSession(payload) {
  return http.post('/scheduling/api/chat/sessions/', payload)
}

export function deleteChatSession(sessionId) {
  return http.delete(`/scheduling/api/chat/sessions/${encodeURIComponent(sessionId)}/`)
}

export function sendChatMessage(payload, config = {}) {
  return http.post('/scheduling/api/chat/', payload, config)
}

export function sendChatAction(payload) {
  return http.post('/scheduling/api/chat/action/', payload)
}

export function streamChat(payload) {
  return fetch('/scheduling/api/chat/stream/', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-CSRFToken': getCsrfToken(),
    },
    body: JSON.stringify(payload),
  })
}

