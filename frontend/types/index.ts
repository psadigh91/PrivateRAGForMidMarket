// User types
export interface User {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  role: 'admin' | 'user';
  is_active: boolean;
  is_verified: boolean;
  mfa_enabled: boolean;
  created_at: string;
  updated_at: string;
}

export interface UserCreate {
  email: string;
  password: string;
  first_name: string;
  last_name: string;
}

export interface UserLogin {
  email: string;
  password: string;
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

// Workspace types
export interface Workspace {
  id: string;
  name: string;
  description?: string;
  owner_id: string;
  storage_used_bytes: number;
  storage_quota_gb: number;
  query_count_today: number;
  query_quota_per_day: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface WorkspaceCreate {
  name: string;
  description?: string;
  storage_quota_gb?: number;
  query_quota_per_day?: number;
}

export interface WorkspaceMember {
  id: string;
  workspace_id: string;
  user_id: string;
  role: 'admin' | 'editor' | 'viewer';
  invited_by: string;
  joined_at: string;
}

// Document types
export interface Document {
  id: string;
  workspace_id: string;
  filename: string;
  original_filename: string;
  mime_type: string;
  size_bytes: number;
  s3_key: string;
  processing_status: 'pending' | 'processing' | 'completed' | 'failed';
  error_message?: string;
  chunk_count: number;
  uploaded_by: string;
  deleted_at?: string;
  created_at: string;
  updated_at: string;
}

export interface DocumentCreate {
  workspace_id: string;
  filename: string;
  mime_type: string;
  size_bytes: number;
}

export interface DocumentUploadResponse {
  document_id: string;
  upload_url: string;
  expires_at: string;
}

// Conversation types
export interface Conversation {
  id: string;
  workspace_id: string;
  user_id: string;
  title?: string;
  message_count: number;
  created_at: string;
  updated_at: string;
}

export interface Message {
  id: string;
  conversation_id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  sources?: MessageSource[];
  metadata?: Record<string, any>;
  created_at: string;
}

export interface MessageSource {
  document_id: string;
  document_name: string;
  chunk_id: string;
  score: number;
  content: string;
  page_number?: number;
}

export interface QueryRequest {
  query: string;
  workspace_id: string;
  conversation_id?: string;
  stream?: boolean;
  top_k?: number;
  include_sources?: boolean;
}

export interface QueryResponse {
  answer: string;
  sources: MessageSource[];
  conversation_id: string;
  message_id: string;
  processing_time_ms: number;
}

// API Error types
export interface APIError {
  detail: string;
  status_code: number;
}
