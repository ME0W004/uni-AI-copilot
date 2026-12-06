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
  confidence_score?: number | null;
}

export interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  displayedContent?: string;
  citations?: Citation[];
  abstention?: boolean;
  confidence?: number | null;
  isError?: boolean;
  status?: string;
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
  category_filter?: string | null;
  top_k?: number;
  mode?: 'evidence' | 'generate';
  external_processing_consent?: boolean;
  prepared_example?: boolean;
}

export interface QueryResponsePayload {
  status?: string;
  query: string;
  normalized_query: string;
  answer: string;
  citations: Citation[];
  abstention: boolean;
  confidence: number | null;
}
