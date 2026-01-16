## 1. 架构设计

```mermaid
graph TD
  A[用户浏览器] --> B[React前端应用]
  B --> C[TradingView Lightweight Charts]
  B --> D[LLM API服务]
  B --> E[机器学习预测API]
  
  subgraph "前端层"
    B
    C
  end
  
  subgraph "外部服务层"
    D
    E
  end
```

## 2. 技术栈描述
- 前端: React@18 + TypeScript@5 + Tailwind CSS@3 + Vite
- 初始化工具: vite-init
- 图表库: TradingView Lightweight Charts
- UI组件: lucide-react(图标) + headlessui(交互组件)
- 状态管理: zustand
- 后端: FastAPI（market_service + llm_service）

## 2.1 外部依赖与数据源
- 加密货币行情: Binance 官方 SDK（Spot Klines）
- A股/港股/美股/贵金属行情: akshare（新浪/交易所数据源）
- LLM: DMXAPI（兼容 OpenAI SDK，使用 `OPENAI_API_KEY` + `DMX_BASE_URL`）

## 3. 路由定义
| 路由 | 用途 |
|------|------|
| / | 主页面，包含资产选择、K线图表和预测显示 |

## 4. 核心API定义

### 4.1 市场数据API
```
POST /api/v1/market/kline
```

请求参数:
| 参数名 | 参数类型 | 是否必需 | 描述 |
|--------|----------|----------|------|
| symbol | string | 是 | 资产代码 |
| period | string | 否 | 时间周期(1m, 5m, 1h, 1d) |

响应数据:
| 参数名 | 参数类型 | 描述 |
|--------|----------|------|
| data | array | K线数据数组 |
| timestamp | number | 时间戳 |
| open | number | 开盘价 |
| high | number | 最高价 |
| low | number | 最低价 |
| close | number | 收盘价 |
| volume | number | 成交量 |

### 4.2 LLM预测流API
```
POST /api/v1/llm/analyze/stream
```

响应: Server-Sent Events 流式数据
```
event: status
data: searching

event: status
data: analyzing

event: meta
data: {"name": "600519", "sources": ["https://..."]}

data: ## 分析内容...

event: done
data: {}
```

### 4.3 ML概率预测API
```
GET /api/ml-prediction/:symbol
```

响应数据:
| 参数名 | 参数类型 | 描述 |
|--------|----------|------|
| upProbability | number | 上涨概率(0-100) |
| confidence | number | 模型置信度(0-1) |
| modelVersion | string | 模型版本 |

## 5. 组件架构

```mermaid
graph TD
  A[App根组件] --> B[Header组件]
  A --> C[MainLayout组件]
  C --> D[AssetSelector组件]
  C --> E[ChartPanel组件]
  C --> F[PredictionPanel组件]
  E --> G[TradingViewChart组件]
  F --> H[LLMPredictionStream组件]
  F --> I[MLProbabilityDisplay组件]
```

## 6. 数据模型

### 6.1 资产数据类型定义
```typescript
interface Asset {
  symbol: string;
  name: string;
  category: 'stock' | 'crypto' | 'forex' | 'commodity';
  exchange?: string;
}

interface KLineData {
  time: number;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

interface LLMPrediction {
  content: string;
  timestamp: number;
  isStreaming: boolean;
}

interface MLPrediction {
  upProbability: number;
  confidence: number;
  modelVersion: string;
  lastUpdated: number;
}
```

### 6.2 应用状态管理
```typescript
interface AppState {
  selectedAsset: Asset | null;
  klineData: KLineData[];
  llmPredictions: LLMPrediction[];
  mlPrediction: MLPrediction | null;
  isLoading: boolean;
  error: string | null;
}
```
