import React from 'react';
import { Activity, ShieldAlert, Zap, Calendar, RefreshCw, CheckCircle2, WifiOff } from 'lucide-react';

export default function StatusHeader({ status, onRefresh, isRefreshing }) {
  const isConnected = status?.connected;
  const club = status?.club || {};
  const tactic = club.current_tactic || {};
  const nextMatch = club.next_match || {};
  const highRiskCount = club.high_risk_count ?? 0;

  return (
    <header className="bg-[#121826] border-b border-[#1f293d] px-6 py-4">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-[#1f293d]/60">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-emerald-600 to-teal-400 flex items-center justify-center font-black text-slate-950 text-xl shadow-lg shadow-emerald-950/40">
            FM
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-xl font-bold tracking-tight text-white">
                {club.name || 'Aguardando FM27...'}
              </h1>
              {club.division && (
                <span className="text-xs px-2 py-0.5 rounded-full bg-slate-800 text-slate-300 font-medium">
                  {club.division}{club.league_position ? ` • ${club.league_position}` : ''}
                </span>
              )}
              {isConnected && (
                <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 flex items-center gap-1">
                  <CheckCircle2 className="w-3 h-3" /> BepInEx Live
                </span>
              )}
            </div>
            <p className="text-xs text-slate-400 mt-0.5">
              Treinador: <span className="text-slate-200 font-medium">{club.manager || '—'}</span> • Esquema:{' '}
              <span className="text-emerald-400 font-medium">{tactic.formation || '—'}</span>
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <div className={`flex items-center gap-2 px-3 py-1.5 rounded-lg border text-xs font-semibold ${
            isConnected
              ? 'bg-emerald-950/40 border-emerald-500/40 text-emerald-300'
              : 'bg-red-950/30 border-red-500/30 text-red-300'
          }`}>
            {isConnected ? (
              <span className="w-2.5 h-2.5 rounded-full bg-emerald-400 animate-pulse"></span>
            ) : (
              <WifiOff className="w-3.5 h-3.5 text-red-400" />
            )}
            <span>{status?.mode || 'Conectando ao FM27...'}</span>
          </div>

          <button
            onClick={onRefresh}
            disabled={isRefreshing}
            className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-emerald-500 hover:bg-emerald-400 active:scale-95 text-slate-950 text-xs font-bold transition shadow-sm"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isRefreshing ? 'animate-spin' : ''}`} />
            {isRefreshing ? 'Lendo FM27...' : 'Sincronizar Agora'}
          </button>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 pt-4">
        <div className="bg-[#182032] border border-[#232f48] rounded-xl p-3 flex items-center justify-between">
          <div>
            <span className="text-[11px] font-semibold tracking-wider uppercase text-slate-400">Prontidão Tática</span>
            <div className="flex items-baseline gap-2 mt-0.5">
              <span className="text-2xl font-extrabold text-white">{tactic.overall_familiarity ?? 0}%</span>
              <span className="text-[11px] font-semibold text-emerald-400">
                {club.training_performance_status ? `Treino: ${club.training_performance_status}` : 'Save ativo'}
              </span>
            </div>
          </div>
          <div className="w-9 h-9 rounded-lg bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400">
            <Zap className="w-5 h-5" />
          </div>
        </div>

        <div className="bg-[#182032] border border-[#232f48] rounded-xl p-3 flex items-center justify-between">
          <div>
            <span className="text-[11px] font-semibold tracking-wider uppercase text-slate-400">Alertas de Lesão / Carga</span>
            <div className="flex items-baseline gap-2 mt-0.5">
              <span className={`text-2xl font-extrabold ${highRiskCount > 5 ? 'text-red-400' : highRiskCount > 0 ? 'text-amber-400' : 'text-emerald-400'}`}>
                {highRiskCount}
              </span>
              <span className="text-[11px] text-slate-400">
                de {club.squad_count ?? 0} no elenco principal
              </span>
            </div>
          </div>
          <div className={`w-9 h-9 rounded-lg border flex items-center justify-center ${
            highRiskCount > 0 ? 'bg-amber-500/10 border-amber-500/20 text-amber-400' : 'bg-emerald-500/10 border-emerald-500/20 text-emerald-400'
          }`}>
            <ShieldAlert className="w-5 h-5" />
          </div>
        </div>

        <div className="bg-[#182032] border border-[#232f48] rounded-xl p-3 flex items-center justify-between">
          <div>
            <span className="text-[11px] font-semibold tracking-wider uppercase text-slate-400">Esquema Ativo no Save</span>
            <div className="mt-0.5">
              <span className="text-sm font-extrabold text-white block truncate max-w-[200px]" title={tactic.formation}>
                {tactic.formation || '—'}
              </span>
              <span className="text-[11px] text-blue-400">
                {club.last_week_template ? `Anterior: ${club.last_week_template}` : 'Lido ao vivo'}
              </span>
            </div>
          </div>
          <div className="w-9 h-9 rounded-lg bg-blue-500/10 border border-blue-500/20 flex items-center justify-center text-blue-400">
            <Activity className="w-5 h-5" />
          </div>
        </div>

        <div className="bg-[#182032] border border-[#232f48] rounded-xl p-3 flex items-center justify-between">
          <div>
            <span className="text-[11px] font-semibold tracking-wider uppercase text-slate-400">Próximo Confronto</span>
            <div className="flex items-baseline gap-2 mt-0.5">
              <span className="text-base font-bold text-white truncate max-w-[140px]" title={nextMatch.opponent}>
                {nextMatch.opponent || '—'}
              </span>
              <span className="text-[11px] text-amber-400 font-semibold">
                {nextMatch.days_text || (nextMatch.days_left ? `Em ${nextMatch.days_left}d` : '')}
              </span>
            </div>
            {nextMatch.competition && (
              <span className="text-[10px] text-slate-400 block truncate">
                {nextMatch.competition}{nextMatch.location ? ` (${nextMatch.location})` : ''}
              </span>
            )}
          </div>
          <div className="w-9 h-9 rounded-lg bg-amber-500/10 border border-amber-500/20 flex items-center justify-center text-amber-400">
            <Calendar className="w-5 h-5" />
          </div>
        </div>
      </div>
    </header>
  );
}
