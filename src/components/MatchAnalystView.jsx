import React from 'react';
import {
  Activity, RefreshCw, AlertTriangle, CheckCircle2, TrendingUp,
  Shield, Crosshair, Flame, Calendar, Sparkles, ArrowRight
} from 'lucide-react';

function scoreTone(score) {
  if (score >= 78) return { text: 'text-emerald-300', ring: 'border-emerald-500/50 bg-emerald-500/10', label: 'Excelente' };
  if (score >= 65) return { text: 'text-sky-300', ring: 'border-sky-500/50 bg-sky-500/10', label: 'Bom' };
  if (score >= 52) return { text: 'text-amber-300', ring: 'border-amber-500/50 bg-amber-500/10', label: 'Atenção' };
  return { text: 'text-red-300', ring: 'border-red-500/50 bg-red-500/10', label: 'Crítico' };
}

function outcomeStyle(outcome) {
  if (outcome === 'V') return 'bg-emerald-500/20 text-emerald-300 border-emerald-500/35';
  if (outcome === 'E') return 'bg-amber-500/20 text-amber-300 border-amber-500/35';
  return 'bg-red-500/20 text-red-300 border-red-500/35';
}

export default function MatchAnalystView({ data, loading, error, onRefresh }) {
  if (loading && !data) {
    return (
      <div className="bg-[#101726] border border-[#1d2a45] rounded-2xl p-10 text-center space-y-3">
        <RefreshCw className="w-6 h-6 text-emerald-400 animate-spin mx-auto" />
        <p className="text-sm font-bold text-white">Analisando partidas recentes e estrutura tática no FM27...</p>
        <p className="text-xs text-slate-400">Lendo xG, posse, finalizações, coesão e críticas oficiais da tática.</p>
      </div>
    );
  }

  if (error || (data && data.ok === false)) {
    return (
      <div className="bg-[#101726] border border-red-500/30 rounded-2xl p-8 text-center space-y-3">
        <AlertTriangle className="w-6 h-6 text-red-400 mx-auto" />
        <p className="text-sm font-bold text-white">Não foi possível carregar a análise de desempenho</p>
        <p className="text-xs text-slate-400">{error || data?.error || 'Verifique se o FM27 está aberto com um save carregado.'}</p>
        <button
          onClick={() => onRefresh(true)}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-xs font-black transition"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          Tentar novamente
        </button>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="bg-[#101726] border border-[#1d2a45] rounded-2xl p-8 text-center space-y-3">
        <Activity className="w-6 h-6 text-emerald-400 mx-auto" />
        <p className="text-sm font-bold text-white">Analista de Desempenho & Tática</p>
        <p className="text-xs text-slate-400">Clique abaixo para auditar suas últimas partidas e receber sugestões táticas personalizadas.</p>
        <button
          onClick={() => onRefresh(true)}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-xs font-black transition"
        >
          <Sparkles className="w-3.5 h-3.5" />
          Gerar Análise Completa
        </button>
      </div>
    );
  }

  const score = data.performance_score ?? 0;
  const tone = scoreTone(score);
  const tactic = data.tactic_summary || {};
  const cohesion = data.cohesion || {};
  const metrics = data.metrics || null;
  const form = data.form || [];
  const recommendations = [...(data.recommendations || [])].sort((a, b) =>
    (a.priority === 'Alta' ? 0 : 1) - (b.priority === 'Alta' ? 0 : 1)
  );
  const strengths = data.strengths || [];
  const patterns = data.patterns || { scoring: [], conceding: [] };
  const recentMatches = data.recent_matches || [];
  const upcomingMatches = data.upcoming_matches || [];
  const intensity = Math.max(1, Math.min(5, tactic.intensity ?? 3));

  return (
    <div className="space-y-5">
      {/* HERO: SCORE + TACTIC PULSE + FORM */}
      <div className="bg-[#101726] border border-[#1d2a45] rounded-2xl p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-5">
        <div className="flex items-center gap-4">
          <div className={`w-16 h-16 rounded-2xl border-2 flex flex-col items-center justify-center shrink-0 ${tone.ring}`}>
            <span className={`text-2xl font-black leading-none ${tone.text}`}>{score}</span>
            <span className="text-[10px] font-bold text-slate-400 uppercase mt-0.5">{tone.label}</span>
          </div>

          <div className="space-y-1 min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="text-base font-black text-white truncate">{tactic.name || 'Tática Ativa'}</h2>
              <span className="text-[11px] font-bold px-2 py-0.5 rounded-md bg-[#18233a] text-slate-200 border border-[#243559]">
                {tactic.ip_formation || '—'} → {tactic.oop_formation || '—'}
              </span>
            </div>
            <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-400">
              <span>Mentalidade: <strong className="text-slate-200">{tactic.mentality || '—'}</strong></span>
              <span className="inline-flex items-center gap-1.5">
                Intensidade:
                <span className="inline-flex items-center gap-0.5">
                  {[1, 2, 3, 4, 5].map(lv => (
                    <span
                      key={lv}
                      className={`w-1.5 h-3 rounded-sm ${
                        lv <= intensity
                          ? intensity >= 5 ? 'bg-red-400' : intensity >= 4 ? 'bg-amber-400' : 'bg-emerald-400'
                          : 'bg-[#1d2a45]'
                      }`}
                    />
                  ))}
                </span>
                <strong className="text-slate-200">{intensity}/5</strong>
              </span>
              <span>
                Coesão: <strong className="text-slate-200">{cohesion.score != null ? `${cohesion.score}/100` : '—'}</strong>
                {cohesion.label && cohesion.label !== '—' ? ` (${cohesion.label})` : ''}
              </span>
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {form.length > 0 && (
            <div className="flex items-center gap-1.5 bg-[#0b1120] border border-[#1d2a45] px-3 py-1.5 rounded-xl">
              <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500 mr-1">Forma</span>
              {form.slice(-5).map((f, idx) => (
                <span
                  key={idx}
                  className={`w-6 h-6 rounded-md border text-[11px] font-black flex items-center justify-center ${outcomeStyle(f)}`}
                >
                  {f}
                </span>
              ))}
            </div>
          )}

          <button
            onClick={() => onRefresh(true)}
            disabled={loading}
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-[#152036] hover:bg-[#1c2b48] border border-[#243559] text-xs font-bold text-slate-200 transition disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 text-emerald-400 ${loading ? 'animate-spin' : ''}`} />
            {loading ? 'Analisando...' : 'Atualizar Análise'}
          </button>
        </div>
      </div>

      {/* 4 CLEAN KPI CARDS */}
      {metrics ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="bg-[#101726] border border-[#1d2a45] rounded-2xl p-4 space-y-1.5">
            <div className="flex items-center justify-between text-[11px] font-bold text-slate-400">
              <span>Ataque (Gols / xG)</span>
              <Flame className="w-4 h-4 text-emerald-400" />
            </div>
            <div className="flex items-baseline gap-2">
              <span className="text-2xl font-black text-white">{metrics.goals_for_avg}</span>
              <span className="text-xs text-slate-400">/ jogo</span>
            </div>
            <div className="flex items-center justify-between text-[11px]">
              <span className="text-slate-400">xG Pró: <strong className="text-slate-200">{metrics.xg_for_avg}</strong></span>
              <span className={`font-bold ${metrics.finishing_delta >= 0 ? 'text-emerald-300' : 'text-amber-300'}`}>
                {metrics.finishing_delta >= 0 ? `+${metrics.finishing_delta}` : metrics.finishing_delta} vs xG
              </span>
            </div>
          </div>

          <div className="bg-[#101726] border border-[#1d2a45] rounded-2xl p-4 space-y-1.5">
            <div className="flex items-center justify-between text-[11px] font-bold text-slate-400">
              <span>Defesa (Sofridos / xG)</span>
              <Shield className="w-4 h-4 text-sky-400" />
            </div>
            <div className="flex items-baseline gap-2">
              <span className="text-2xl font-black text-white">{metrics.goals_against_avg}</span>
              <span className="text-xs text-slate-400">/ jogo</span>
            </div>
            <div className="flex items-center justify-between text-[11px]">
              <span className="text-slate-400">xG Contra: <strong className="text-slate-200">{metrics.xg_against_avg}</strong></span>
              <span className={`font-bold ${metrics.defensive_delta >= 0 ? 'text-emerald-300' : 'text-red-300'}`}>
                {metrics.defensive_delta >= 0 ? `+${metrics.defensive_delta} saldo` : `${metrics.defensive_delta} saldo`}
              </span>
            </div>
          </div>

          <div className="bg-[#101726] border border-[#1d2a45] rounded-2xl p-4 space-y-1.5">
            <div className="flex items-center justify-between text-[11px] font-bold text-slate-400">
              <span>Posse & Volume</span>
              <TrendingUp className="w-4 h-4 text-emerald-400" />
            </div>
            <div className="flex items-baseline gap-2">
              <span className="text-2xl font-black text-white">{metrics.possession_avg}%</span>
              <span className="text-xs text-slate-400">média</span>
            </div>
            <div className="text-[11px] text-slate-400">
              Chutes: <strong className="text-slate-200">{metrics.shots_for_avg}</strong> pró • <strong className="text-slate-200">{metrics.shots_against_avg}</strong> contra
            </div>
          </div>

          <div className="bg-[#101726] border border-[#1d2a45] rounded-2xl p-4 space-y-1.5">
            <div className="flex items-center justify-between text-[11px] font-bold text-slate-400">
              <span>Qualidade das Chances</span>
              <Crosshair className="w-4 h-4 text-amber-400" />
            </div>
            <div className="flex items-baseline gap-2">
              <span className="text-2xl font-black text-white">{metrics.xg_per_shot}</span>
              <span className="text-xs text-slate-400">xG/chute</span>
            </div>
            <div className="flex items-center justify-between text-[11px] text-slate-400">
              <span>No alvo: <strong className="text-slate-200">{metrics.shot_accuracy_pct}%</strong></span>
              <span className="font-bold text-slate-300">{metrics.wins}V {metrics.draws}E {metrics.losses}D</span>
            </div>
          </div>
        </div>
      ) : (
        <div className="bg-[#101726] border border-[#1d2a45] rounded-2xl p-4 text-xs text-slate-400">
          Nenhuma partida recente encontrada ainda neste recorte — assim que disputar jogos no save, as médias reais de xG, posse e finalização aparecerão aqui automaticamente.
        </div>
      )}

      {/* RECOMMENDATIONS + STRENGTHS & PATTERNS */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Recommendations */}
        <div className="lg:col-span-7 bg-[#101726] border border-[#1d2a45] rounded-2xl p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-black text-white flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-amber-400" />
              Ajustes Recomendados para Melhorar o Time
            </h3>
            <span className="text-[11px] font-bold text-slate-400">
              {recommendations.length} ponto{recommendations.length === 1 ? '' : 's'}
            </span>
          </div>

          {recommendations.length === 0 ? (
            <div className="rounded-xl bg-emerald-500/10 border border-emerald-500/25 p-4 flex items-center gap-3 text-xs text-emerald-200">
              <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0" />
              <span>Sua tática não apresenta conflitos estruturais nem desequilíbrios críticos nos jogos analisados. Mantenha a base e ajuste apenas detalhes por adversário.</span>
            </div>
          ) : (
            <div className="space-y-3">
              {recommendations.map((rec, idx) => {
                const isHigh = rec.priority === 'Alta';
                return (
                  <div
                    key={idx}
                    className={`rounded-xl border p-4 space-y-2 ${
                      isHigh ? 'bg-amber-500/[0.06] border-amber-500/30' : 'bg-[#0c1220] border-[#1d2a45]'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-[10px] font-extrabold uppercase tracking-wider text-slate-400">
                        {rec.category}
                      </span>
                      <span className={`text-[10px] font-extrabold px-2 py-0.5 rounded-md ${
                        isHigh ? 'bg-amber-500/20 text-amber-300' : 'bg-sky-500/20 text-sky-300'
                      }`}>
                        Prioridade {rec.priority}
                      </span>
                    </div>
                    <h4 className="text-xs font-extrabold text-white">{rec.title}</h4>
                    <p className="text-xs text-slate-400 leading-relaxed">{rec.diagnosis}</p>
                    <div className="pt-1.5 border-t border-white/5 flex items-start gap-2 text-xs text-emerald-300">
                      <ArrowRight className="w-3.5 h-3.5 shrink-0 mt-0.5" />
                      <span>{rec.action}</span>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Strengths & Official Match Patterns */}
        <div className="lg:col-span-5 space-y-5">
          <div className="bg-[#101726] border border-[#1d2a45] rounded-2xl p-5 space-y-3">
            <h3 className="text-sm font-black text-white flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
              Pontos Fortes para Manter
            </h3>
            {strengths.length > 0 ? (
              <ul className="space-y-2">
                {strengths.map((s, idx) => (
                  <li key={idx} className="flex items-start gap-2 text-xs text-slate-300 bg-[#0c1220] border border-[#1a253d] rounded-xl p-3">
                    <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 mt-1.5 shrink-0" />
                    <span>{s}</span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-xs text-slate-400">Continue acumulando partidas com a tática atual para consolidar padrões positivos consistentes.</p>
            )}
          </div>

          {(patterns.scoring.length > 0 || patterns.conceding.length > 0) && (
            <div className="bg-[#101726] border border-[#1d2a45] rounded-2xl p-5 space-y-3">
              <h3 className="text-sm font-black text-white flex items-center gap-2">
                <Activity className="w-4 h-4 text-sky-400" />
                Tendências de Gols (FM27)
              </h3>
              {patterns.scoring.length > 0 && (
                <div className="space-y-1.5">
                  <div className="text-[10px] font-bold uppercase tracking-wider text-emerald-400">Como marcamos</div>
                  {patterns.scoring.slice(0, 3).map((p, idx) => (
                    <p key={idx} className="text-xs text-slate-300 bg-[#0c1220] border border-[#1a253d] rounded-lg px-3 py-2">{p}</p>
                  ))}
                </div>
              )}
              {patterns.conceding.length > 0 && (
                <div className="space-y-1.5">
                  <div className="text-[10px] font-bold uppercase tracking-wider text-red-400">Como sofremos</div>
                  {patterns.conceding.slice(0, 3).map((p, idx) => (
                    <p key={idx} className="text-xs text-slate-300 bg-[#0c1220] border border-[#1a253d] rounded-lg px-3 py-2">{p}</p>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {/* RECENT MATCHES TABLE */}
      {recentMatches.length > 0 && (
        <div className="bg-[#101726] border border-[#1d2a45] rounded-2xl overflow-hidden">
          <div className="px-5 py-3.5 border-b border-[#1d2a45] flex items-center justify-between">
            <h3 className="text-sm font-black text-white">Últimas Partidas Analisadas</h3>
            <span className="text-[11px] font-bold text-slate-400">{recentMatches.length} jogo{recentMatches.length === 1 ? '' : 's'}</span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-[#1a243b] text-[10px] font-extrabold uppercase tracking-wider text-slate-500">
                  <th className="py-2.5 px-4">Data</th>
                  <th className="py-2.5 px-4">Adversário</th>
                  <th className="py-2.5 px-4 text-center">Placar</th>
                  <th className="py-2.5 px-4 text-center">xG</th>
                  <th className="py-2.5 px-4 text-center">Posse</th>
                  <th className="py-2.5 px-4 text-center">Chutes (Alvo)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#162036] text-xs">
                {recentMatches.map((m, idx) => (
                  <tr key={idx} className="hover:bg-[#141e33]/60 transition">
                    <td className="py-2.5 px-4 text-slate-400 whitespace-nowrap">{m.date_display || m.date_iso}</td>
                    <td className="py-2.5 px-4">
                      <div className="flex items-center gap-2">
                        <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-[#18233a] text-slate-300">
                          {m.venue}
                        </span>
                        <span className="font-bold text-white">{m.opponent}</span>
                        <span className="hidden md:inline text-[11px] text-slate-500 truncate max-w-[180px]">{m.competition}</span>
                      </div>
                    </td>
                    <td className="py-2.5 px-4 text-center whitespace-nowrap">
                      <span className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-md border text-[11px] font-black ${outcomeStyle(m.outcome)}`}>
                        <span>{m.outcome}</span>
                        <span>{m.score_text}</span>
                      </span>
                    </td>
                    <td className="py-2.5 px-4 text-center whitespace-nowrap font-mono">
                      <span className="text-emerald-300 font-bold">{m.xg_for.toFixed(2)}</span>
                      <span className="text-slate-500 mx-1">–</span>
                      <span className="text-slate-300">{m.xg_against.toFixed(2)}</span>
                    </td>
                    <td className="py-2.5 px-4 text-center font-bold text-slate-200">{m.possession}%</td>
                    <td className="py-2.5 px-4 text-center text-slate-300 whitespace-nowrap">
                      <strong className="text-white">{m.shots_for}</strong> ({m.sot_for})
                      <span className="text-slate-500 mx-1.5">vs</span>
                      <span>{m.shots_against}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* UPCOMING FIXTURES STRIP */}
      {upcomingMatches.length > 0 && (
        <div className="bg-[#101726] border border-[#1d2a45] rounded-2xl p-4 space-y-3">
          <h3 className="text-xs font-extrabold uppercase tracking-wider text-slate-400 flex items-center gap-2">
            <Calendar className="w-3.5 h-3.5 text-emerald-400" />
            Próximos Compromissos
          </h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-2.5">
            {upcomingMatches.map((u, idx) => (
              <div key={idx} className="rounded-xl bg-[#0c1220] border border-[#1a253d] px-3 py-2.5 space-y-1">
                <div className="flex items-center justify-between text-[10px] text-slate-500 font-bold">
                  <span>{u.date_display || u.date_iso}</span>
                  <span className="text-slate-400">{u.venue}</span>
                </div>
                <div className="text-xs font-extrabold text-white truncate">{u.opponent}</div>
                <div className="text-[10px] text-slate-500 truncate">{u.competition}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
