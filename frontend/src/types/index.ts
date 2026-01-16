export type AssetType = 'a_share' | 'crypto' | 'us_stock' | 'hk_stock' | 'metals';

export interface Asset {
  type: AssetType;
  name: string; // e.g., 'BTC', '000001', 'AAPL'
  displayName: string;
}

export interface Kline {
  ts: number;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export interface KlineResponse {
  type: AssetType;
  name: string;
  interval: string;
  count: number;
  klines: Kline[];
}

export interface PredictResponse {
  type: AssetType;
  name: string;
  interval: string;
  score: number | null;
  direction: string | null;
  horizon: string | null;
  model_name: string | null;
  details: Record<string, unknown>;
  up_probability_percent?: number; // Added field
}

export interface LLMStreamEvent {
  content: string;
  sources?: string[];
  done?: boolean;
}
