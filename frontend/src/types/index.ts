export interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
}

export interface Session {
  id: string;
  title: string;
  timestamp: string;
  messages: Message[];
}

export interface QueryRequest {
  query: string;
  session_id?: string;
  temperature?: number;
  system_prompt?: string;
}
