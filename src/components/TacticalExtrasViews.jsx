import React, { useEffect, useState } from 'react';
import {
  RefreshCw, ShieldAlert, Crosshair, Radio, AlertTriangle, CheckCircle2,
  ArrowRight, Target, Flame, Shield, Users, Sparkles, Clock
} from 'lucide-react';

function outcomeStyle(outcome) {
  if (outcome === 'V') return 'bg-emerald-500/20 text-emerald-300 border-emerald-500/35';
  if (outcome === 'E') return 'bg-amber-500/20 text-amber-300 border-amber-500/35';
  return 'bg-red-500/20 text-red-300 border-red-500/35';
}

function LoadingPanel({ title, subtitle }) {
  return (
    <div className="bg-[#101726] border border-[#1d2a45] rounded-2xl p-10 text-center space-y-2.5">
      <RefreshCw className="w-6 h-6 text-emerald-400 animate-spin mx-auto" />
      <p className="text-sm font-bold text-white">{title}</p>
      <p className="text-xs text-slate-400">{subtitle}</p>
    </div>
  );
}

function ErrorPanel({ message, onRetry }) {
  return (
    <div className="bg-[#101726] border border-red-500/30 rounded-2xl p-8 text-center space-y-3">
      <AlertTriangle className="w-6 h-6 text-red-400 mx-auto" />
      <p className="text-sm font-bold text-white">{message || 'Não foi possível ler os dados do FM27.'}</p>
      <button onClick={onRetry} className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-xs font-black transition">
        <RefreshCw className="w-3.5 h-3.5" /> Tentar novamente
      </button>
    </div>
  );
}

