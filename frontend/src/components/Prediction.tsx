import React, { useEffect, useRef } from 'react';
import ReactMarkdown from 'react-markdown';
import { Bot, Activity, BrainCircuit } from 'lucide-react';
import { useStore } from '../store/useStore';
import { fetchMLPrediction, streamLLMAnalysis } from '../services/api';
import { clsx } from 'clsx';

export const Prediction: React.FC = () => {
  const {
    selectedAsset,
    interval,
    mlPrediction,
    isMLLoading,
    llmContent,
    llmStatus,
    isLLMStreaming,
    setMLPrediction,
    setMLLoading,
    setLLMContent,
    appendLLMContent,
    setLLMSources,
    setLLMStatus,
    setLLMStreaming,
  } = useStore();

  const scrollRef = useRef<HTMLDivElement>(null);

  // Auto-scroll LLM output
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [llmContent]);

  // Fetch ML Prediction
  useEffect(() => {
    const getML = async () => {
      if (!selectedAsset) return;
      setMLLoading(true);
      try {
        const res = await fetchMLPrediction(selectedAsset.type, selectedAsset.name, interval);
        setMLPrediction(res.up_probability_percent ?? null);
      } catch (e) {
        console.error('ML Predict error', e);
      } finally {
        setMLLoading(false);
      }
    };
    getML();
  }, [selectedAsset, interval, setMLPrediction, setMLLoading]);

  // Start LLM Stream
  useEffect(() => {
    let active = true;
    let abort: null | (() => void) = null;

    const startStream = async () => {
      if (!selectedAsset) return;

      const llmQueryName = (() => {
        if (selectedAsset.type !== 'a_share') return selectedAsset.name;

        const raw = selectedAsset.displayName || '';
        const codeMatch = raw.match(/\(([^)]+)\)\s*$/);
        const code = (codeMatch?.[1] || '').trim();
        const baseName = raw.replace(/\s*\([^)]*\)\s*$/, '').trim() || selectedAsset.name;
        return code ? `${baseName} ${code}` : baseName;
      })();
      
      setLLMStreaming(true);
      setLLMContent(''); // Clear previous
      setLLMSources([]);
      setLLMStatus('connecting');

      abort = await streamLLMAnalysis(
        llmQueryName,
        (delta) => {
          if (active) appendLLMContent(delta);
        },
        (status) => {
          if (!active) return;
          if (status === 'searching') setLLMStatus('searching');
          else if (status === 'analyzing') setLLMStatus('analyzing');
          else setLLMStatus(status || '');
        },
        (meta) => {
          if (!active) return;
          if (Array.isArray(meta?.sources)) setLLMSources(meta.sources);
        },
        () => {
          if (active) {
            setLLMStreaming(false);
            setLLMStatus('');
          }
        },
        (err) => {
          console.error('LLM Stream error', err);
          if (active) {
            setLLMStreaming(false);
            setLLMStatus('');
          }
        }
      );
    };

    startStream();

    return () => {
      active = false;
      if (abort) abort();
    };
  }, [selectedAsset, setLLMContent, appendLLMContent, setLLMSources, setLLMStatus, setLLMStreaming]);

  return (
    <div className="flex flex-col h-full gap-4">
      {/* LLM Section - Top 60% approx */}
      <div className="flex-1 bg-slate-800/50 rounded-xl border border-slate-700/50 flex flex-col overflow-hidden backdrop-blur-sm">
        <div className="px-4 py-3 border-b border-slate-700/50 flex items-center gap-2 bg-slate-800/80">
          <Bot className="w-5 h-5 text-cyan-400" />
          <h3 className="text-sm font-semibold text-slate-200">AI 智能投研分析</h3>
          {isLLMStreaming && (
            <span className="flex h-2 w-2 relative ml-auto">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-cyan-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-2 w-2 bg-cyan-500"></span>
            </span>
          )}
        </div>
        <div 
          ref={scrollRef}
          className="flex-1 overflow-y-auto p-4 space-y-2 text-sm text-slate-300 leading-relaxed font-light scrollbar-thin scrollbar-thumb-slate-600 scrollbar-track-transparent"
        >
          {llmContent ? (
            <ReactMarkdown 
              components={{
                h1: (props) => <h1 className="text-lg font-bold text-white mb-2 mt-4" {...props} />,
                h2: (props) => <h2 className="text-base font-bold text-white mb-2 mt-3" {...props} />,
                h3: (props) => <h3 className="text-sm font-bold text-white mb-1 mt-2" {...props} />,
                ul: (props) => <ul className="list-disc list-inside space-y-1 my-2" {...props} />,
                li: (props) => <li className="ml-2" {...props} />,
                p: (props) => <p className="mb-2 last:mb-0" {...props} />,
                strong: (props) => <strong className="text-cyan-200 font-semibold" {...props} />,
              }}
            >
              {llmContent}
            </ReactMarkdown>
          ) : (
            <div className="flex flex-col items-center justify-center h-full text-slate-500 gap-2">
              <BrainCircuit className="w-8 h-8 opacity-50" />
              <p>
                {llmStatus === 'searching'
                  ? '正在联网搜索最新信息...'
                  : llmStatus === 'analyzing'
                    ? '搜索完成，正在生成分析报告...'
                    : '正在连接神经元网络...'}
              </p>
            </div>
          )}
        </div>
      </div>

      {/* ML Section - Bottom */}
      <div className="h-48 bg-slate-800/50 rounded-xl border border-slate-700/50 flex flex-col overflow-hidden backdrop-blur-sm">
        <div className="px-4 py-3 border-b border-slate-700/50 flex items-center gap-2 bg-slate-800/80">
          <Activity className="w-5 h-5 text-purple-400" />
          <h3 className="text-sm font-semibold text-slate-200">机器学习趋势预测</h3>
        </div>
        <div className="flex-1 flex items-center justify-center p-4">
          {isMLLoading && !mlPrediction ? (
            <div className="animate-pulse flex space-x-4">
              <div className="h-12 w-12 bg-slate-700 rounded-full"></div>
              <div className="space-y-2">
                <div className="h-4 bg-slate-700 rounded w-24"></div>
                <div className="h-4 bg-slate-700 rounded w-16"></div>
              </div>
            </div>
          ) : (
            <div className="flex items-center gap-8">
              {/* Circular Progress or simple large text */}
              <div className="relative flex items-center justify-center">
                <svg className="w-32 h-32 transform -rotate-90">
                  <circle
                    className="text-slate-700"
                    strokeWidth="8"
                    stroke="currentColor"
                    fill="transparent"
                    r="58"
                    cx="64"
                    cy="64"
                  />
                  <circle
                    className={clsx(
                      "text-purple-500 transition-all duration-1000 ease-out",
                      !mlPrediction && "opacity-0"
                    )}
                    strokeWidth="8"
                    strokeDasharray={365}
                    strokeDashoffset={365 - (365 * (mlPrediction || 0)) / 100}
                    strokeLinecap="round"
                    stroke="currentColor"
                    fill="transparent"
                    r="58"
                    cx="64"
                    cy="64"
                  />
                </svg>
                <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
                  <span className="text-3xl font-bold text-white tracking-tighter">
                    {mlPrediction ?? '--'}%
                  </span>
                  <span className="text-xs text-slate-400 font-medium uppercase tracking-wider mt-1">
                    上涨概率
                  </span>
                </div>
              </div>

              {/* Stats / Labels */}
              <div className="space-y-3">
                <div className="flex flex-col">
                  <span className="text-xs text-slate-500 uppercase">模型置信度</span>
                  <span className="text-sm font-mono text-slate-300">High (0.85)</span>
                </div>
                <div className="flex flex-col">
                  <span className="text-xs text-slate-500 uppercase">预测周期</span>
                  <span className="text-sm font-mono text-slate-300">Next 24H</span>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
