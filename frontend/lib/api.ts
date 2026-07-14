import axios, { AxiosInstance } from 'axios'

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

class APIClient {
  private client: AxiosInstance

  constructor() {
    this.client = axios.create({
      baseURL: `${API_URL}/api/v1`,
      headers: {
        'Content-Type': 'application/json',
      },
    })

    // Add auth token to requests
    this.client.interceptors.request.use((config) => {
      const token = localStorage.getItem('access_token')
      if (token) {
        config.headers.Authorization = `Bearer ${token}`
      }
      return config
    })

    // Handle token refresh on 401
    this.client.interceptors.response.use(
      (response) => response,
      async (error) => {
        const originalRequest = error.config

        if (error.response?.status === 401 && !originalRequest._retry) {
          originalRequest._retry = true

          try {
            const refreshToken = localStorage.getItem('refresh_token')
            if (refreshToken) {
              const { data } = await axios.post(
                `${API_URL}/api/v1/auth/refresh`,
                { refresh_token: refreshToken }
              )

              localStorage.setItem('access_token', data.access_token)
              localStorage.setItem('refresh_token', data.refresh_token)

              originalRequest.headers.Authorization = `Bearer ${data.access_token}`
              return this.client(originalRequest)
            }
          } catch (refreshError) {
            // Refresh failed, redirect to login
            localStorage.removeItem('access_token')
            localStorage.removeItem('refresh_token')
            window.location.href = '/login'
            return Promise.reject(refreshError)
          }
        }

        return Promise.reject(error)
      }
    )
  }

  // Auth
  async register(data: {
    email: string
    password: string
    first_name: string
    last_name: string
  }) {
    return this.client.post('/auth/register', data)
  }

  async login(email: string, password: string) {
    const { data } = await this.client.post('/auth/login', { email, password })
    localStorage.setItem('access_token', data.access_token)
    localStorage.setItem('refresh_token', data.refresh_token)
    return data
  }

  async logout() {
    await this.client.post('/auth/logout')
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
  }

  // Users
  async getCurrentUser() {
    return this.client.get('/users/me')
  }

  async updateCurrentUser(data: any) {
    return this.client.put('/users/me', data)
  }

  // Workspaces
  async getWorkspaces() {
    return this.client.get('/workspaces')
  }

  async createWorkspace(data: {
    name: string
    description?: string
    storage_quota_gb?: number
  }) {
    return this.client.post('/workspaces', data)
  }

  async getWorkspace(id: string) {
    return this.client.get(`/workspaces/${id}`)
  }

  async updateWorkspace(id: string, data: any) {
    return this.client.put(`/workspaces/${id}`, data)
  }

  async deleteWorkspace(id: string) {
    return this.client.delete(`/workspaces/${id}`)
  }

  // Documents
  async getDocuments(workspaceId: string, page = 1, pageSize = 50) {
    return this.client.get('/documents', {
      params: { workspace_id: workspaceId, page, page_size: pageSize },
    })
  }

  async getDocument(id: string) {
    return this.client.get(`/documents/${id}`)
  }

  async deleteDocument(id: string) {
    return this.client.delete(`/documents/${id}`)
  }

  // Query
  async query(data: {
    query: string
    workspace_id: string
    conversation_id?: string
    stream?: boolean
    top_k?: number
  }) {
    return this.client.post('/query', data)
  }

  async getConversations(workspaceId: string) {
    return this.client.get('/query/conversations', {
      params: { workspace_id: workspaceId },
    })
  }

  async getConversation(id: string) {
    return this.client.get(`/query/conversations/${id}`)
  }

  async deleteConversation(id: string) {
    return this.client.delete(`/query/conversations/${id}`)
  }
}

export const api = new APIClient()
