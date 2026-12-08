import React, { useState } from 'react';
import {
  ShieldAlert, FileText, Award, TrendingUp, ArrowRight, CheckCircle2,
  AlertTriangle, Star, Activity, Users
} from 'lucide-react';

function EvolutionLineChart({ points = [] }) {
  if (!points || points.length === 0) {
    return (
      <div className="p-8 text-center text-xs text-slate-400 bg-[#0e1422] rounded-xl border border-[#1d2942]">
        Avance alguns dias/meses no save e clique em Atualizar para ver o gráfico de evolução histórica.
      </div>
    );
  }
  const w = 680;
  const h = 210;
  const padX = 36;
  const padY = 24;
  const innerW = w - padX * 2;
  const innerH = h - padY * 2;

  const getX = (i) => points.length === 1 ? w / 2 : padX + (i / (points.length - 1)) * innerW;
  const getY = (val) => padY + innerH - (Math.max(0, Math.min(100, val || 0)) / 100) * innerH;

  const pathFor = (key) => points.map((p, i) => `${i === 0 ? 'M' : 'L'} ${getX(i).toFixed(1)} ${getY(p[key]).toFixed(1)}`).join(' ');

  return (
    <div className="bg-[#0e1422] border border-[#1d2942] rounded-xl p-4 overflow-x-auto">
      <svg viewBox={`0 0 ${w} ${h}`} className="w-full min-w-[460px] h-52">
        {[20, 40, 60, 80, 100].map(v => (
          <g key={v}>
            <line x1={padX} y1={getY(v)} x2={w - padX} y2={getY(v)} stroke="#1e293b" strokeDasharray="3 3" />
            <text x={6} y={getY(v) + 4} fill="#64748b" fontSize="10">{v}%</text>
          </g>
        ))}

        {points.length > 1 && (
          <>
            <path d={pathFor('te_understanding')} fill="none" stroke="#3b82f6" strokeWidth="2" strokeDasharray="4 3" />
            <path d={pathFor('te_buy_in')} fill="none" stroke="#f59e0b" strokeWidth="2" strokeDasharray="2 3" />
            <path d={pathFor('te_overall')} fill="none" stroke="#10b981" strokeWidth="3" />
          </>
        )}

        {points.map((p, i) => (
          <g key={p.date_iso || i}>
            <circle cx={getX(i)} cy={getY(p.te_overall)} r="4.5" fill="#10b981" stroke="#0c101a" strokeWidth="2" />
            <text x={getX(i)} y={getY(p.te_overall) - 9} textAnchor="middle" fill="#6ee7b7" fontSize="10" fontWeight="bold">
              {p.te_overall}%
            </text>
            <text x={getX(i)} y={h - 4} textAnchor="middle" fill="#94a3b8" fontSize="9">
              {(p.date_display || p.date_iso || '').slice(0, 5)}
            </text>
          </g>
        ))}
      </svg>
      <div className="flex flex-wrap items-center gap-4 justify-center text-[11px] text-slate-400 mt-2">
        <span className="flex items-center gap-1.5"><span className="w-3 h-1 bg-emerald-400 inline-block rounded" /> Eficácia Geral</span>
        <span className="flex items-center gap-1.5"><span className="w-3 h-1 bg-blue-500 inline-block rounded" /> Entendimento Tático</span>
        <span className="flex items-center gap-1.5"><span className="w-3 h-1 bg-amber-400 inline-block rounded" /> Adesão (Buy-In)</span>
      </div>
    </div>
  );
}

