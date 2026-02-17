import axios, { AxiosInstance, AxiosError } from 'axios';
import {
  Thread,
  Message,
  Agent,
  AgentRun,
  SearchResponse,
  CreateThreadRequest,
  CreateMessageRequest,
  InvokeAgentRequest,
  InvokeAgentResponse,
  AuthTokens,
  User,
  ThreadMember,
} from '@/types';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

class ApiClient {
  private client: AxiosInstance;
  private accessToken: string | null = null;

  constructor() {
    this.client = axios.create({
      baseURL: `${API_URL}/api/v1`,
      headers: {
        'Content-Type': 'application/json',
      },
    });

    // Request interceptor to add auth token
    this.client.interceptors.request.use((config) => {
      if (this.accessToken) {
        config.headers.Authorization = `Bearer ${this.accessToken}`;
      }
      return config;
    });

    // Response interceptor for error handling
    this.client.interceptors.response.use(
      (response) => response,
      (error: AxiosError) => {
        if (error.response?.status === 401) {
          this.accessToken = null;
          // Optionally redirect to login
          if (typeof window !== 'undefined') {
            localStorage.removeItem('access_token');
          }
        }
        return Promise.reject(error);
      }
    );

    // Load token from localStorage
    if (typeof window !== 'undefined') {
      this.accessToken = localStorage.getItem('access_token');
    }
  }

  setAccessToken(token: string | null) {
    this.accessToken = token;
    if (typeof window !== 'undefined') {
      if (token) {
        localStorage.setItem('access_token', token);
      } else {
        localStorage.removeItem('access_token');
      }
    }
  }

  // ============ Auth ============
  async login(email: string, password: string): Promise<AuthTokens> {
    const formData = new URLSearchParams();
    formData.append('username', email);
    formData.append('password', password);

    const { data } = await this.client.post<AuthTokens>('/auth/token', formData, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    });
    this.setAccessToken(data.access_token);
    return data;
  }

  async register(email: string, password: string, displayName: string): Promise<User> {
    const { data } = await this.client.post<User>('/auth/register', {
      email,
      password,
      display_name: displayName,
    });
    return data;
  }

  async getCurrentUser(): Promise<User> {
    const { data } = await this.client.get<User>('/auth/me');
    return data;
  }

  logout() {
    this.setAccessToken(null);
  }

  // ============ Threads ============
  async getThreads(limit = 20, offset = 0): Promise<Thread[]> {
    const { data } = await this.client.get<Thread[]>('/threads', {
      params: { limit, offset },
    });
    return data;
  }

  async getThread(threadId: string): Promise<Thread> {
    const { data } = await this.client.get<Thread>(`/threads/${threadId}`);
    return data;
  }

  async createThread(request: CreateThreadRequest): Promise<Thread> {
    const { data } = await this.client.post<Thread>('/threads', request);
    return data;
  }

  async updateThread(threadId: string, updates: Partial<Thread>): Promise<Thread> {
    const { data } = await this.client.patch<Thread>(`/threads/${threadId}`, updates);
    return data;
  }

  async deleteThread(threadId: string): Promise<void> {
    await this.client.delete(`/threads/${threadId}`);
  }

  // ============ Thread Members ============
  async getThreadMembers(threadId: string): Promise<ThreadMember[]> {
    const { data } = await this.client.get<ThreadMember[]>(`/threads/${threadId}/members`);
    return data;
  }

  async addThreadMember(threadId: string, userId: string, role: string): Promise<ThreadMember> {
    const { data } = await this.client.post<ThreadMember>(`/threads/${threadId}/members`, {
      user_id: userId,
      role,
    });
    return data;
  }

  async removeThreadMember(threadId: string, userId: string): Promise<void> {
    await this.client.delete(`/threads/${threadId}/members/${userId}`);
  }

  // ============ Messages ============
  async getMessages(threadId: string, limit = 50, before?: string): Promise<Message[]> {
    const { data } = await this.client.get<Message[]>(`/threads/${threadId}/messages`, {
      params: { limit, before },
    });
    return data;
  }

  async getMessage(threadId: string, messageId: string): Promise<Message> {
    const { data } = await this.client.get<Message>(
      `/threads/${threadId}/messages/${messageId}`
    );
    return data;
  }

  async createMessage(threadId: string, request: CreateMessageRequest): Promise<Message> {
    const { data } = await this.client.post<Message>(
      `/threads/${threadId}/messages`,
      request
    );
    return data;
  }

  async updateMessage(threadId: string, messageId: string, content: string): Promise<Message> {
    const { data } = await this.client.patch<Message>(
      `/threads/${threadId}/messages/${messageId}`,
      { content }
    );
    return data;
  }

  async deleteMessage(threadId: string, messageId: string): Promise<void> {
    await this.client.delete(`/threads/${threadId}/messages/${messageId}`);
  }

  // ============ Search ============
  async search(
    query: string,
    type: 'keyword' | 'semantic' | 'hybrid' = 'hybrid',
    threadId?: string,
    limit = 20
  ): Promise<SearchResponse> {
    const { data } = await this.client.get<SearchResponse>('/search', {
      params: { q: query, type, thread_id: threadId, limit },
    });
    return data;
  }

  // ============ Agents ============
  async getAgents(): Promise<Agent[]> {
    const { data } = await this.client.get<Agent[]>('/agents');
    return data;
  }

  async getAgent(agentName: string): Promise<Agent> {
    const { data } = await this.client.get<Agent>(`/agents/${agentName}`);
    return data;
  }

  async invokeAgent(threadId: string, request: InvokeAgentRequest): Promise<InvokeAgentResponse> {
    const { data } = await this.client.post<InvokeAgentResponse>(
      `/threads/${threadId}/agents/invoke`,
      request
    );
    return data;
  }

  async invokeAgentStream(
    threadId: string,
    request: InvokeAgentRequest,
    onChunk: (chunk: string) => void,
    onDone: () => void,
    onError: (error: Error) => void
  ): Promise<void> {
    try {
      const response = await fetch(`${API_URL}/api/v1/threads/${threadId}/agents/invoke`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'text/event-stream',
          ...(this.accessToken ? { Authorization: `Bearer ${this.accessToken}` } : {}),
        },
        body: JSON.stringify({ ...request, stream: true }),
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const reader = response.body?.getReader();
      if (!reader) {
        throw new Error('No reader available');
      }

      const decoder = new TextDecoder();
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const text = decoder.decode(value);
        const lines = text.split('\n');

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.slice(6));
              if (data.type === 'chunk') {
                onChunk(data.content);
              } else if (data.type === 'done') {
                onDone();
              }
            } catch {
              // Ignore parsing errors for partial data
            }
          }
        }
      }
      onDone();
    } catch (error) {
      onError(error instanceof Error ? error : new Error('Unknown error'));
    }
  }

  async getAgentRuns(threadId: string): Promise<AgentRun[]> {
    const { data } = await this.client.get<AgentRun[]>(`/threads/${threadId}/agents/runs`);
    return data;
  }

  // ============ Health ============
  async getHealth(): Promise<{ status: string }> {
    const { data } = await this.client.get('/health');
    return data;
  }
}

export const api = new ApiClient();
export default api;
