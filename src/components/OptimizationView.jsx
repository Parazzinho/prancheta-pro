import React, { useState } from 'react';
import { Sparkles, Play, CheckCircle2, AlertTriangle, ArrowRight, ShieldAlert, Calendar, Users, Loader2, Clock } from 'lucide-react';

export default function OptimizationView({ plan, club, horizon = 'month', onChangeHorizon, onApplyCollective, onApplyIndividual }) {
  const [onlyStarters, setOnlyStarters] = useState(() => {
    try {
      const saved = localStorage.getItem('prancheta_only_starters');
      return saved === null ? true : saved === 'true';
    } catch {
      return true;
    }
  });
  const toggleOnlyStarters = (val) => {
    setOnlyStarters(val);
    try { localStorage.setItem('prancheta_only_starters', String(val)); } catch {}
  };
  const [busyId, setBusyId] = useState(null);
  const [feedback, setFeedback] = useState(null);

  const te = club?.current_tactic?.tactical_effectiveness || {};
  const areas = te.areas || [];
  const collective = plan?.collective_changes || [];
  const individualAll = plan?.individual_changes || [];
  const individual = onlyStarters ? individualAll.filter(i => i.is_starter) : individualAll;
  const individualEditable = individual.filter(i => i.human_controlled !== false);
  const assistantControlledCount = individual.length - individualEditable.length;
  const cadence = plan?.cadence;
  const weeksCovered = plan?.weeks_covered || 1;

  // Agrupa alterações coletivas por semana para exibição limpa do horizonte mensal
  const collectiveByWeek = collective.reduce((acc, ch) => {
    const key = ch.week_label || 'Semana Atual';
    if (!acc[key]) acc[key] = [];
    acc[key].push(ch);
    return acc;
  }, {});

  const runApply = async (id, fn) => {
    setBusyId(id);
    setFeedback(null);
    try {
      const res = await fn();
      if (res?.needs_restart || res?.needs_manual_control) {
        setFeedback({ type: 'warn', text: res.error });
      } else if (res?.ok) {
        const failTxt = res.failed_count > 0 ? ` (${res.failed_count} não aplicável/ignorado)` : '';
        setFeedback({ type: 'ok', text: `Alteração aplicada e confirmada no FM27: ${res.applied_count ?? 1}/${res.total_count ?? 1} comando(s)${failTxt}!` });
      } else {
        setFeedback({ type: 'error', text: res?.error || 'Não foi possível confirmar a alteração no FM27.' });
      }
    } catch (e) {
      setFeedback({ type: 'error', text: e.message });
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div className="space-y-6">
      {/* Monthly Cadence Banner (Periodicidade 30 dias) */}
      {cadence && (
        <div className={`px-4 py-3.5 rounded-2xl border flex flex-col md:flex-row md:items-center justify-between gap-3 ${
          cadence.status === 'up_to_date'
            ? 'bg-emerald-950/30 border-emerald-500/30'
            : cadence.status === 'due' || cadence.status === 'never'
            ? 'bg-blue-950/35 border-blue-500/40'
            : 'bg-amber-950/35 border-amber-500/40'
        }`}>
          <div className="flex items-start gap-3">
            <Clock className={`w-5 h-5 mt-0.5 shrink-0 ${
              cadence.status === 'up_to_date' ? 'text-emerald-400' : cadence.status === 'due' || cadence.status === 'never' ? 'text-blue-400' : 'text-amber-400'
            }`} />
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-xs font-extrabold text-white">{cadence.status_label}</span>
                <span className="text-[10px] px-2 py-0.5 rounded-full bg-slate-800/80 text-slate-300 border border-slate-700">
                  Ciclo Mensal ({cadence.cadence_days} dias)
                </span>
              </div>
              <p className="text-[11px] text-slate-300 mt-0.5">{cadence.reason}</p>
            </div>
          </div>

          <div className="flex items-center gap-3 shrink-0 text-[11px]">
            <div className="text-right">
              <div className="text-slate-400">Última calibração</div>
              <div className="font-bold text-white">{cadence.last_calibrated_display}</div>
            </div>
            <div className="h-7 w-px bg-slate-700" />
            <div className="text-right">
              <div className="text-slate-400">Próxima revisão</div>
              <div className="font-bold text-emerald-300">{cadence.next_recommended_display}</div>
            </div>
          </div>
        </div>
      )}

      {/* Feedback Banner */}
      {plan?.match_context && !plan?.fatigue_shield_active && (
        <div className="px-4 py-2.5 rounded-xl bg-sky-950/25 border border-sky-500/25 text-[11px] text-sky-200 flex items-center gap-2">
          <ShieldAlert className="w-4 h-4 text-sky-400 shrink-0" />
          <span>
            {plan.match_context.is_post_match_recovery
              ? 'Pós-jogo (1 dia após a última partida): alertas de fadiga e redução de intensidade estão pausados — só serão sugeridos em dias de jogo.'
              : `Escudo de fadiga aguda ativo apenas em dias de jogo (próximo jogo: ${club?.next_match?.days_text || 'em breve'}).`}
          </span>
        </div>
      )}

      {feedback && (
        <div className={`px-4 py-3 rounded-xl border text-xs font-semibold flex items-center gap-2 ${
          feedback.type === 'ok'
            ? 'bg-emerald-950/60 border-emerald-500/50 text-emerald-200'
            : feedback.type === 'warn'
            ? 'bg-amber-950/60 border-amber-500/50 text-amber-200'
            : 'bg-red-950/60 border-red-500/50 text-red-200'
        }`}>
          {feedback.type === 'ok' ? <CheckCircle2 className="w-4 h-4 shrink-0" /> : <AlertTriangle className="w-4 h-4 shrink-0" />}
          <span>{feedback.text}</span>
        </div>
      )}

      {/* Top Overview: Eficácia Tática + Gargalos */}
      <div className="bg-[#161d2f] border border-[#232f48] rounded-2xl p-6 shadow-xl">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 pb-5 border-b border-[#232f48]">
          <div>
            <div className="flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-emerald-400" />
              <span className="text-[10px] font-bold uppercase tracking-wider text-emerald-400">
                Motor de Otimização Baseado na Eficácia Tática Oficial
              </span>
            </div>
            <h2 className="text-xl font-extrabold text-white mt-1">
              Plano Automático de Treinos • {club?.name || 'Clube'} ({te.overall ?? 0}% Eficácia)
            </h2>
            <p className="text-xs text-slate-400 mt-1">
              {te.advice?.tactical_areas || 'Analisando os 8 pilares de entendimento tático, carga física e desalinhamento de funções dos 11 escalados.'}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {onChangeHorizon && (
              <div className="flex items-center bg-[#0f1422] border border-[#232f48] rounded-xl p-1 text-[11px]">
                <button
                  onClick={() => onChangeHorizon('month')}
                  className={`px-2.5 py-1.5 rounded-lg font-bold transition ${
                    horizon === 'month' ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/40' : 'text-slate-400 hover:text-white'
                  }`}
                >
                  Mês ({weeksCovered} sem.)
                </button>
                <button
                  onClick={() => onChangeHorizon('week')}
                  className={`px-2.5 py-1.5 rounded-lg font-bold transition ${
                    horizon === 'week' ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/40' : 'text-slate-400 hover:text-white'
                  }`}
                >
                  1 Semana
                </button>
              </div>
            )}
            <button
              disabled={busyId !== null || collective.length === 0}
              onClick={() => runApply('all_col', () => onApplyCollective(collective))}
              className="flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 disabled:opacity-40 text-slate-950 font-bold text-xs transition shadow-md"
            >
              {busyId === 'all_col' ? <Loader2 className="w-4 h-4 animate-spin" /> : collective.length === 0 ? <CheckCircle2 className="w-4 h-4" /> : <Play className="w-4 h-4" />}
              {collective.length === 0
                ? `${horizon === 'month' ? 'Mês Coletivo' : 'Semana Coletiva'} Otimizado`
                : `Aplicar ${horizon === 'month' ? 'Mês Coletivo' : 'Semana Coletiva'} (${collective.length})`}
            </button>
            <button
              disabled={busyId !== null || individualEditable.length === 0}
              onClick={() => runApply('all_ind', () => onApplyIndividual(individualEditable))}
              className="flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-blue-500 hover:bg-blue-400 disabled:opacity-40 text-slate-950 font-bold text-xs transition shadow-md"
              title={assistantControlledCount > 0 && individualEditable.length === 0 ? 'Assuma o controlo dos treinos individuais no FM27 (Equipa Técnica → Responsabilidades → Treinos)' : ''}
            >
              {busyId === 'all_ind' ? <Loader2 className="w-4 h-4 animate-spin" /> : individual.length === 0 ? <CheckCircle2 className="w-4 h-4" /> : <Play className="w-4 h-4" />}
              {individual.length === 0
                ? 'Individuais Otimizados'
                : individualEditable.length === 0
                ? `Individuais sob Adjunto (${assistantControlledCount})`
                : `Aplicar Individuais no FM27 (${individualEditable.length})`}
            </button>
          </div>
        </div>
      </div>

      {/* Section 1: Collective Training Changes (Grouped by Week) */}
      <div className="bg-[#161d2f] border border-[#232f48] rounded-2xl p-6 shadow-xl">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-base font-bold text-white flex items-center gap-2">
            <Calendar className="w-5 h-5 text-emerald-400" />
            Alterações Recomendadas no Treino Coletivo ({horizon === 'month' ? `Horizonte Mensal • ${weeksCovered} semana(s)` : 'Próxima Semana Editável'})
          </h3>
          <span className="text-xs text-slate-400">{collective.length} ajuste(s) cirúrgico(s)</span>
        </div>

        {collective.length === 0 ? (
          <p className="text-xs text-slate-400">Nenhuma alteração pendente nas sessões editáveis deste período.</p>
        ) : (
          <div className="space-y-5">
            {Object.entries(collectiveByWeek).map(([weekLabel, wkItems]) => (
              <div key={weekLabel} className="space-y-2.5">
                <div className="flex items-center justify-between px-1">
                  <span className="text-xs font-extrabold text-emerald-300 uppercase tracking-wider">{weekLabel}</span>
                  <span className="text-[11px] text-slate-400">{wkItems.length} sessão(ões)</span>
                </div>
                {wkItems.map((ch) => (
                  <div key={ch.id} className="bg-[#0f1422] border border-[#1e283d] rounded-xl p-4 flex flex-col md:flex-row md:items-center justify-between gap-3">
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-xs font-extrabold text-white">
                          {ch.day}{ch.date_display ? ` (${ch.date_display})` : ''} • Sessão {ch.session_index + 1}
                        </span>
                        <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full border ${
                          ch.priority === 'Crítica' || ch.priority === 'Alta'
                            ? 'bg-red-500/20 text-red-300 border-red-500/30'
                            : 'bg-amber-500/20 text-amber-300 border-amber-500/30'
                        }`}>
                          Prioridade {ch.priority}
                        </span>
                      </div>
                      <div className="flex flex-wrap items-center gap-2 text-xs">
                        <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-400 line-through">{ch.current_session}</span>
                        <ArrowRight className="w-3.5 h-3.5 text-emerald-400" />
                        <span className="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 font-bold border border-emerald-500/30">
                          {ch.recommended_session}
                        </span>
                      </div>
                      <p className="text-[11px] text-slate-400">{ch.reason}</p>
                    </div>

                    <button
                      disabled={busyId !== null}
                      onClick={() => runApply(ch.id, () => onApplyCollective([ch]))}
                      className="shrink-0 flex items-center gap-1.5 px-3 py-2 rounded-lg bg-emerald-500/15 hover:bg-emerald-500 hover:text-slate-950 text-emerald-300 border border-emerald-500/40 text-xs font-bold transition"
                    >
                      {busyId === ch.id ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5" />}
                      Aplicar Sessão
                    </button>
                  </div>
                ))}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Section 2: Individual Training Changes */}
      <div className="bg-[#161d2f] border border-[#232f48] rounded-2xl p-6 shadow-xl">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <h3 className="text-base font-bold text-white flex items-center gap-2">
            <Users className="w-5 h-5 text-blue-400" />
            Alterações Recomendadas nos Treinos Individuais
          </h3>
          <div className="flex items-center gap-2">
            <button
              onClick={() => toggleOnlyStarters(true)}
              className={`px-3 py-1 rounded-lg text-xs font-semibold border transition ${
                onlyStarters ? 'bg-emerald-500/15 border-emerald-500/50 text-emerald-300' : 'bg-[#0f1422] border-[#232f48] text-slate-400'
              }`}
            >
              Apenas os 11 Escalados ({individualAll.filter(i => i.is_starter).length})
            </button>
            <button
              onClick={() => toggleOnlyStarters(false)}
              className={`px-3 py-1 rounded-lg text-xs font-semibold border transition ${
                !onlyStarters ? 'bg-emerald-500/15 border-emerald-500/50 text-emerald-300' : 'bg-[#0f1422] border-[#232f48] text-slate-400'
              }`}
            >
              Todo o Elenco ({individualAll.length})
            </button>
          </div>
        </div>

        {assistantControlledCount > 0 && (
          <div className="mb-4 p-3.5 rounded-xl bg-amber-950/35 border border-amber-500/40 text-amber-200 text-xs flex items-start gap-2.5">
            <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
            <div>
              <strong>{assistantControlledCount} jogador(es) estão sob controlo do Treinador Adjunto (ou Equipa B)</strong> no save atual.
              Para liberar a aplicação automática neles, vá no FM27 em <strong>Equipa Técnica → Responsabilidades → Treinos</strong>, assuma o controlo dos <strong>Treinos Individuais</strong> e clique em <strong>Atualizar</strong>.
            </div>
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-3">
          {individual.map((item) => {
            const isLocked = item.human_controlled === false;
            return (
            <div key={item.player_id} className="bg-[#0f1422] border border-[#1e283d] rounded-xl p-4 space-y-3">
              <div className="flex items-center justify-between gap-2 pb-2 border-b border-[#1e283d]">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-sm font-extrabold text-white">{item.player_name}</span>
                    {item.is_starter && (
                      <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-emerald-500/20 text-emerald-300 border border-emerald-500/30">
                        TITULAR #{item.starter_slot + 1}
                      </span>
                    )}
                    {isLocked && (
                      <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-amber-500/20 text-amber-300 border border-amber-500/30">
                        Controlado pelo Adjunto
                      </span>
                    )}
                  </div>
                  <span className="text-[11px] text-slate-400">
                    Prancheta: <strong className="text-slate-200">{item.picked_role}</strong>
                    {item.te_overall != null && ` • Eficácia: ${item.te_overall}% (Ent: ${item.te_understanding}%)`}
                  </span>
                </div>
                {isLocked ? (
                  <span className="shrink-0 px-2.5 py-1.5 rounded-lg bg-slate-800/80 text-slate-400 border border-slate-700 text-[10px] font-bold">
                    Assuma no FM27
                  </span>
                ) : (
                  <button
                    disabled={busyId !== null}
                    onClick={() => runApply(`ind_${item.player_id}`, () => onApplyIndividual([item]))}
                    className="shrink-0 flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-blue-500/15 hover:bg-blue-500 hover:text-slate-950 text-blue-300 border border-blue-500/40 text-[11px] font-bold transition"
                  >
                    {busyId === `ind_${item.player_id}` ? <Loader2 className="w-3 h-3 animate-spin" /> : <Play className="w-3 h-3" />}
                    Aplicar
                  </button>
                )}
              </div>

              <div className="space-y-2">
                {item.actions.map((act, idx) => (
                  <div key={idx} className="text-xs bg-[#161d2f] rounded-lg p-2.5 border border-[#232f48]">
                    <div className="flex items-center justify-between gap-2 mb-1">
                      <span className="font-bold text-white">{act.label}</span>
                      <span className={`text-[10px] font-bold px-1.5 rounded ${
                        act.priority === 'Crítica' ? 'bg-red-500/20 text-red-300' : act.priority === 'Alta' ? 'bg-amber-500/20 text-amber-300' : 'bg-blue-500/20 text-blue-300'
                      }`}>
                        {act.priority}
                      </span>
                    </div>
                    <div className="flex flex-wrap items-center gap-1.5 text-[11px] mb-1">
                      <span className="text-slate-400 line-through">{act.current}</span>
                      <ArrowRight className="w-3 h-3 text-emerald-400" />
                      <span className="text-emerald-300 font-bold">{act.recommended}</span>
                    </div>
                    <p className="text-[11px] text-slate-400">{act.reason}</p>
                  </div>
                ))}
              </div>
            </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
