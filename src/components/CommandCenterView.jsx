import React, { useState } from 'react';
import {
  Play, ShieldAlert, Clock, Wallet, CheckCircle2,
  ArrowRight, Activity, Loader2, ChevronRight
} from 'lucide-react';

function CircularRing({ value = 0, size = 104, stroke = 8, color = '#10b981' }) {
  const radius = (size - stroke) / 2;
  const circ = 2 * Math.PI * radius;
  const pct = Math.max(0, Math.min(100, Number(value) || 0));
  const offset = circ - (pct / 100) * circ;
  return (
    <div className="relative inline-flex items-center justify-center shrink-0" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={radius} fill="none" stroke="#1b253b" strokeWidth={stroke} />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={circ}
          strokeDashoffset={offset}
          style={{ transition: 'stroke-dashoffset 0.7s ease' }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-2xl font-black text-white leading-none">{pct}%</span>
        <span className="text-[9px] font-bold uppercase tracking-wider text-slate-400 mt-1">Eficácia</span>
      </div>
    </div>
  );
}

export default function CommandCenterView({
  status,
  plan,
  intelligence,
  onNavigate,
  onOpenSetup,
  onApplyCollective,
  onApplyIndividual,
  onToast,
}) {
  const [calibrating, setCalibrating] = useState(false);
  const [progress, setProgress] = useState({ current: 0, total: 0, label: '' });

  const club = status?.club || {};
  const te = club?.current_tactic?.tactical_effectiveness || {};
  const areas = te.areas || [];
  const weakest = areas[0];
  const cadence = plan?.cadence;
  const collective = plan?.collective_changes || [];
  const startersInd = (plan?.individual_changes || []).filter(i => i.is_starter && i.human_controlled !== false);
  const lockedIndCount = (plan?.individual_changes || []).filter(i => i.is_starter && i.human_controlled === false).length;

  const rotation = intelligence?.rotation;
  const contracts = intelligence?.contracts;
  const fin = club?.finances || {};

  const formatBudget = (v) => {
    if (!v || v <= 0) return '—';
    if (v >= 1_000_000) return `€${(v / 1_000_000).toFixed(1)}M`;
    if (v >= 1_000) return `€${Math.round(v / 1_000)}m`;
    return `€${v}`;
  };

  const totalActions = collective.length + startersInd.length;
  const teColor = (te.overall || 0) >= 65 ? '#10b981' : (te.overall || 0) >= 52 ? '#f59e0b' : '#ef4444';

  const handleCalibrateAll = async () => {
    if (totalActions === 0) return;
    setCalibrating(true);
    let done = 0;
    let appliedOk = 0;
    setProgress({ current: 0, total: totalActions, label: 'Calibrando treinos no FM27...' });

    try {
      for (const ch of collective) {
        setProgress({ current: done + 1, total: totalActions, label: `${ch.day} → ${ch.recommended_session}` });
        const r = await onApplyCollective([ch], true);
        if (r?.ok) appliedOk += r.applied_count || 1;
        done += 1;
      }
      for (const ind of startersInd) {
        setProgress({ current: done + 1, total: totalActions, label: ind.player_name });
        const r = await onApplyIndividual([ind], true);
        if (r?.ok) appliedOk += r.applied_count || 1;
        done += 1;
      }
      onToast?.({
        type: appliedOk > 0 ? 'ok' : 'warn',
        text: appliedOk > 0 ? `${appliedOk} ajuste(s) confirmados no FM27!` : 'Nenhuma alteração aplicada.',
      });
    } catch (e) {
      onToast?.({ type: 'error', text: e.message });
    } finally {
      setCalibrating(false);
      setProgress({ current: 0, total: 0, label: '' });
    }
  };

  return (
    <div className="space-y-6">
      {/* First-Run / Offline Onboarding Banner */}
      {status && !status.connected && (
        <div className="rounded-2xl bg-emerald-950/30 border border-emerald-500/35 p-5 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="text-xs font-black uppercase tracking-wider text-emerald-300">
              Conecte o Prancheta PRO ao Football Manager 27
            </div>
            <p className="text-xs text-slate-300 leading-relaxed">
              <strong>1.</strong> Instale o plugin em 1 clique (Steam, Epic ou Xbox) • <strong>2.</strong> Abra o FM27 e carregue seu save • <strong>3.</strong> Todos os dados sincronizam ao vivo automaticamente.
            </p>
          </div>
          {onOpenSetup && (
            <button
              onClick={onOpenSetup}
              className="shrink-0 px-4 py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-black text-xs transition"
            >
              Instalar / Verificar Plugin
            </button>
          )}
        </div>
      )}

      {/* Clean Hero Card */}
      <div className="rounded-2xl bg-[#101726] border border-[#1d2a45] p-6">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          <div className="flex items-center gap-5">
            <CircularRing value={te.overall || 0} color={teColor} />
            <div className="space-y-1.5">
              <h1 className="text-xl font-black text-white">{club?.name || 'Aguardando FM27'}</h1>
              <div className="text-xs text-slate-400">
                {club?.current_tactic?.ip_formation || '—'} • {weakest ? `Gargalo: ${weakest.label} (${weakest.overall}%)` : 'Conecte o save'}
              </div>
              <div className="flex flex-wrap gap-3 text-[11px] text-slate-400 pt-1">
                <span>Habilidade <strong className="text-white">{te.player_ability ?? 0}%</strong></span>
                <span>Entendimento <strong className="text-blue-300">{te.tactical_understanding ?? 0}%</strong></span>
                <span>Adesão <strong className="text-emerald-300">{te.player_buy_in ?? 0}%</strong></span>
              </div>
            </div>
          </div>

          <div className="flex flex-col sm:items-end gap-1.5 shrink-0">
            <button
              disabled={calibrating || totalActions === 0}
              onClick={handleCalibrateAll}
              className="flex items-center justify-center gap-2 px-5 py-3 rounded-xl bg-emerald-500 hover:bg-emerald-400 disabled:bg-[#192338] disabled:text-slate-400 text-slate-950 font-black text-xs transition"
            >
              {calibrating ? <Loader2 className="w-4 h-4 animate-spin" /> : totalActions === 0 ? <CheckCircle2 className="w-4 h-4 text-emerald-400" /> : <Play className="w-4 h-4" />}
              {calibrating
                ? `Aplicando (${progress.current}/${progress.total})...`
                : totalActions === 0
                ? 'Treinos Calibrados'
                : `Calibrar Tudo (${totalActions})`}
            </button>
            <div className="text-[11px] text-slate-500">
              {collective.length} coletiva(s) • {startersInd.length} individual(is)
              {lockedIndCount > 0 ? ` • ${lockedIndCount} sob Adjunto` : ''}
            </div>
          </div>
        </div>

        {calibrating && (
          <div className="mt-4 pt-4 border-t border-[#1d2a45] space-y-2">
            <div className="flex justify-between text-xs text-emerald-300 font-semibold">
              <span>{progress.label}</span>
              <span>{progress.current}/{progress.total}</span>
            </div>
            <div className="h-1.5 rounded-full bg-slate-800 overflow-hidden">
              <div
                className="h-full bg-emerald-400 transition-all duration-300"
                style={{ width: `${Math.round((progress.current / Math.max(1, progress.total)) * 100)}%` }}
              />
            </div>
          </div>
        )}
      </div>

      {/* 3 Spacious KPI Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <button
          onClick={() => onNavigate('optimizer')}
          className="text-left p-5 rounded-2xl bg-[#101726] border border-[#1d2a45] hover:border-emerald-500/40 transition group"
        >
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span className="font-semibold">Ciclo Mensal</span>
            <Clock className="w-4 h-4 text-blue-400" />
          </div>
          <div className="text-lg font-black text-white mt-2">
            {cadence?.status === 'up_to_date' ? `Em dia (${cadence.days_until_next}d)` : 'Revisão disponível'}
          </div>
          <div className="flex items-center justify-between text-[11px] text-slate-400 mt-1.5">
            <span>Próxima: {cadence?.next_recommended_display || 'Hoje'}</span>
            <ChevronRight className="w-4 h-4 group-hover:translate-x-0.5 transition" />
          </div>
        </button>

        <button
          onClick={() => onNavigate('management')}
          className="text-left p-5 rounded-2xl bg-[#101726] border border-[#1d2a45] hover:border-amber-500/40 transition group"
        >
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span className="font-semibold">Saúde & Contratos</span>
            <Activity className="w-4 h-4 text-amber-400" />
          </div>
          <div className="text-lg font-black text-white mt-2">
            {rotation?.is_matchday === false
              ? (rotation?.days_text || 'Aguardando jogo')
              : `${rotation?.at_risk_starters_count ?? 0} alerta(s) físico(s)`}
          </div>
          <div className="flex items-center justify-between text-[11px] text-slate-400 mt-1.5">
            <span>
              {rotation?.is_matchday === false
                ? `Rodízio ativo no dia do jogo • ${(contracts?.summary?.critical_6m || 0) + (contracts?.summary?.warning_12m || 0)} contrato(s) ≤12m`
                : `${(contracts?.summary?.critical_6m || 0) + (contracts?.summary?.warning_12m || 0)} contrato(s) ≤12m`}
            </span>
            <ChevronRight className="w-4 h-4 group-hover:translate-x-0.5 transition" />
          </div>
        </button>

        <button
          onClick={() => onNavigate('scouting')}
          className="text-left p-5 rounded-2xl bg-[#101726] border border-[#1d2a45] hover:border-emerald-500/40 transition group"
        >
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span className="font-semibold">Orçamento Moneyball</span>
            <Wallet className="w-4 h-4 text-emerald-400" />
          </div>
          <div className="text-lg font-black text-white mt-2">
            {formatBudget(fin.transfer_budget)}
          </div>
          <div className="flex items-center justify-between text-[11px] text-slate-400 mt-1.5">
            <span>Folha livre: {fin.remaining_wage_text || '—'}</span>
            <ChevronRight className="w-4 h-4 group-hover:translate-x-0.5 transition" />
          </div>
        </button>
      </div>

      {/* Bottom Clean 2-Col Split: 8 Tactical Areas + Rotation Summary */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <div className="lg:col-span-2 rounded-2xl bg-[#101726] border border-[#1d2a45] p-5">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-xs font-extrabold uppercase tracking-wider text-slate-400">8 Áreas Táticas</h3>
            <button onClick={() => onNavigate('optimizer')} className="text-xs font-bold text-emerald-400 hover:text-emerald-300 flex items-center gap-1">
              Ajustar treinos <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-x-6 gap-y-3">
            {areas.map(a => (
              <div key={a.key} className="space-y-1">
                <div className="flex justify-between text-xs">
                  <span className="text-slate-300 font-medium">{a.label}</span>
                  <span className={`font-black ${a.overall < 50 ? 'text-red-400' : a.overall < 62 ? 'text-amber-300' : 'text-emerald-400'}`}>
                    {a.overall}%
                  </span>
                </div>
                <div className="h-1.5 rounded-full bg-slate-800 overflow-hidden">
                  <div
                    className={`h-full rounded-full ${a.overall < 50 ? 'bg-red-500' : a.overall < 62 ? 'bg-amber-400' : 'bg-emerald-400'}`}
                    style={{ width: `${a.overall}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-2xl bg-[#101726] border border-[#1d2a45] p-5 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-xs font-extrabold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                <ShieldAlert className="w-3.5 h-3.5 text-amber-400" />
                Pré-Jogo
              </h3>
              <span className="text-[11px] text-slate-400">{rotation?.next_opponent || '—'}</span>
            </div>
            {rotation?.is_matchday === false ? (
              <p className="text-xs text-slate-400 py-4 leading-relaxed">
                {rotation?.is_post_match_recovery
                  ? 'Dia pós-jogo: fadiga de recuperação ignorada. Alertas de rodízio ativam no dia da partida.'
                  : `Rodízio de titulares por fadiga ativa automaticamente no dia do jogo (${rotation?.days_text || 'em breve'}).`}
              </p>
            ) : !rotation?.alerts?.length ? (
              <p className="text-xs text-emerald-300 py-4">Todos os 11 titulares prontos fisicamente para hoje.</p>
            ) : (
              <div className="space-y-2.5">
                {rotation.alerts.slice(0, 3).map((al, i) => (
                  <div key={i} className="py-2 border-b border-[#1a243b] last:border-0 text-xs">
                    <div className="flex justify-between">
                      <span className="font-bold text-white">{al.starter_name}</span>
                      <span className="text-amber-300 font-bold">{al.condition}%</span>
                    </div>
                    <div className="text-[11px] text-slate-400 mt-0.5">
                      {al.recommended_sub ? `Poupar com ${al.recommended_sub.name}` : 'Sem reserva disponível'}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
          <button
            onClick={() => onNavigate('management')}
            className="mt-4 text-xs font-bold text-slate-300 hover:text-white flex items-center justify-between pt-3 border-t border-[#1a243b]"
          >
            Ver Gestão do Clube <ChevronRight className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );
}
