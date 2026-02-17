// API Types for Shared Thread Platform

export interface User {
  id: string;
  email: string;
  display_name: string;
  avatar_url?: string;
  is_active: boolean;
  is_agent: boolean;
  agent_type?: string;
  created_at: string;
}

export interface Thread {
  id: string;
  title: string;
  description?: string;
  created_by: string;
  is_active: boolean;
  is_public: boolean;
  settings: ThreadSettings;
  created_at: string;
  updated_at: string;
  member_count?: number;
  message_count?: number;
  members?: ThreadMember[];
}

export interface ThreadSettings {
  allow_agent_invocation?: boolean;
  default_agent?: string;
}

export interface ThreadMember {
  user_id: string;
  display_name: string;
  avatar_url?: string;
  role: 'owner' | 'admin' | 'member' | 'viewer';
  joined_at: string;
  last_read_at?: string;
}

export interface Message {
  id: string;
  thread_id: string;
  sender_id: string;
  sender_type: 'human' | 'agent' | 'system';
  sender_name?: string;
  sender_avatar?: string;
  content: string;
  message_type: 'text' | 'code' | 'image' | 'file' | 'system';
  parent_id?: string;
  is_edited: boolean;
  is_deleted: boolean;
  visibility: 'public' | 'private' | 'agents_only';
  created_at: string;
  updated_at: string;
  artifacts?: Artifact[];
}

export interface Artifact {
  id: string;
  message_id: string;
  thread_id: string;
  artifact_type: string;
  title?: string;
  content: string;
  language?: string;
  version: number;
  created_at: string;
}

export interface Agent {
  name: string;
  display_name: string;
  description: string;
  capabilities: string[];
  icon?: string;
}

export interface AgentRun {
  id: string;
  thread_id: string;
  message_id?: string;
  agent_type: string;
  status: 'pending' | 'running' | 'completed' | 'failed';
  input_tokens?: number;
  output_tokens?: number;
  started_at?: string;
  completed_at?: string;
  error?: string;
}

export interface SearchResult {
  message_id: string;
  thread_id: string;
  thread_title: string;
  content: string;
  snippet: string;
  score: number;
  created_at: string;
}

export interface SearchResponse {
  results: SearchResult[];
  total: number;
  query: string;
}

// Request/Response types
export interface CreateThreadRequest {
  title: string;
  description?: string;
  is_public?: boolean;
  settings?: ThreadSettings;
}

export interface CreateMessageRequest {
  content: string;
  message_type?: string;
  parent_id?: string;
}

export interface InvokeAgentRequest {
  message: string;
  agent?: string;
  stream?: boolean;
  context?: {
    include_history?: boolean;
    max_history?: number;
  };
}

export interface InvokeAgentResponse {
  response: string;
  agent: string;
  run_id: string;
  tokens_used: {
    input: number;
    output: number;
  };
  artifacts?: Artifact[];
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

// WebSocket event types
export type WSEventType =
  | 'new_message'
  | 'message_updated'
  | 'message_deleted'
  | 'member_joined'
  | 'member_left'
  | 'user_typing'
  | 'agent_started'
  | 'agent_chunk'
  | 'agent_completed'
  | 'pong';

export interface WSEvent {
  type: WSEventType;
  [key: string]: any;
}
