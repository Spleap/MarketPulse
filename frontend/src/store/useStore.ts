import { create } from 'zustand';
import { Asset, AssetType, Kline } from '../types';

interface AppState {
  selectedAsset: Asset;
  interval: string;
  
  // Market Data
  klineData: Kline[];
  klineCache: Record<string, Kline[]>;
  isKlineLoading: boolean;
  
  // ML Prediction
  mlPrediction: number | null; // up_probability_percent
  isMLLoading: boolean;
  
  // LLM Prediction
  llmContent: string;
  llmSources: string[];
  llmStatus: string;
  isLLMStreaming: boolean;

  // Actions
  setAsset: (asset: Asset) => void;
  setInterval: (interval: string) => void;
  setKlineData: (data: Kline[]) => void;
  setKlineCacheEntry: (key: string, data: Kline[]) => void;
  setKlineLoading: (loading: boolean) => void;
  setMLPrediction: (prob: number | null) => void;
  setMLLoading: (loading: boolean) => void;
  setLLMContent: (content: string) => void;
  appendLLMContent: (delta: string) => void;
  setLLMSources: (sources: string[]) => void;
  setLLMStatus: (status: string) => void;
  setLLMStreaming: (streaming: boolean) => void;
  resetPredictions: () => void;
}

export const SUPPORTED_ASSETS: Record<AssetType, Asset[]> = {
  crypto: [
    { type: 'crypto', name: 'BTC', displayName: 'Bitcoin (BTC)' },
    { type: 'crypto', name: 'ETH', displayName: 'Ethereum (ETH)' },
    { type: 'crypto', name: 'SOL', displayName: 'Solana (SOL)' },
  ],
  a_share: [
    { type: 'a_share', name: '000001', displayName: '平安银行 (000001)' },
    { type: 'a_share', name: '600519', displayName: '贵州茅台 (600519)' },
    { type: 'a_share', name: '300750', displayName: '宁德时代 (300750)' },
  ],
  us_stock: [
    { type: 'us_stock', name: 'AAPL', displayName: 'Apple (AAPL)' },
    { type: 'us_stock', name: 'NVDA', displayName: 'NVIDIA (NVDA)' },
    { type: 'us_stock', name: 'TSLA', displayName: 'Tesla (TSLA)' },
  ],
  hk_stock: [
    { type: 'hk_stock', name: '00700', displayName: '腾讯控股 (00700)' },
    { type: 'hk_stock', name: '09988', displayName: '阿里巴巴 (09988)' },
  ],
  metals: [
    { type: 'metals', name: 'AU0', displayName: '沪金主连 (AU0)' },
    { type: 'metals', name: 'AG0', displayName: '沪银主连 (AG0)' },
  ],
};

export const useStore = create<AppState>((set) => ({
  selectedAsset: SUPPORTED_ASSETS.a_share[0],
  interval: '1h',
  
  klineData: [],
  klineCache: {},
  isKlineLoading: false,
  
  mlPrediction: null,
  isMLLoading: false,
  
  llmContent: '',
  llmSources: [],
  llmStatus: '',
  isLLMStreaming: false,

  setAsset: (asset) => set({ selectedAsset: asset }),
  setInterval: (interval) => set({ interval }),
  setKlineData: (data) => set({ klineData: data }),
  setKlineCacheEntry: (key, data) =>
    set((state) => ({
      klineCache: {
        ...state.klineCache,
        [key]: data,
      },
    })),
  setKlineLoading: (loading) => set({ isKlineLoading: loading }),
  setMLPrediction: (prob) => set({ mlPrediction: prob }),
  setMLLoading: (loading) => set({ isMLLoading: loading }),
  setLLMContent: (content) => set({ llmContent: content }),
  appendLLMContent: (delta) => set((state) => ({ llmContent: state.llmContent + delta })),
  setLLMSources: (sources) => set({ llmSources: sources }),
  setLLMStatus: (status) => set({ llmStatus: status }),
  setLLMStreaming: (streaming) => set({ isLLMStreaming: streaming }),
  resetPredictions: () => set({ 
    mlPrediction: null, 
    llmContent: '', 
    llmSources: [],
    llmStatus: ''
  }),
}));
