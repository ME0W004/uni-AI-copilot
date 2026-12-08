export type QualityTier = 'verified' | 'native' | 'ocr_auto';

export interface Citation {
  chunk_id?: string;
  extraction_method?: string;
  document_id: string;
  document_title: string;
  source_url?: string | null;
  page_number?: number | null;
  section_heading?: string | null;
  relevant_excerpt: string;
  document_version?: string | null;
  quality_tier?: QualityTier;
  relevance_score?: number | null;
}

export interface ChatTurn {
  role: 'user' | 'assistant';
  content: string;
}

export interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  citations?: Citation[];
  abstention?: boolean;
  isError?: boolean;
  status?: string;
  requestId?: string;
  modelUsed?: string | null;
  degradedReason?: string | null;
  feedback?: 'helpful' | 'not_helpful' | null;
  timestamp: string;
  isStreaming?: boolean;
}

export interface ConversationSession {
  id: string;
  title: string;
  createdAt: string;
  messages: Message[];
}

export interface QueryRequestPayload {
  query: string;
  history?: ChatTurn[];
  category_filter?: string | null;
  top_k?: number;
  mode?: 'generate' | 'evidence';
}

export interface QueryResponsePayload {
  request_id?: string;
  status?: string;
  query: string;
  normalized_query: string;
  effective_query?: string;
  answer: string;
  citations: Citation[];
  abstention: boolean;
  confidence: number | null;
  model_used?: string | null;
  degraded_reason?: string | null;
}

export interface DocumentLibraryItem {
  document_id: string;
  source_id: string;
  title: string;
  category: string;
  source_type: string;
  source_url: string;
  version: string | null;
  page_count: number;
  chunk_count: number;
  quality_tier: string;
  indexed_at: string;
}

export interface DocumentLibraryResponse {
  total: number;
  filtered_count: number;
  categories: Record<string, number>;
  documents: DocumentLibraryItem[];
}
