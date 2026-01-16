import React from 'react';
import { AssetSelector } from './components/AssetSelector';
import { Chart } from './components/Chart';
import { Prediction } from './components/Prediction';
import { LineChart } from 'lucide-react';
import { useStore } from './store/useStore';

function App() {
  const { interval, setInterval } = useStore();
  const intervals = ['1min', '5min', '1h', '4h', '1D'] as const;

  return (
    <div className="min-h-screen bg-slate-950 text-slate-200 font-sans selection:bg-cyan-500/30">
      {/* Header */}
      <header className="h-16 border-b border-slate-800 bg-slate-900/50 backdrop-blur-md fixed top-0 w-full z-50 flex items-center px-6 justify-between">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-cyan-500 to-blue-600 flex items-center justify-center shadow-lg shadow-cyan-500/20">
            <LineChart className="w-5 h-5 text-white" />
          </div>
          <h1 className="text-xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-white to-slate-400 tracking-tight">
            Market_Pulse
          </h1>
        </div>
        
        <div className="flex items-center gap-6">
          <div className="flex items-center gap-2 text-xs font-medium text-slate-500 bg-slate-900 px-3 py-1.5 rounded-full border border-slate-800">
            <span className="relative flex h-2 w-2">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
            </span>
            System Online
          </div>
          <div className="h-4 w-px bg-slate-800" />
          <AssetSelector />
        </div>
      </header>

      {/* Main Content */}
      <main className="pt-20 px-6 pb-6 h-screen flex gap-6">
        {/* Left: Chart (65%) */}
        <section className="flex-[0.65] bg-slate-900/50 rounded-2xl border border-slate-800 overflow-hidden relative group">
          <div className="absolute inset-0 bg-grid-slate-800/[0.04] pointer-events-none" />
          
          {/* Chart Header Overlay */}
          <div className="absolute top-4 left-4 z-10 flex gap-2">
             {/* Interval Selector could go here */}
             {intervals.map((i) => {
               const active = interval === i;
               return (
                 <button
                   key={i}
                   onClick={() => setInterval(i)}
                   className={
                     active
                       ? 'px-2 py-1 text-xs font-medium text-white bg-slate-800 rounded transition-colors'
                       : 'px-2 py-1 text-xs font-medium text-slate-400 hover:text-white hover:bg-slate-800 rounded transition-colors'
                   }
                 >
                   {i}
                 </button>
               );
             })}
          </div>

          <div className="w-full h-full p-1">
            <Chart />
          </div>
        </section>

        {/* Right: Prediction (35%) */}
        <aside className="flex-[0.35] h-full overflow-hidden">
          <Prediction />
        </aside>
      </main>

      {/* Background Ambience */}
      <div className="fixed inset-0 pointer-events-none z-[-1]">
        <div className="absolute top-[-10%] right-[-5%] w-[500px] h-[500px] bg-blue-600/10 rounded-full blur-[128px]" />
        <div className="absolute bottom-[-10%] left-[-5%] w-[500px] h-[500px] bg-cyan-600/10 rounded-full blur-[128px]" />
      </div>
    </div>
  );
}

export default App;
