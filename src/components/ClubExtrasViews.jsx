import React from 'react';
import {
  RefreshCw, AlertTriangle, Wallet, TrendingUp, ArrowRight, GraduationCap,
  HeartHandshake, Users, ShieldCheck, CheckCircle2, Flame, Sparkles
} from 'lucide-react';

function fmtMoney(v) {
  if (v == null || v === 0) return '€0';
  const abs = Math.abs(v);
  const sign = v < 0 ? '-' : '';
  if (abs >= 1_000_000) return `${sign}€${(abs / 1_000_000).toFixed(1)}M`;
  if (abs >= 1_000) return `${sign}€${Math.round(abs / 1_000)}m`;
  return `${sign}€${abs}`;
}

function LoadingBox({ title, subtitle }) {
  return (
    <div className="bg-[#101726] border border-[#1d2a45] rounded-2xl p-10 text-center space-y-2.5">
      <RefreshCw className="w-6 h-6 text-emerald-400 animate-spin mx-auto" />
      <p className="text-sm font-bold text-white">{title}</p>
      <p className="text-xs text-slate-400">{subtitle}</p>
    </div>
  );
}

function ErrorBox({ message, onRetry }) {
  return (
    <div className="bg-[#101726] border border-red-500/30 rounded-2xl p-8 text-center space-y-3">
      <AlertTriangle className="w-6 h-6 text-red-400 mx-auto" />
      <p className="text-sm font-bold text-white">{message || 'Erro ao carregar dados do FM27.'}</p>
      <button onClick={onRetry} className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-xs font-black">
        <RefreshCw className="w-3.5 h-3.5" /> Tentar novamente
      </button>
    </div>
  );
}