// =========================================================================
// 1. DOSSIÊ DO PRÓXIMO ADVERSÁRIO (PRE-MATCH SCOUT)
// =========================================================================
export function OpponentDossierView({ data, loading, error, onRefresh }) {
  if (loading && !data) return <LoadingPanel title="Montando dossiê do próximo adversário..." subtitle="Lendo forma recente, xG, elenco e ameaças no FM27." />;
  if (error || (data && data.ok === false)) return <ErrorPanel message={error || data?.error} onRetry={() => onRefresh(true)} />;
  if (!data) return null;

  const opp = data.opponent || {};
  const metrics = data.metrics;
  const threats = data.threats || [];
  const gameplan = data.gameplan || [];
  const recent = data.recent_matches || [];
  const form = data.form || [];

  return (
    <div className="space-y-5">
      {/* Header Rival */}
      <div className="bg-[#101726] border border-[#1d2a45] rounded-2xl p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-[10px] font-extrabold uppercase tracking-wider px-2 py-0.5 rounded-md bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
              Dossiê Pré-Jogo
            </span>
            <span className="text-[11px] font-bold text-slate-400">{opp.competition} • {opp.venue} • {opp.match_date}</span>
          </div>
          <h2 className="text-xl font-black text-white">
            {opp.name} <span className="text-sm font-bold text-slate-400">({opp.league_position})</span>
          </h2>
          <div className="text-xs text-slate-400 flex flex-wrap gap-x-4 gap-y-1">
            <span>Técnico: <strong className="text-slate-200">{opp.manager}</strong></span>
            {opp.expected_tactic && opp.expected_tactic !== '—' && (
              <span>Esquema esperado: <strong className="text-slate-200">{opp.expected_tactic}</strong></span>
            )}
            <span>Quando: <strong className="text-emerald-300">{opp.days_text}</strong></span>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {form.length > 0 && (
            <div className="flex items-center gap-1.5 bg-[#0b1120] border border-[#1d2a45] px-3 py-1.5 rounded-xl">
              <span className="text-[10px] font-bold uppercase text-slate-500 mr-1">Forma</span>
              {form.slice(-5).map((f, idx) => (
                <span key={idx} className={`w-6 h-6 rounded-md border text-[11px] font-black flex items-center justify-center ${outcomeStyle(f)}`}>{f}</span>
              ))}
            </div>
          )}
          <button
            onClick={() => onRefresh(true)}
            disabled={loading}
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-[#152036] hover:bg-[#1c2b48] border border-[#243559] text-xs font-bold text-slate-200 transition disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 text-emerald-400 ${loading ? 'animate-spin' : ''}`} />
            Atualizar
          </button>
        </div>
      </div>

      {/* KPIs do Rival */}
      {metrics && (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="bg-[#101726] border border-[#1d2a45] rounded-2xl p-4">
            <div className="text-[11px] font-bold text-slate-400">Ataque Rival</div>
            <div className="text-2xl font-black text-white mt-1">{metrics.goals_for_avg} <span className="text-xs font-normal text-slate-400">gols/j</span></div>
            <div className="text-[11px] text-slate-400 mt-1">xG Pró: <strong className="text-slate-200">{metrics.xg_for_avg}</strong></div>
          </div>
          <div className="bg-[#101726] border border-[#1d2a45] rounded-2xl p-4">
            <div className="text-[11px] font-bold text-slate-400">Defesa Rival</div>
            <div className="text-2xl font-black text-white mt-1">{metrics.goals_against_avg} <span className="text-xs font-normal text-slate-400">sof./j</span></div>
            <div className="text-[11px] text-slate-400 mt-1">xG Contra: <strong className="text-slate-200">{metrics.xg_against_avg}</strong></div>
          </div>
          <div className="bg-[#101726] border border-[#1d2a45] rounded-2xl p-4">
            <div className="text-[11px] font-bold text-slate-400">Posse Média</div>
            <div className="text-2xl font-black text-white mt-1">{metrics.possession_avg}%</div>
            <div className="text-[11px] text-slate-400 mt-1">{metrics.matches_count} jogos analisados</div>
          </div>
          <div className="bg-[#101726] border border-[#1d2a45] rounded-2xl p-4">
            <div className="text-[11px] font-bold text-slate-400">Volume de Chutes</div>
            <div className="text-2xl font-black text-white mt-1">{metrics.shots_for_avg}</div>
            <div className="text-[11px] text-slate-400 mt-1">Concede: <strong className="text-slate-200">{metrics.shots_against_avg}</strong> / jogo</div>
          </div>
        </div>
      )}

      {/* Plano de Jogo + Ameaças */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-7 bg-[#101726] border border-[#1d2a45] rounded-2xl p-5 space-y-3">
          <h3 className="text-sm font-black text-white flex items-center gap-2">
            <Target className="w-4 h-4 text-emerald-400" />
            Plano de Jogo Recomendado
          </h3>
          {gameplan.map((g, idx) => (
            <div key={idx} className={`rounded-xl border p-4 space-y-1.5 ${g.priority === 'Alta' ? 'bg-amber-500/[0.06] border-amber-500/30' : 'bg-[#0c1220] border-[#1d2a45]'}`}>
              <div className="flex items-center justify-between">
                <span className="text-[10px] font-extrabold uppercase tracking-wider text-slate-400">{g.area}</span>
                <span className={`text-[10px] font-bold px-2 py-0.5 rounded-md ${g.priority === 'Alta' ? 'bg-amber-500/20 text-amber-300' : 'bg-sky-500/20 text-sky-300'}`}>
                  {g.priority}
                </span>
              </div>
              <div className="text-xs font-extrabold text-white">{g.title}</div>
              <div className="flex items-start gap-2 text-xs text-emerald-300 pt-1">
                <ArrowRight className="w-3.5 h-3.5 shrink-0 mt-0.5" />
                <span>{g.action}</span>
              </div>
            </div>
          ))}
        </div>

        <div className="lg:col-span-5 bg-[#101726] border border-[#1d2a45] rounded-2xl p-5 space-y-3">
          <h3 className="text-sm font-black text-white flex items-center gap-2">
            <ShieldAlert className="w-4 h-4 text-amber-400" />
            Principais Ameaças do Elenco Rival
          </h3>
          <div className="space-y-2.5">
            {threats.map((t, idx) => (
              <div key={idx} className={`rounded-xl border p-3 ${t.is_key_player ? 'bg-amber-500/[0.08] border-amber-500/35' : 'bg-[#0c1220] border-[#1a253d]'}`}>
                <div className="flex items-center justify-between gap-2">
                  <div className="font-extrabold text-xs text-white truncate">
                    {t.name} <span className="font-normal text-slate-400">({t.position} • {t.age}a)</span>
                  </div>
                  {t.is_key_player && (
                    <span className="text-[10px] font-black px-2 py-0.5 rounded-md bg-amber-500/20 text-amber-300 shrink-0">Destaque</span>
                  )}
                </div>
                <div className="flex flex-wrap items-center justify-between gap-2 mt-1.5 text-[11px]">
                  <span className="text-slate-400">{t.tags.length > 0 ? t.tags.join(' • ') : 'Jogador regular'}</span>
                  <span className="font-bold text-slate-300">{t.value_text}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Últimos jogos do adversário */}
      {recent.length > 0 && (
        <div className="bg-[#101726] border border-[#1d2a45] rounded-2xl overflow-hidden">
          <div className="px-5 py-3 border-b border-[#1d2a45] text-xs font-extrabold uppercase tracking-wider text-slate-400">
            Últimos Jogos do {opp.name}
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="border-b border-[#1a243b] text-[10px] uppercase text-slate-500">
                  <th className="py-2 px-4">Data</th>
                  <th className="py-2 px-4">Jogo</th>
                  <th className="py-2 px-4 text-center">Placar</th>
                  <th className="py-2 px-4 text-center">xG</th>
                  <th className="py-2 px-4 text-center">Posse</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#162036]">
                {recent.map((m, i) => (
                  <tr key={i} className="hover:bg-[#141e33]/60">
                    <td className="py-2.5 px-4 text-slate-400">{m.date_display}</td>
                    <td className="py-2.5 px-4 text-white font-bold">
                      <span className="text-[10px] px-1.5 py-0.5 rounded bg-[#18233a] text-slate-300 mr-2">{m.venue}</span>
                      vs {m.opponent}
                    </td>
                    <td className="py-2.5 px-4 text-center">
                      <span className={`px-2 py-0.5 rounded-md border text-[11px] font-black ${outcomeStyle(m.outcome)}`}>
                        {m.outcome} {m.score_text}
                      </span>
                    </td>
                    <td className="py-2.5 px-4 text-center font-mono text-slate-300">{m.xg_for.toFixed(2)} – {m.xg_against.toFixed(2)}</td>
                    <td className="py-2.5 px-4 text-center text-slate-300 font-bold">{m.possession}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}

// =========================================================================
// 2. OTIMIZADOR DE BOLAS PARADAS (SET-PIECE STUDIO)
// =========================================================================
export function SetPiecesView({ data, loading, error, onRefresh }) {
  if (loading && !data) return <LoadingPanel title="Calculando cobradores e jogo aéreo..." subtitle="Lendo Cantos, Livres, Penáltis, Impulsão e Cabeceamento dos atletas." />;
  if (error || (data && data.ok === false)) return <ErrorPanel message={error || data?.error} onRetry={() => onRefresh(true)} />;
  if (!data) return null;

  const takers = data.takers || {};
  const atk = data.attacking_corner || [];
  const def = data.defensive_corner || { aerial_markers: [], counter_outlets: [] };

  const takerGroups = [
    { key: 'corners', label: 'Escanteios (Cantos)', icon: Crosshair },
    { key: 'free_kicks', label: 'Faltas Diretas (Livres)', icon: Flame },
    { key: 'penalties', label: 'Pênaltis', icon: Target },
    { key: 'long_throws', label: 'Arremessos Longos', icon: ArrowRight },
  ];

  return (
    <div className="space-y-5">
      <div className="bg-[#101726] border border-[#1d2a45] rounded-2xl p-5 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-emerald-400" />
            <h2 className="text-base font-black text-white">Estúdio de Bolas Paradas</h2>
            <span className="text-[11px] font-bold px-2 py-0.5 rounded-md bg-[#18233a] text-emerald-300">
              Força Aérea Top 3: {data.avg_top3_aerial}/20
            </span>
          </div>
          <p className="text-xs text-slate-300">{data.routine_tip}</p>
        </div>
        <button
          onClick={() => onRefresh(true)}
          disabled={loading}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-[#152036] hover:bg-[#1c2b48] border border-[#243559] text-xs font-bold text-slate-200 shrink-0"
        >
          <RefreshCw className={`w-3.5 h-3.5 text-emerald-400 ${loading ? 'animate-spin' : ''}`} />
          Recalcular
        </button>
      </div>

      {/* 4 Ranking Cards de Cobradores */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {takerGroups.map(g => {
          const Icon = g.icon;
          const list = takers[g.key] || [];
          return (
            <div key={g.key} className="bg-[#101726] border border-[#1d2a45] rounded-2xl p-4 space-y-3">
              <div className="flex items-center gap-2 text-xs font-extrabold text-white">
                <Icon className="w-4 h-4 text-emerald-400" />
                {g.label}
              </div>
              <div className="space-y-2">
                {list.slice(0, 3).map((p, idx) => (
                  <div key={idx} className={`p-2.5 rounded-xl border ${idx === 0 ? 'bg-emerald-500/10 border-emerald-500/35' : 'bg-[#0c1220] border-[#1a253d]'}`}>
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-extrabold text-white truncate">{idx + 1}. {p.name}</span>
                      <span className={`text-xs font-black ${idx === 0 ? 'text-emerald-300' : 'text-slate-300'}`}>{p.score}</span>
                    </div>
                    <div className="flex items-center justify-between text-[10px] text-slate-400 mt-1">
                      <span>{p.key_stat_label}: <strong className="text-slate-200">{p.key_stat_value}</strong></span>
                      <span>{p.is_starter ? 'Titular' : 'Reserva'}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          );
        })}
      </div>

      {/* Rotina Ofensiva & Defensiva de Escanteios */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-7 bg-[#101726] border border-[#1d2a45] rounded-2xl p-5 space-y-3">
          <h3 className="text-sm font-black text-white">Posicionamento Ideal — Escanteios Ofensivos (Titulares)</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            {atk.map((item, idx) => (
              <div key={idx} className="rounded-xl bg-[#0c1220] border border-[#1a253d] p-3 space-y-1">
                <div className="flex items-center justify-between text-[10px] font-bold">
                  <span className="uppercase tracking-wider text-emerald-400">{item.zone}</span>
                  <span className="text-slate-400">{item.position}</span>
                </div>
                <div className="text-xs font-extrabold text-white">{item.player}</div>
                <div className="text-[11px] text-slate-400">{item.instruction}</div>
                <div className="text-[10px] text-slate-500">{item.detail}</div>
              </div>
            ))}
          </div>
        </div>

        <div className="lg:col-span-5 bg-[#101726] border border-[#1d2a45] rounded-2xl p-5 space-y-4">
          <h3 className="text-sm font-black text-white flex items-center gap-2">
            <Shield className="w-4 h-4 text-sky-400" />
            Escanteios Defensivos
          </h3>
          <div className="space-y-2">
            <div className="text-[10px] font-extrabold uppercase tracking-wider text-sky-400">Marcação Aérea / Zona</div>
            {def.aerial_markers.map((m, i) => (
              <div key={i} className="flex items-center justify-between px-3 py-2 rounded-xl bg-[#0c1220] border border-[#1a253d] text-xs">
                <div>
                  <span className="font-bold text-white">{m.name}</span>
                  <span className="text-[11px] text-slate-400 ml-2">{m.detail}</span>
                </div>
                <span className="font-black text-sky-300">{m.score}</span>
              </div>
            ))}
          </div>
          <div className="space-y-2">
            <div className="text-[10px] font-extrabold uppercase tracking-wider text-amber-400">Ficar na Frente (Contra-Ataque)</div>
            {def.counter_outlets.map((m, i) => (
              <div key={i} className="flex items-center justify-between px-3 py-2 rounded-xl bg-[#0c1220] border border-[#1a253d] text-xs">
                <div>
                  <span className="font-bold text-white">{m.name}</span>
                  <span className="text-[11px] text-slate-400 ml-2">{m.detail}</span>
                </div>
                <span className="font-black text-amber-300">{m.score}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

// =========================================================================
// 3. COMPANHEIRO AO VIVO DE PARTIDA (LIVE MATCHDAY COMPANION)
// =========================================================================
export function LiveMatchView({ data, loading, error, onRefresh }) {
  const [autoPoll, setAutoPoll] = useState(false);

  useEffect(() => {
    if (!autoPoll) return;
    const id = setInterval(() => {
      if (!document.hidden) onRefresh(false);
    }, 10000);
    return () => clearInterval(id);
  }, [autoPoll, onRefresh]);

  if (loading && !data) return <LoadingPanel title="Verificando partida ao vivo no FM27..." subtitle="Procurando motor de jogo ativo de forma passiva." />;
  if (error || (data && data.ok === false)) return <ErrorPanel message={error || data?.error} onRetry={() => onRefresh(true)} />;

  const isLive = Boolean(data?.is_live);
  const match = data?.match || {};
  const players = data?.players_on_pitch || [];
  const advice = data?.advice || [];

  return (
    <div className="space-y-5">
      <div className="bg-[#101726] border border-[#1d2a45] rounded-2xl p-5 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className={`w-10 h-10 rounded-xl flex items-center justify-center border ${isLive ? 'bg-emerald-500/15 border-emerald-500/40 text-emerald-400' : 'bg-[#152036] border-[#243559] text-slate-400'}`}>
            <Radio className={`w-5 h-5 ${isLive ? 'animate-pulse' : ''}`} />
          </div>
          <div>
            <h2 className="text-base font-black text-white">Companheiro de Beira de Campo (Ao Vivo)</h2>
            <p className="text-xs text-slate-400">
              {isLive ? 'Partida ao vivo detectada no FM27' : 'Modo de espera — zero impacto fora de jogo'}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2.5">
          <button
            onClick={() => setAutoPoll(p => !p)}
            className={`px-3 py-2 rounded-xl text-xs font-bold border transition ${
              autoPoll
                ? 'bg-emerald-500/20 border-emerald-500/45 text-emerald-300'
                : 'bg-[#0b1120] border-[#1d2a45] text-slate-400 hover:text-white'
            }`}
          >
            {autoPoll ? 'Monitoramento Auto (10s): ON' : 'Ativar Monitoramento (10s)'}
          </button>
          <button
            onClick={() => onRefresh(true)}
            disabled={loading}
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-[#152036] hover:bg-[#1c2b48] border border-[#243559] text-xs font-bold text-slate-200"
          >
            <RefreshCw className={`w-3.5 h-3.5 text-emerald-400 ${loading ? 'animate-spin' : ''}`} />
            Atualizar
          </button>
        </div>
      </div>

      {!isLive ? (
        <div className="bg-[#101726] border border-[#1d2a45] rounded-2xl p-8 text-center space-y-3">
          <Clock className="w-8 h-8 text-slate-500 mx-auto" />
          <p className="text-sm font-bold text-white">Aguardando apito inicial no FM27</p>
          <p className="text-xs text-slate-400 max-w-lg mx-auto">{data?.message}</p>
          {data?.next_match?.opponent && (
            <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-xl bg-[#0c1220] border border-[#1d2a45] text-xs text-slate-300 mt-2">
              Próximo jogo: <strong className="text-white">{data.next_match.opponent}</strong> ({data.next_match.days_text})
            </div>
          )}
        </div>
      ) : (
        <>
          {/* Placar Ao Vivo */}
          <div className="bg-[#101726] border border-emerald-500/30 rounded-2xl p-6 text-center space-y-2">
            <span className="inline-block px-2.5 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300 text-[11px] font-black">
              AO VIVO • {match.minute}'
            </span>
            <div className="flex items-center justify-center gap-5 text-2xl font-black text-white">
              <span className="truncate max-w-[240px]">{match.home_team}</span>
              <span className="px-4 py-1.5 rounded-xl bg-[#0b1120] border border-[#1d2a45] text-emerald-300 font-mono">
                {match.home_score} – {match.away_score}
              </span>
              <span className="truncate max-w-[240px]">{match.away_team}</span>
            </div>
          </div>

          {/* Alertas de Substituição & Postura */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            <div className="lg:col-span-7 bg-[#101726] border border-[#1d2a45] rounded-2xl p-5 space-y-3">
              <h3 className="text-sm font-black text-white">Sugestões Imediatas de Beira de Campo</h3>
              {advice.map((a, idx) => (
                <div key={idx} className={`rounded-xl border p-4 space-y-1.5 ${a.priority === 'Alta' ? 'bg-amber-500/[0.07] border-amber-500/35' : 'bg-[#0c1220] border-[#1d2a45]'}`}>
                  <div className="text-xs font-extrabold text-white">{a.title}</div>
                  <div className="text-xs text-emerald-300 flex items-start gap-2">
                    <ArrowRight className="w-3.5 h-3.5 shrink-0 mt-0.5" />
                    <span>{a.action}</span>
                  </div>
                </div>
              ))}
            </div>

            <div className="lg:col-span-5 bg-[#101726] border border-[#1d2a45] rounded-2xl p-5 space-y-3">
              <h3 className="text-sm font-black text-white flex items-center gap-2">
                <Users className="w-4 h-4 text-emerald-400" />
                Atletas em Campo ({players.length})
              </h3>
              {players.length === 0 ? (
                <p className="text-xs text-slate-400">Os dados individuais por atleta aparecem assim que o primeiro lance for processado pelo motor do jogo.</p>
              ) : (
                <div className="space-y-1.5 max-h-80 overflow-y-auto pr-1">
                  {players.map((p, idx) => (
                    <div key={idx} className="flex items-center justify-between px-3 py-2 rounded-xl bg-[#0c1220] border border-[#1a253d] text-xs">
                      <div className="flex items-center gap-2 truncate">
                        <span className="font-bold text-white truncate">{p.name}</span>
                        {p.yellow_card && <span className="w-2.5 h-3.5 rounded-[2px] bg-amber-400 inline-block shrink-0" title="Cartão Amarelo" />}
                      </div>
                      <div className="flex items-center gap-3 shrink-0 font-mono">
                        <span className={p.condition < 68 ? 'text-red-400 font-bold' : 'text-slate-300'}>{p.condition}%</span>
                        {p.rating != null && <span className="px-1.5 py-0.5 rounded bg-[#18233a] text-emerald-300 font-bold">{p.rating.toFixed(1)}</span>}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
