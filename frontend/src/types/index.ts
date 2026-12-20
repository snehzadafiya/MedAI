export type User = {
  id: string;
  full_name: string;
  email: string;
  role: "user" | "admin";
  active: boolean;
  preferred_language: string;
  created_at: string;
};
export type Conversation = { id: string; title: string; updated_at: string };
export type Ref = {
  index: number;
  page: number | null;
  title: string;
  url?: string;
  excerpt: string;
  score: number | null;
  credit?: string;
};
export type Message = {
  id: string;
  role: "user" | "assistant";
  content: string;
  created_at: string;
  citations: Ref[];
  search_url?: string;
  model_name?: string;
  outcome?: string;
  rating?: number;
};
export type Providers = {
  models: Record<string, string>;
  default: string;
  study_available?: boolean;
  study_questions?: boolean;
  study_enabled?: boolean;
  quota?: {
    limit: number;
    remaining: number;
    resets_at: string;
    shared_available: boolean;
  };
};
