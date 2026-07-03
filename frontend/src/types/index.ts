export interface User {
  id: number;
  email: string;
  created_at: string;
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface SignupResponse extends AuthTokens {
  user_id: number;
  email: string;
}

export interface LoginResponse extends AuthTokens {
  user_id: number;
  email: string;
}

export interface WardrobeItem {
  id: number;
  user_id: number;
  category_id: number;
  color: string;
  image_path: string;
  season: string;
  occasion: string;
  fabric: string | null;
  texture: string | null;
  fit: string | null;
  brand: string | null;
  style: string | null;
  pattern: string | null;
  condition_status: string;
  purchase_date: string | null;
  favorite_level: number | null;
  material: string | null;
  tags: string[];
  vision_data: Record<string, unknown> | null;
  is_active: boolean;
  created_at: string;
  updated_at: string | null;
}

export interface WardrobeItemCreate {
  category_id: number;
  color: string;
  season: string;
  occasion: string;
  fabric?: string;
  texture?: string;
  fit?: string;
  brand?: string;
  style?: string;
  pattern?: string;
  condition_status?: string;
  purchase_date?: string;
  favorite_level?: number;
  material?: string;
  tags?: string[];
}

export interface WardrobeItemUpdate {
  category_id?: number;
  color?: string;
  season?: string;
  occasion?: string;
  fabric?: string;
  texture?: string;
  fit?: string;
  brand?: string;
  style?: string;
  pattern?: string;
  condition_status?: string;
  purchase_date?: string;
  favorite_level?: number;
  material?: string;
  tags?: string[];
  is_active?: boolean;
}

export interface PaginatedResponse<T> {
  total: number;
  page: number;
  page_size: number;
  items: T[];
}

export interface OutfitResponse {
  id: number;
  user_id: number;
  status: string;
  score: number | null;
  weather_snapshot: Record<string, unknown> | null;
  reasoning_snapshot: Record<string, unknown> | null;
  created_at: string;
  confirmed_worn_at: string | null;
  items: WardrobeItem[];
}

export interface ScoredOutfit {
  items: WardrobeItem[];
  score: number;
  breakdown: Record<string, number>;
}

export interface GenerateResponse {
  outfits: ScoredOutfit[];
  context: Record<string, string>;
}

export interface FeedbackItem {
  id: number;
  user_id: number;
  outfit_id: number;
  type: string;
  value: string;
  created_at: string;
}

export interface ChatMessage {
  id: number;
  user_id: number;
  sender: string;
  message: string;
  created_at: string;
}

export interface ChatResponse {
  reply: string;
}

export interface Profile {
  user_id: number;
  preferred_fits: string[] | null;
  colors_to_avoid: string[] | null;
  style_preferences: Record<string, unknown> | null;
  budget_preference: string | null;
  favorite_brands: string[] | null;
  lifestyle: string | null;
  profession: string | null;
  weather_preference: string | null;
  confidence_level: number | null;
  fashion_goals: string[] | null;
  profile_completed_at: string | null;
  created_at: string;
  updated_at: string | null;
}

export interface ProfileUpdate {
  preferred_fits?: string[];
  colors_to_avoid?: string[];
  style_preferences?: Record<string, unknown>;
  budget_preference?: string;
  favorite_brands?: string[];
  lifestyle?: string;
  profession?: string;
  weather_preference?: string;
  confidence_level?: number;
  fashion_goals?: string[];
}

export interface Settings {
  user_id: number;
  repeat_avoidance_days: number;
  weight_learning_threshold: number;
  weight_learning_window_days: number;
}

export interface SettingsUpdate {
  repeat_avoidance_days?: number;
  weight_learning_threshold?: number;
  weight_learning_window_days?: number;
}

export interface Category {
  id: number;
  name: string;
  parent_id: number | null;
  is_active: boolean;
}
