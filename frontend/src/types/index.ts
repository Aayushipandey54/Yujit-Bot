export type UserRole = 'buyer' | 'seller' | 'admin';

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: UserRole;
  company_name?: string | null;
  phone?: string | null;
  bio?: string | null;
  target_budget?: number | null;
  default_strategy: 'aggressive' | 'balanced' | 'cooperative';
  is_active: boolean;
  created_at: string;
}

export interface Product {
  id: number;
  seller_id: number;
  seller?: {
    id: number;
    full_name: string;
    company_name?: string | null;
  } | null;
  name: string;
  description: string;
  category: string;
  listed_price: number;
  min_acceptable_price?: number; // Only returned to owning seller
  preferred_strategy?: string;
  stock: number;
  images: string[];
  negotiation_enabled: boolean;
  created_at: string;
  updated_at: string;
}

export interface Participant {
  id: number;
  user_id: number;
  role: string;
  full_name: string;
  email: string;
  joined_at: string;
}

export interface Message {
  id: number;
  negotiation_id: number;
  sender_id?: number | null;
  sender_name?: string | null;
  sender_role?: string | null;
  sender_type: 'user' | 'ai_assistant' | 'system';
  content: string;
  detected_intent?: string | null;
  extracted_entities?: Record<string, unknown> | null;
  sentiment?: string | null;
  created_at: string;
}

export interface Offer {
  id: number;
  negotiation_id: number;
  proposed_by_id?: number | null;
  proposer_name?: string | null;
  proposer_role: 'buyer' | 'seller' | 'ai';
  amount: number;
  quantity: number;
  delivery_preference?: string | null;
  status: 'pending' | 'accepted' | 'rejected' | 'countered' | 'superseded';
  ai_action?: string | null;
  ai_reason?: string | null;
  round_number: number;
  created_at: string;
  responded_at?: string | null;
}

export interface NegotiationEvent {
  id: number;
  negotiation_id: number;
  actor_id?: number | null;
  event_type: string;
  summary: string;
  metadata_json?: Record<string, unknown> | null;
  created_at: string;
}

export interface Deal {
  id: number;
  negotiation_id: number;
  product_id: number;
  product_name?: string | null;
  buyer_id: number;
  seller_id: number;
  listed_price: number;
  initial_offer_price: number;
  final_price: number;
  quantity: number;
  buyer_savings: number;
  seller_discount: number;
  discount_pct: number;
  rounds_count: number;
  duration_seconds: number;
  outcome: string;
  ai_summary: string;
  created_at: string;
}

export interface Negotiation {
  id: number;
  product_id: number;
  product?: Product | null;
  buyer_id: number;
  buyer_name?: string | null;
  seller_id: number;
  seller_name?: string | null;
  status: 'active' | 'accepted' | 'rejected' | 'cancelled';
  buyer_target_budget?: number | null;
  quantity: number;
  current_offer_price?: number | null;
  ai_recommended_price?: number | null;
  round_count: number;
  max_rounds: number;
  invite_token: string;
  created_at: string;
  updated_at: string;
  closed_at?: string | null;
  participants: Participant[];
  messages: Message[];
  offers: Offer[];
  events: NegotiationEvent[];
  deal?: Deal | null;
}

export interface Invitation {
  id: number;
  negotiation_id: number;
  invitee_email: string;
  token: string;
  status: string;
  created_at: string;
  product_name?: string | null;
  invited_by_name?: string | null;
}

export interface MonthlyMetric {
  period: string;
  deals_count: number;
  total_volume: number;
  total_savings_or_discount: number;
}

export interface BuyerAnalytics {
  total_negotiations: number;
  ongoing_negotiations: number;
  successful_deals: number;
  average_savings: number;
  total_savings: number;
  average_discount_pct: number;
  average_rounds: number;
  monthly_metrics: MonthlyMetric[];
  recent_deals: Deal[];
}

export interface SellerAnalytics {
  total_products_listed: number;
  incoming_negotiations: number;
  ongoing_negotiations: number;
  successful_deals: number;
  deal_conversion_rate: number;
  average_selling_price: number;
  average_discount_offered: number;
  total_revenue: number;
  monthly_metrics: MonthlyMetric[];
  recent_deals: Deal[];
}

export interface StrategySimulationOutcome {
  strategy: 'aggressive' | 'balanced' | 'cooperative';
  action: string;
  recommended_price: number | null;
  concession_pct: number;
  rationale: string;
  is_simulated: boolean;
}