// =========================================================================
// 4. PLANEJADOR DE JANELA DE TRANSFERÊNCIAS (WINDOW PLANNER)
// =========================================================================
export function WindowPlannerView({ data, loading, error, onRefresh }) {
  if (loading && !data) return <LoadingBox title="Montando plano estratégico da janela..." subtitle="Cruzando orçamento, folha livre, contratos, excessos e carências." />;
  if (error || (data && data.ok === false)) return <ErrorBox message={error || data?.error} onRetry={() => onRefresh(true)} />;
  if (!data) return null;

  const fin = data.finances || {};
  const balance = data.position_balance || [];
  const sells = data.sell_candidates || [];
  const reinvest = data.reinvestment_plan || [];

  return (
    <div className="space-y-5">
      {/* Header + 4 KPIs Financeiros */}
      <div className="flex items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-black text-white">Planejador de Janela de Transferências</h2>
          <p className="text-xs text-slate-400">Simulação real de caixa: quem negociar, quanto entra e onde reinvestir.</p>
        </div>
        <button
          onClick={() => onRefresh(true)}
          disabled={loading}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-[#152036] hover:bg-[#1c2b48] border border-[#243559] text-xs font-bold text-slate-200"
        >
          <RefreshCw className={`w-3.5 h-3.5 text-emerald-400 ${loading ? 'animate-spin' : ''}`} />
          Atualizar
        </button>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-[#101726] border border-[#1d2a45] rounded-2xl p-4">
          <div className="text-[11px] font-bold text-slate-400 flex items-center justify-between">
            <span>Orçamento Atual</span>
            <Wallet className="w-4 h-4 text-slate-400" />
          </div>
          <div className="text-2xl font-black text-white mt-1.5">{fmtMoney(fin.transfer_budget)}</div>
          <div className="text-[11px] text-slate-400 mt-1">Folha livre: {fmtMoney(fin.remaining_wage)}/sem</div>
        </div>
        <div className="bg-[#101726] border border-[#1d2a45] rounded-2xl p-4">
          <div className="text-[11px] font-bold text-slate-400 flex items-center justify-between">
            <span>Receita Estimada (Top 5)</span>
            <TrendingUp className="w-4 h-4 text-emerald-400" />
          </div>
          <div className="text-2xl font-black text-emerald-300 mt-1.5">+{fmtMoney(fin.potential_sales_revenue)}</div>
          <div className="text-[11px] text-slate-400 mt-1">Alívio salarial: +{fmtMoney(fin.potential_wage_freed)}/sem</div>
        </div>
        <div className="bg-[#101726] border border-emerald-500/35 rounded-2xl p-4">
          <div className="text-[11px] font-bold text-emerald-300">Orçamento Projetado</div>
          <div className="text-2xl font-black text-white mt-1.5">{fmtMoney(fin.projected_transfer_budget)}</div>
          <div className="text-[11px] text-slate-400 mt-1">Considerando 80% de retenção</div>
        </div>
        <div className="bg-[#101726] border border-[#1d2a45] rounded-2xl p-4">
          <div className="text-[11px] font-bold text-slate-400">Folha Livre Projetada</div>
          <div className="text-2xl font-black text-sky-300 mt-1.5">{fmtMoney(fin.projected_remaining_wage)}</div>
          <div className="text-[11px] text-slate-400 mt-1">por semana após saídas</div>
        </div>
      </div>

      {/* Candidatos a Venda + Reinvestimento */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-7 bg-[#101726] border border-[#1d2a45] rounded-2xl p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-black text-white">Candidatos a Venda / Alívio de Folha</h3>
            <span className="text-[11px] text-slate-400">{sells.length} sugerido(s)</span>
          </div>
          {sells.length === 0 ? (
            <div className="p-4 rounded-xl bg-emerald-500/10 border border-emerald-500/25 text-xs text-emerald-200 flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
              Elenco enxuto e bem balanceado — nenhum excedente evidente para venda obrigatória.
            </div>
          ) : (
            <div className="space-y-2.5">
              {sells.map((c, idx) => (
                <div key={idx} className="rounded-xl bg-[#0c1220] border border-[#1a253d] p-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-2.5">
                  <div className="space-y-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-extrabold text-white truncate">{c.name}</span>
                      <span className="text-[11px] text-slate-400">{c.position} • {c.age}a</span>
                    </div>
                    <div className="text-[11px] text-slate-400">{c.reasons.join(' • ')}</div>
                  </div>
                  <div className="flex items-center gap-3 shrink-0">
                    <div className="text-right">
                      <div className="text-xs font-black text-emerald-300">{c.estimated_fee > 0 ? fmtMoney(c.estimated_fee) : c.value_text}</div>
                      <div className="text-[10px] text-slate-500">{c.wage_text}</div>
                    </div>
                    <span className="text-[10px] font-bold px-2.5 py-1 rounded-lg bg-amber-500/15 text-amber-300 border border-amber-500/30">
                      {c.action}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="lg:col-span-5 space-y-5">
          <div className="bg-[#101726] border border-[#1d2a45] rounded-2xl p-5 space-y-3">
            <h3 className="text-sm font-black text-white flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-emerald-400" />
              Onde Reinvestir o Caixa
            </h3>
            {reinvest.map((r, idx) => (
              <div key={idx} className="rounded-xl bg-[#0c1220] border border-[#1a253d] p-3.5 space-y-1">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-extrabold text-white">{idx + 1}. {r.label}</span>
                  <span className="text-xs font-black text-emerald-300">{fmtMoney(r.allocated_budget)}</span>
                </div>
                <div className="text-[11px] text-slate-400">{r.reason}</div>
                <div className="text-[11px] text-sky-300 flex items-start gap-1.5 pt-1">
                  <ArrowRight className="w-3.5 h-3.5 shrink-0 mt-0.5" />
                  <span>{r.tip}</span>
                </div>
              </div>
            ))}
          </div>

          <div className="bg-[#101726] border border-[#1d2a45] rounded-2xl p-5 space-y-2.5">
            <h3 className="text-xs font-extrabold uppercase tracking-wider text-slate-400">Balanço por Setor</h3>
            <div className="grid grid-cols-2 gap-2">
              {balance.map((b) => (
                <div key={b.group} className="rounded-xl bg-[#0c1220] border border-[#1a253d] px-3 py-2 flex items-center justify-between text-xs">
                  <div>
                    <div className="font-bold text-white">{b.label}</div>
                    <div className="text-[10px] text-slate-500">{b.count}/{b.ideal} • {b.avg_age}a</div>
                  </div>
                  <span className={`text-[10px] font-bold px-2 py-0.5 rounded-md ${
                    b.status === 'Carência' ? 'bg-red-500/20 text-red-300' :
                    b.status === 'Excesso' ? 'bg-amber-500/20 text-amber-300' :
                    'bg-emerald-500/15 text-emerald-300'
                  }`}>
                    {b.status}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

// =========================================================================
// 5. CENTRAL DA BASE & EMPRÉSTIMOS (WONDERKID & LOAN HUB)
// =========================================================================
export function YouthLoansView({ data, loading, error, onRefresh }) {
  if (loading && !data) return <LoadingBox title="Carregando Central da Base & Empréstimos..." subtitle="Lendo promessas, jovens precisando de atenção e atletas emprestados." />;
  if (error || (data && data.ok === false)) return <ErrorBox message={error || data?.error} onRetry={() => onRefresh(true)} />;
  if (!data) return null;

  const s = data.summary || {};
  const loaned = data.loaned_players || [];
  const wonderkids = data.wonderkids || [];
  const attention = data.needs_attention || [];

  return (
    <div className="space-y-5">
      <div className="bg-[#101726] border border-[#1d2a45] rounded-2xl p-5 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-emerald-500/15 border border-emerald-500/35 flex items-center justify-center text-emerald-400">
            <GraduationCap className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-base font-black text-white">Central da Base & Empréstimos</h2>
            <p className="text-xs text-slate-400">
              {s.wonderkids_count ?? 0} promessas monitoradas • {s.loaned_out_count ?? 0} emprestados
              {data.days_until_youth_intake != null ? ` • Próxima fornada em ${data.days_until_youth_intake} dias` : ''}
            </p>
          </div>
        </div>
        <button
          onClick={() => onRefresh(true)}
          disabled={loading}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-[#152036] hover:bg-[#1c2b48] border border-[#243559] text-xs font-bold text-slate-200"
        >
          <RefreshCw className={`w-3.5 h-3.5 text-emerald-400 ${loading ? 'animate-spin' : ''}`} />
          Atualizar
        </button>
      </div>

      {/* Emprestados */}
      <div className="bg-[#101726] border border-[#1d2a45] rounded-2xl overflow-hidden">
        <div className="px-5 py-3.5 border-b border-[#1d2a45] flex items-center justify-between">
          <h3 className="text-sm font-black text-white">Jogadores Emprestados ({loaned.length})</h3>
          <span className="text-[11px] text-slate-400">Acompanhamento de minutos e nota média</span>
        </div>
        {loaned.length === 0 ? (
          <div className="p-6 text-xs text-slate-400">Nenhum jogador emprestado no momento.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="border-b border-[#1a243b] text-[10px] uppercase text-slate-500">
                  <th className="py-2.5 px-4">Jogador</th>
                  <th className="py-2.5 px-4">Clube Destino</th>
                  <th className="py-2.5 px-4 text-center">Jogos / G / A</th>
                  <th className="py-2.5 px-4 text-center">Nota</th>
                  <th className="py-2.5 px-4">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#162036]">
                {loaned.map((p, idx) => (
                  <tr key={idx} className="hover:bg-[#141e33]/60">
                    <td className="py-2.5 px-4">
                      <div className="font-bold text-white">{p.name}</div>
                      <div className="text-[11px] text-slate-400">{p.position} • {p.age}a • {p.value_text}</div>
                    </td>
                    <td className="py-2.5 px-4 text-slate-300 font-semibold">{p.loan_club}</td>
                    <td className="py-2.5 px-4 text-center text-slate-200 font-mono">
                      {p.appearances} / {p.goals} / {p.assists}
                    </td>
                    <td className="py-2.5 px-4 text-center font-black text-emerald-300">
                      {p.avg_rating ? p.avg_rating.toFixed(2) : '—'}
                    </td>
                    <td className="py-2.5 px-4">
                      <span className={`text-[10px] font-bold px-2 py-0.5 rounded-md ${
                        p.tone === 'good' ? 'bg-emerald-500/20 text-emerald-300' :
                        p.tone === 'alert' ? 'bg-red-500/20 text-red-300' :
                        p.tone === 'warn' ? 'bg-amber-500/20 text-amber-300' :
                        'bg-slate-800 text-slate-300'
                      }`}>
                        {p.verdict}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Promessas & Jovens Precisando de Atenção */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="bg-[#101726] border border-[#1d2a45] rounded-2xl p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-black text-white flex items-center gap-2">
              <Flame className="w-4 h-4 text-emerald-400" />
              Promessas para Ficar de Olho ({wonderkids.length})
            </h3>
            <span className="text-[11px] text-emerald-300 font-bold">{s.ready_to_promote_count ?? 0} pronto(s) p/ subir</span>
          </div>
          <div className="space-y-2 max-h-96 overflow-y-auto pr-1">
            {wonderkids.map((w, idx) => (
              <div key={idx} className={`rounded-xl border p-3 space-y-1 ${w.ready_for_first_team ? 'bg-emerald-500/[0.07] border-emerald-500/30' : 'bg-[#0c1220] border-[#1a253d]'}`}>
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-extrabold text-white">{w.name} <span className="font-normal text-slate-400">({w.position} • {w.age}a)</span></span>
                  <span className="text-[11px] font-bold text-slate-300">{w.value_text}</span>
                </div>
                <div className="flex items-center justify-between text-[11px]">
                  <span className={w.ready_for_first_team ? 'text-emerald-300 font-semibold' : 'text-slate-400'}>{w.recommendation}</span>
                  {w.core_avg && <span className="text-slate-400">Média base: <strong className="text-white">{w.core_avg}</strong></span>}
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-[#101726] border border-[#1d2a45] rounded-2xl p-5 space-y-3">
          <h3 className="text-sm font-black text-white flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-amber-400" />
            Jovens Precisando de Atenção ({attention.length})
          </h3>
          {attention.length === 0 ? (
            <p className="text-xs text-emerald-300">Nenhum jovem em estagnação ou alerta de desenvolvimento.</p>
          ) : (
            <div className="space-y-2 max-h-96 overflow-y-auto pr-1">
              {attention.map((a, idx) => (
                <div key={idx} className="rounded-xl bg-[#0c1220] border border-amber-500/25 p-3 space-y-1">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-extrabold text-white">{a.name} <span className="font-normal text-slate-400">({a.position} • {a.age}a)</span></span>
                    <span className="text-[11px] text-amber-300 font-bold">Moral: {a.morale}</span>
                  </div>
                  <div className="text-[11px] text-slate-400">{a.recommendation} • {a.value_text}</div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

// =========================================================================
// 6. TERMÔMETRO DO VESTIÁRIO & HIERARQUIA (SQUAD DYNAMICS)
// =========================================================================
export function DressingRoomView({ data, loading, error, onRefresh }) {
  if (loading && !data) return <LoadingBox title="Medindo temperatura do vestiário..." subtitle="Lendo ambiente, apoio ao treinador, líderes, moral e promessas." />;
  if (error || (data && data.ok === false)) return <ErrorBox message={error || data?.error} onRetry={() => onRefresh(true)} />;
  if (!data) return null;

  const g = data.gauges || {};
  const sup = data.manager_support_split || {};
  const fb = data.feedback || { positive: [], negative: [] };
  const leaders = data.leaders || [];
  const alerts = data.alerts || [];

  const gaugeList = [
    { key: 'atmosphere', title: 'Ambiente do Vestiário', obj: g.atmosphere },
    { key: 'support', title: 'Apoio ao Treinador', obj: g.support },
    { key: 'cohesion', title: 'Coesão de Jogo', obj: g.cohesion },
  ];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-emerald-500/15 border border-emerald-500/35 flex items-center justify-center text-emerald-400">
            <HeartHandshake className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-base font-black text-white">Termômetro do Vestiário & Hierarquia</h2>
            <p className="text-xs text-slate-400">
              Capitão: <strong className="text-white">{data.captain}</strong> • Apoio: <strong className="text-emerald-300">{sup.supportive}</strong> pró / <strong className="text-slate-200">{sup.neutral}</strong> neutros / <strong className="text-red-300">{sup.opposing}</strong> contra
            </p>
          </div>
        </div>
        <button
          onClick={() => onRefresh(true)}
          disabled={loading}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-[#152036] hover:bg-[#1c2b48] border border-[#243559] text-xs font-bold text-slate-200"
        >
          <RefreshCw className={`w-3.5 h-3.5 text-emerald-400 ${loading ? 'animate-spin' : ''}`} />
          Atualizar
        </button>
      </div>

      {/* 3 Gauges Dinâmicos */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {gaugeList.map(item => {
          const score = item.obj?.score;
          const pct = Math.max(0, Math.min(100, score ?? 50));
          const barColor = pct >= 65 ? 'bg-emerald-400' : pct >= 48 ? 'bg-amber-400' : 'bg-red-500';
          return (
            <div key={item.key} className="bg-[#101726] border border-[#1d2a45] rounded-2xl p-4 space-y-2">
              <div className="flex items-center justify-between text-xs">
                <span className="font-bold text-slate-400">{item.title}</span>
                <span className="font-black text-white">{score != null ? `${score}/100` : '—'}</span>
              </div>
              <div className="h-2 rounded-full bg-slate-800 overflow-hidden">
                <div className={`h-full rounded-full ${barColor}`} style={{ width: `${pct}%` }} />
              </div>
              <div className="text-xs font-extrabold text-emerald-300">{item.obj?.label || '—'}</div>
              {item.obj?.description && <p className="text-[11px] text-slate-400 leading-relaxed">{item.obj.description}</p>}
            </div>
          );
        })}
      </div>

      {/* Alertas de Crise + Líderes do Vestiário */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-7 bg-[#101726] border border-[#1d2a45] rounded-2xl p-5 space-y-3">
          <h3 className="text-sm font-black text-white flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-amber-400" />
            Pontos de Atenção (Moral, Tempo de Jogo e Promessas)
          </h3>
          {alerts.length === 0 ? (
            <div className="p-4 rounded-xl bg-emerald-500/10 border border-emerald-500/25 text-xs text-emerald-200 flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 text-emerald-400 shrink-0" />
              Vestiário tranquilo! Nenhum jogador com moral crítica, insatisfação por minutos ou promessa em risco.
            </div>
          ) : (
            <div className="space-y-2.5">
              {alerts.map((al, idx) => (
                <div key={idx} className={`rounded-xl border p-3.5 space-y-1.5 ${al.severity === 'Crítico' ? 'bg-red-500/[0.08] border-red-500/35' : 'bg-[#0c1220] border-[#1a253d]'}`}>
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-extrabold text-white">{al.player} <span className="font-normal text-slate-400">({al.hierarchy})</span></span>
                    <span className={`text-[10px] font-bold px-2 py-0.5 rounded-md ${
                      al.severity === 'Crítico' ? 'bg-red-500/20 text-red-300' :
                      al.severity === 'Alta' ? 'bg-amber-500/20 text-amber-300' :
                      'bg-sky-500/20 text-sky-300'
                    }`}>
                      {al.severity}
                    </span>
                  </div>
                  <div className="text-[11px] text-slate-300">{al.reasons.join(' • ')}</div>
                  <div className="text-[11px] text-emerald-300 flex items-start gap-1.5 pt-1">
                    <ArrowRight className="w-3.5 h-3.5 shrink-0 mt-0.5" />
                    <span>{al.action}</span>
                  </div>
                </div>
              ))}
            </div>
          )}

          {(fb.positive.length > 0 || fb.negative.length > 0) && (
            <div className="pt-3 border-t border-[#1d2a45] space-y-2">
              <div className="text-[10px] font-extrabold uppercase tracking-wider text-slate-400">Leitura Oficial do Vestiário (FM27)</div>
              {fb.positive.map((t, i) => (
                <p key={`p${i}`} className="text-xs text-emerald-200/90 bg-emerald-500/[0.06] border border-emerald-500/20 rounded-lg px-3 py-2">{t}</p>
              ))}
              {fb.negative.map((t, i) => (
                <p key={`n${i}`} className="text-xs text-red-200/90 bg-red-500/[0.06] border border-red-500/20 rounded-lg px-3 py-2">{t}</p>
              ))}
            </div>
          )}
        </div>

        <div className="lg:col-span-5 bg-[#101726] border border-[#1d2a45] rounded-2xl p-5 space-y-3">
          <h3 className="text-sm font-black text-white flex items-center gap-2">
            <Users className="w-4 h-4 text-emerald-400" />
            Líderes & Jogadores Mais Influentes
          </h3>
          <div className="space-y-2">
            {leaders.map((l, idx) => (
              <div key={idx} className="rounded-xl bg-[#0c1220] border border-[#1a253d] px-3 py-2.5 flex items-center justify-between gap-2 text-xs">
                <div className="min-w-0">
                  <div className="font-extrabold text-white truncate">
                    {l.name}
                    {l.is_captain && <span className="ml-1.5 text-[10px] px-1.5 py-0.5 rounded bg-amber-500/20 text-amber-300">C</span>}
                    {l.is_vice_captain && <span className="ml-1.5 text-[10px] px-1.5 py-0.5 rounded bg-slate-700 text-slate-200">VC</span>}
                  </div>
                  <div className="text-[11px] text-slate-400 truncate">{l.hierarchy} • {l.playing_time}</div>
                </div>
                <span className="text-[11px] font-bold text-emerald-300 shrink-0">{l.morale_label}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
