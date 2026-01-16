import axios from 'axios';
import { fetchEventSource } from '@microsoft/fetch-event-source';
import { KlineResponse, PredictResponse } from '../types';

const MARKET_API_URL = '/api/market';
const LLM_API_URL = '/api/llm';

export const fetchKlines = async (
  type: string,
  name: string,
  interval: string,
  opts?: { signal?: AbortSignal }
) => {
  const response = await axios.post<KlineResponse>(
    `${MARKET_API_URL}/market/kline`,
    {
    type,
    name,
    interval,
    },
    {
      signal: opts?.signal,
    }
  );
  return response.data;
};

export const fetchMLPrediction = async (type: string, name: string, interval: string) => {
  const response = await axios.post<PredictResponse>(`${MARKET_API_URL}/market/predict`, {
    type,
    name,
    interval,
  });
  return response.data;
};

export const streamLLMAnalysis = async (
  name: string,
  onMessage: (content: string) => void,
  onStatus: (status: string) => void,
  onMeta: (meta: { sources?: string[] }) => void,
  onDone: () => void,
  onError: (err: any) => void
) => {
  const ctrl = new AbortController();
  
  try {
    await fetchEventSource(`${LLM_API_URL}/llm/analyze/stream`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ name }),
      signal: ctrl.signal,
      async onopen(response) {
        if (response.ok && response.status === 200) {
          // Connection established
        } else {
          onError(new Error(`Failed to connect: ${response.statusText}`));
        }
      },
      onmessage(msg) {
        // Handle custom events
        if (msg.event === 'status') {
           onStatus(msg.data);
           return;
        }

        if (msg.event === 'meta') {
          // Metadata (sources, etc.)
          try {
              const meta = JSON.parse(msg.data);
              onMeta(meta);
           } catch(e) {}
          return;
        }

        if (msg.event === 'done') {
           onDone();
           return;
        }

        // Default data event (delta)
        try {
           // Backend sends raw text directly in `data: ...` lines for the delta content
           // It does NOT wrap it in JSON. See backend: `yield f"data: {line}\n"`
           // So we just take msg.data as the content chunk.
           if (msg.data) {
             onMessage(msg.data);
           } else {
              // empty line usually means newline in stream
              onMessage('\n');
           }
        } catch (e) {
           console.error('Error parsing SSE data:', e);
        }
      },
      onerror(err) {
        onError(err);
        throw err; // Rethrow to stop retry
      },
    });
  } catch (err) {
    onError(err);
  }

  return () => ctrl.abort();
};