export default function ClubManagementView({ intelligence, club }) {
  const [subTab, setSubTab] = useState('rotation');
  const [contractFilter, setContractFilter] = useState('ALL');

  const rotation = intelligence?.rotation;
  const contracts = intelligence?.contracts;
  const staff = intelligence?.staff_audit;
  const evolution = intelligence?.evolution;

  const filteredContracts = (contracts?.players || []).filter(p => {
    if (contractFilter === 'URGENT') return p.urgency === 'critical' || p.urgency === 'warning';
    if (contractFilter === 'STARTERS') return p.is_starter;
    return true;
  });

  return (
    <div className="space-y-6">
      {/* Sub-Navigation Pills */}
      <div className="bg-[#141c2e] border border-[#22304b] rounded-2xl p-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-black text-white">Gestão Executiva do Clube • {club?.name || 'Clube'}</h2>
          <p className="text-xs text-slate-400">Rotação pré-jogo, radar de contratos, auditoria da equipa técnica e evolução histórica do save.</p>
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          {[
            { id: 'rotation', label: 'Rotação', icon: ShieldAlert, badge: rotation?.at_risk_starters_count },
            { id: 'contracts', label: 'Contratos', icon: FileText, badge: (contracts?.summary?.critical_6m || 0) + (contracts?.summary?.warning_12m || 0) },
            { id: 'staff', label: 'Equipa Técnica', icon: Award, badge: staff?.weak_categories?.length || 0 },
            { id: 'evolution', label: 'Evolução', icon: TrendingUp, badge: evolution?.points_count || 0 },
          ].map(t => {
            const Icon = t.icon;
            return (
              <button
                key={t.id}
                onClick={() => setSubTab(t.id)}
                className={`flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-bold border transition ${
                  subTab === t.id
                    ? 'bg-emerald-500/15 border-emerald-500/50 text-emerald-300'
                    : 'bg-[#0e1422] border-[#1d2942] text-slate-400 hover:text-white'
                }`}
              >
                <Icon className="w-3.5 h-3.5" />
                {t.label}
                {t.badge > 0 && (
                  <span className="px-1.5 py-0.2 rounded-full text-[10px] bg-slate-800 text-slate-200">{t.badge}</span>
                )}
              </button>
            );
          })}
        </div>
      </div>

      {/* TAB 1: ROTAÇÃO PRÉ-JOGO */}
      {subTab === 'rotation' && (
        <div className="bg-[#141c2e] border border-[#22304b] rounded-2xl p-6 shadow-xl space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 pb-4 border-b border-[#22304b]">
            <div>
              <h3 className="text-base font-extrabold text-white flex items-center gap-2">
                <Activity className="w-5 h-5 text-amber-400" />
                Rotação Inteligente — Próximo Jogo: {rotation?.next_opponent || '—'}
              </h3>
              <p className="text-xs text-slate-400 mt-0.5">
                {rotation?.days_text || 'Pré-jogo'} • {rotation?.safe_starters_count ?? 0} titulares prontos • {rotation?.at_risk_starters_count ?? 0} exigem atenção física
                {rotation?.unavailable_count > 0 && ` • ${rotation.unavailable_count} indisponível(is) excluído(s)`}
              </p>
            </div>
          </div>

          {rotation?.unavailable_players?.length > 0 && (
            <div className="p-3 rounded-xl bg-[#0e1422] border border-[#1d2942] flex flex-wrap items-center gap-1.5 text-[11px]">
              <span className="text-slate-400 font-bold mr-1">Indisponíveis (ignorados na rotação):</span>
              {rotation.unavailable_players.map((up, i) => (
                <span key={i} className="px-2 py-0.5 rounded bg-slate-800/80 text-slate-300 border border-slate-700">
                  {up.name} <strong className="text-amber-300">({up.status})</strong>
                </span>
              ))}
            </div>
          )}

          {rotation?.is_matchday === false ? (
            <div className="p-5 rounded-xl bg-sky-950/25 border border-sky-500/30 text-xs text-sky-200 flex items-start gap-3">
              <Activity className="w-5 h-5 text-sky-400 shrink-0 mt-0.5" />
              <div className="space-y-1">
                <div className="font-extrabold text-white">
                  {rotation?.is_post_match_recovery ? 'Recuperação pós-jogo ativa — alertas pausados' : 'Aguardando dia de jogo para avaliar fadiga'}
                </div>
                <p className="text-slate-300 leading-relaxed">
                  {rotation?.status_message}
                </p>
              </div>
            </div>
          ) : !rotation?.alerts?.length ? (
            <div className="p-6 rounded-xl bg-emerald-950/25 border border-emerald-500/30 text-sm text-emerald-200 flex items-center gap-3">
              <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0" />
              Excelente gestão física! Nenhum dos 11 titulares apresenta fadiga crítica ou risco elevado neste dia de jogo.
            </div>
          ) : (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              {rotation.alerts.map((al, idx) => (
                <div key={idx} className="bg-[#0e1422] border border-[#1d2942] rounded-xl p-4 space-y-3">
                  <div className="flex items-center justify-between">
                    <div>
                      <span className="text-sm font-extrabold text-white">{al.starter_name}</span>
                      <span className="ml-2 text-[11px] text-slate-400">{al.position} • {al.role}</span>
                    </div>
                    <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full border ${
                      al.severity === 'Crítico'
                        ? 'bg-red-500/20 text-red-300 border-red-500/30'
                        : 'bg-amber-500/20 text-amber-300 border-amber-500/30'
                    }`}>
                      {al.severity}
                    </span>
                  </div>

                  <div className="flex items-center gap-3 text-xs">
                    <span className="px-2 py-1 rounded bg-[#161f33] text-slate-300">Condição: <strong className="text-white">{al.condition}%</strong></span>
                    <span className="px-2 py-1 rounded bg-[#161f33] text-slate-300">Fadiga: <strong className="text-amber-300">{al.fatigue}%</strong></span>
                    <span className="px-2 py-1 rounded bg-[#161f33] text-slate-300">Risco: <strong className="text-red-300">{al.injury_risk}</strong></span>
                  </div>
                  <p className="text-[11px] text-slate-400">{al.reason}</p>

                  {al.recommended_sub ? (
                    <div className="p-3 rounded-lg bg-emerald-950/30 border border-emerald-500/30 flex items-center justify-between gap-2">
                      <div>
                        <div className="text-[10px] font-bold uppercase text-emerald-400">Substituto Recomendado do Elenco</div>
                        <div className="text-xs font-extrabold text-white mt-0.5">
                          {al.recommended_sub.name} <span className="font-normal text-slate-400">({al.recommended_sub.age}a • {al.recommended_sub.position})</span>
                        </div>
                        <div className="text-[11px] text-slate-300 mt-0.5">
                          Condição: <strong className="text-emerald-300">{al.recommended_sub.condition}%</strong> • Risco: <strong>{al.recommended_sub.injury_risk}</strong> • Ritmo: {al.recommended_sub.sharpness}%
                        </div>
                      </div>
                      <ArrowRight className="w-4 h-4 text-emerald-400 shrink-0" />
                    </div>
                  ) : (
                    <div className="p-3 rounded-lg bg-amber-950/25 border border-amber-500/30 text-[11px] text-amber-200">
                      Nenhum reserva saudável natural encontrado para esta posição — considere descanso de 1 dia ou contratação no Moneyball.
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* TAB 2: RADAR DE CONTRATOS */}
      {subTab === 'contracts' && (
        <div className="bg-[#141c2e] border border-[#22304b] rounded-2xl p-6 shadow-xl space-y-5">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <div className="p-3.5 rounded-xl bg-red-950/25 border border-red-500/30">
              <div className="text-[10px] font-bold uppercase text-red-300">Crítico (≤6 meses)</div>
              <div className="text-2xl font-black text-white mt-1">{contracts?.summary?.critical_6m ?? 0}</div>
            </div>
            <div className="p-3.5 rounded-xl bg-amber-950/25 border border-amber-500/30">
              <div className="text-[10px] font-bold uppercase text-amber-300">Último Ano (7–12m)</div>
              <div className="text-2xl font-black text-white mt-1">{contracts?.summary?.warning_12m ?? 0}</div>
            </div>
            <div className="p-3.5 rounded-xl bg-blue-950/25 border border-blue-500/30">
              <div className="text-[10px] font-bold uppercase text-blue-300">Planejamento (13–24m)</div>
              <div className="text-2xl font-black text-white mt-1">{contracts?.summary?.plan_24m ?? 0}</div>
            </div>
            <div className="p-3.5 rounded-xl bg-emerald-950/25 border border-emerald-500/30">
              <div className="text-[10px] font-bold uppercase text-emerald-300">Protegidos (&gt;24m)</div>
              <div className="text-2xl font-black text-white mt-1">{contracts?.summary?.safe ?? 0}</div>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {[
              { id: 'ALL', label: `Todos (${contracts?.players?.length || 0})` },
              { id: 'URGENT', label: 'Expirando em ≤12 meses' },
              { id: 'STARTERS', label: 'Apenas Titulares' },
            ].map(f => (
              <button
                key={f.id}
                onClick={() => setContractFilter(f.id)}
                className={`px-3 py-1.5 rounded-lg text-xs font-bold border transition ${
                  contractFilter === f.id
                    ? 'bg-emerald-500/20 border-emerald-500/50 text-emerald-300'
                    : 'bg-[#0e1422] border-[#1d2942] text-slate-400 hover:text-white'
                }`}
              >
                {f.label}
              </button>
            ))}
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-[#22304b] text-[10px] uppercase text-slate-400">
                  <th className="py-2.5 px-3">Jogador</th>
                  <th className="py-2.5 px-3">Pos / Idade</th>
                  <th className="py-2.5 px-3">Expira em</th>
                  <th className="py-2.5 px-3">Salário / Valor</th>
                  <th className="py-2.5 px-3">Ação Recomendada</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1b253b]">
                {filteredContracts.map((p, idx) => (
                  <tr key={idx} className="hover:bg-[#192338]/50">
                    <td className="py-2.5 px-3 font-bold text-white">
                      {p.name}
                      {p.is_starter && <span className="ml-1.5 text-[9px] px-1.5 py-0.5 rounded bg-emerald-500/20 text-emerald-300">TIT</span>}
                    </td>
                    <td className="py-2.5 px-3 text-slate-300">{p.position} • {p.age}a</td>
                    <td className="py-2.5 px-3">
                      <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                        p.urgency === 'critical' ? 'bg-red-500/20 text-red-300'
                          : p.urgency === 'warning' ? 'bg-amber-500/20 text-amber-300'
                          : 'bg-slate-800 text-slate-300'
                      }`}>
                        {p.contract_end} ({p.urgency_label})
                      </span>
                    </td>
                    <td className="py-2.5 px-3 text-slate-300">
                      <div>{p.wage_text}</div>
                      <div className="text-[10px] text-slate-500">{p.value_text}</div>
                    </td>
                    <td className="py-2.5 px-3">
                      <span className={`font-bold ${
                        p.action_tone === 'renew' ? 'text-emerald-300'
                          : p.action_tone === 'sell' ? 'text-amber-300'
                          : p.action_tone === 'release' ? 'text-red-300'
                          : 'text-slate-300'
                      }`}>
                        {p.recommended_action}
                      </span>
                      <div className="text-[10px] text-slate-500 max-w-xs">{p.note}</div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 3: AUDITORIA DA EQUIPA TÉCNICA */}
      {subTab === 'staff' && (
        <div className="bg-[#141c2e] border border-[#22304b] rounded-2xl p-6 shadow-xl space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-[#22304b]">
            <div>
              <h3 className="text-base font-extrabold text-white flex items-center gap-2">
                <Award className="w-5 h-5 text-emerald-400" />
                Auditoria dos Preparadores (9 Categorias Oficiais do FM27)
              </h3>
              <p className="text-xs text-slate-400 mt-0.5">
                Média geral da equipa técnica: <strong className="text-emerald-300">{staff?.average_stars?.toFixed(2) || '—'} ★</strong>
              </p>
            </div>
            {staff?.weak_categories?.length > 0 && (
              <span className="px-3 py-1.5 rounded-xl bg-amber-500/15 border border-amber-500/30 text-amber-300 text-xs font-bold">
                Prioridade de contratação: {staff.weak_categories.join(', ')}
              </span>
            )}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-3.5">
            {(staff?.categories || []).map(cat => (
              <div key={cat.key} className="p-4 rounded-xl bg-[#0e1422] border border-[#1d2942] space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-extrabold text-white">{cat.label}</span>
                  <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                    cat.workload_tone === 'ok' ? 'bg-emerald-500/15 text-emerald-300'
                      : cat.workload_tone === 'warn' ? 'bg-amber-500/15 text-amber-300'
                      : 'bg-red-500/20 text-red-300'
                  }`}>
                    Carga: {cat.workload_label}
                  </span>
                </div>
                <div className="flex items-center gap-1">
                  {[1, 2, 3, 4, 5].map(s => (
                    <Star
                      key={s}
                      className={`w-4 h-4 ${
                        (cat.stars || 0) >= s ? 'text-amber-400 fill-amber-400'
                          : (cat.stars || 0) >= s - 0.5 ? 'text-amber-400/70 fill-amber-400/40'
                          : 'text-slate-700'
                      }`}
                    />
                  ))}
                  <span className="ml-1.5 text-xs font-black text-white">{cat.stars != null ? `${cat.stars.toFixed(1)}★` : '—'}</span>
                </div>
                <div className="text-[10px] text-slate-400">{cat.focus}</div>
                <div className="text-[11px] text-slate-300 pt-1 border-t border-[#1d2942]">{cat.advice}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB 4: EVOLUÇÃO DO SAVE */}
      {subTab === 'evolution' && (
        <div className="bg-[#141c2e] border border-[#22304b] rounded-2xl p-6 shadow-xl space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h3 className="text-base font-extrabold text-white flex items-center gap-2">
                <TrendingUp className="w-5 h-5 text-emerald-400" />
                Curva de Evolução no Save ({evolution?.points_count || 0} registro(s))
              </h3>
              <p className="text-xs text-slate-400">
                Cada vez que você abre o app em uma nova data do FM27, registramos a Eficácia Tática e a soma de atributos dos titulares.
              </p>
            </div>
            {evolution?.deltas && (
              <div className="flex items-center gap-2 text-xs">
                <span className={`px-2.5 py-1 rounded-lg font-bold ${evolution.deltas.te_overall >= 0 ? 'bg-emerald-500/15 text-emerald-300' : 'bg-red-500/15 text-red-300'}`}>
                  Eficácia: {evolution.deltas.te_overall >= 0 ? '+' : ''}{evolution.deltas.te_overall}%
                </span>
                <span className={`px-2.5 py-1 rounded-lg font-bold ${evolution.deltas.te_understanding >= 0 ? 'bg-blue-500/15 text-blue-300' : 'bg-red-500/15 text-red-300'}`}>
                  Entendimento: {evolution.deltas.te_understanding >= 0 ? '+' : ''}{evolution.deltas.te_understanding}%
                </span>
              </div>
            )}
          </div>

          <EvolutionLineChart points={evolution?.points || []} />

          {evolution?.top_improvers?.length > 0 && (
            <div className="pt-2">
              <h4 className="text-xs font-extrabold uppercase tracking-wider text-slate-400 mb-2.5">
                Evolução de Atributos dos Titulares no Período
              </h4>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
                {evolution.top_improvers.map(imp => (
                  <div key={imp.name} className="p-3 rounded-xl bg-[#0e1422] border border-[#1d2942] flex items-center justify-between">
                    <span className="text-xs font-bold text-white truncate">{imp.name}</span>
                    <span className={`text-xs font-black ${imp.delta_points > 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                      {imp.delta_points > 0 ? `+${imp.delta_points}` : imp.delta_points} pts
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
