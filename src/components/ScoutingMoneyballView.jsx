import React, { useState } from 'react';
import {
  Search, Sparkles, DollarSign, TrendingUp, Filter, RefreshCw,
  AlertTriangle, Shield, Award, Clock, CheckCircle2, Info, Users, ArrowLeftRight, X
} from 'lucide-react';

const POS_FILTERS = [
  { id: 'ALL', label: 'Todas Posições' },
  { id: 'GR', label: 'GR' },
  { id: 'ZAG', label: 'Zagueiro' },
  { id: 'LAT', label: 'Lateral / Ala' },
  { id: 'VOL', label: 'Volante' },
  { id: 'MEI', label: 'Meia' },
  { id: 'PON', label: 'Ponta / Extremo' },
  { id: 'ATA', label: 'Atacante' },
];

const CAT_FILTERS = [
  { id: 'ALL', label: 'Todos Perfis' },
  { id: 'moneyball', label: '💎 Achados Moneyball' },
  { id: 'wonderkid', label: '🌱 Jovens (≤23)' },
  { id: 'upgrade', label: '⭐ Upgrade Titular' },
  { id: 'expiring', label: '⏳ Fim de Contrato' },
];

export default function ScoutingMoneyballView({ club, squad = [] }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [posFilter, setPosFilter] = useState('ALL');
  const [catFilter, setCatFilter] = useState('ALL');
  const [onlyAffordable, setOnlyAffordable] = useState(false);
  const [maxAge, setMaxAge] = useState(35);
  const [searchText, setSearchText] = useState('');
  const [compareTarget, setCompareTarget] = useState(null);
  const [compareStarterIdx, setCompareStarterIdx] = useState(0);

  const starters = (squad || []).filter(p => p.is_starter);
  const findMatchingStarter = (cand) => {
    if (!starters.length) return null;
    const pg = cand?.pos_group;
    const match = starters.find(st => {
      const s = (st.starter_ip_pos || st.natural_position || st.position || '').toUpperCase();
      if (pg === 'GR') return s.includes('GR') || s.includes('GK');
      if (pg === 'ZAG') return s.includes('D (C') || s.includes('DC');
      if (pg === 'LAT') return s.includes('D (D') || s.includes('D (E') || s.includes('DA');
      if (pg === 'VOL') return s.includes('MD') || s.includes('DM');
      if (pg === 'MEI') return s.includes('M (C') || s.includes('MO (C');
      if (pg === 'PON') return s.includes('MO (D') || s.includes('MO (E') || s.includes('M (D') || s.includes('M (E');
      if (pg === 'ATA') return s.includes('PL') || s.includes('ST');
      return false;
    });
    return match || starters[0];
  };

  const openComparator = (cand) => {
    const defStarter = findMatchingStarter(cand);
    const idx = defStarter ? starters.findIndex(s => s.name === defStarter.name) : 0;
    setCompareStarterIdx(Math.max(0, idx));
    setCompareTarget(cand);
  };

  const handleScan = async () => {
    setLoading(true);
    try {
      const res = await fetch('/api/scouting/scan?limit=150').then(r => r.json());
      setData(res);
    } catch (e) {
      setData({ ok: false, error: 'Erro ao conectar com o servidor local: ' + e.message });
    } finally {
      setLoading(false);
    }
  };

  const candidates = (data?.candidates || []).filter(c => {
    if (posFilter !== 'ALL' && !(c.pos_groups || [c.pos_group]).includes(posFilter)) return false;
    if (catFilter === 'moneyball' && !c.tags?.includes('Moneyball') && c.category !== 'moneyball') return false;
    if (catFilter === 'wonderkid' && c.age > 23) return false;
    if (catFilter === 'upgrade' && !c.tags?.includes('Upgrade Titular') && c.category !== 'upgrade') return false;
    if (catFilter === 'expiring' && !(c.months_left !== null && c.months_left <= 12) && c.budget_status !== 'free') return false;
    if (onlyAffordable && !['within', 'free'].includes(c.budget_status)) return false;
    if (c.age > maxAge) return false;
    if (searchText.trim()) {
      const q = searchText.trim().toLowerCase();
      if (
        !c.name.toLowerCase().includes(q) &&
        !c.club.toLowerCase().includes(q) &&
        !c.position.toLowerCase().includes(q)
      ) return false;
    }
    return true;
  });

  const budgetBadge = (status, label) => {
    switch (status) {
      case 'free':
        return 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40';
      case 'within':
        return 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30';
      case 'stretch':
        return 'bg-amber-500/15 text-amber-300 border-amber-500/30';
      default:
        return 'bg-slate-800/80 text-slate-400 border-slate-700';
    }
  };

  return (
    <div className="space-y-6">
      {/* Hero Header & Trigger */}
      <div className="bg-[#161d2f] border border-[#232f48] rounded-2xl p-6 shadow-xl">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 pb-5 border-b border-[#232f48]">
          <div>
            <div className="flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-emerald-400" />
              <span className="text-[10px] font-bold uppercase tracking-wider text-emerald-400">
                Scouting Analítico • Motor Moneyball ao Vivo
              </span>
            </div>
            <h2 className="text-xl font-extrabold text-white mt-1">
              Transferências & Observações • {club?.name || 'Clube'}
            </h2>
            <p className="text-xs text-slate-400 mt-1 max-w-2xl">
              Analisa os jogadores da Base de Dados do seu save e cruza atributos reais, adequação tática oficial do FM27,
              idade e preço/contrato para encontrar contratações com o melhor custo-benefício para o seu estilo de jogo.
            </p>
          </div>

          <button
            onClick={handleScan}
            disabled={loading}
            className="shrink-0 flex items-center gap-2 px-5 py-3 rounded-xl bg-emerald-500 hover:bg-emerald-400 disabled:opacity-50 text-slate-950 font-extrabold text-xs transition shadow-lg"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            {loading ? 'Analisando Base do FM27...' : data?.ok ? 'Re-escanear Base do Save' : 'Analisar Base do Save'}
          </button>
        </div>

        {/* Tip about in-game filtering */}
        <div className="mt-4 p-3.5 rounded-xl bg-blue-950/30 border border-blue-500/30 flex items-start gap-2.5 text-xs text-blue-200">
          <Info className="w-4 h-4 text-blue-400 shrink-0 mt-0.5" />
          <div>
            <span className="font-bold">Como funciona (100% seguro, zero impacto no jogo):</span> deixe a tela{' '}
            <span className="font-bold text-white">Recrutamento → Base de dados de jogadores</span> aberta no FM27 e clique em{' '}
            <span className="font-bold text-emerald-300">Analisar Base do Save</span>. Dica: se você aplicar filtros lá dentro do FM27
            (ex: <em>Valor ≤ €15M</em>, <em>Contrato expirando</em> ou <em>Idade ≤ 23</em>), o Moneyball analisa exatamente essa seleção!
          </div>
        </div>

        {/* Style & Budgets Summary */}
        {data && (
          <div className="grid grid-cols-1 md:grid-cols-4 gap-3 mt-5">
            <div className="p-3.5 rounded-xl bg-[#0f1422] border border-[#1e283d]">
              <div className="text-[10px] uppercase font-bold text-slate-400">DNA Tático Detectado</div>
              <div className="text-sm font-extrabold text-emerald-300 mt-1">{data.style?.label || '—'}</div>
              <div className="text-[10px] text-slate-400 mt-1 line-clamp-2">{data.style?.summary}</div>
            </div>
            <div className="p-3.5 rounded-xl bg-[#0f1422] border border-[#1e283d]">
              <div className="text-[10px] uppercase font-bold text-slate-400">Orçamento de Transferências</div>
              <div className="text-lg font-black text-white mt-1">{data.budgets?.transfer_budget_text || '—'}</div>
              <div className="text-[10px] text-slate-400">Folha livre: {data.budgets?.remaining_wage_text || '—'}</div>
            </div>
            <div className="p-3.5 rounded-xl bg-[#0f1422] border border-[#1e283d]">
              <div className="text-[10px] uppercase font-bold text-slate-400">Base Lida no Save</div>
              <div className="text-lg font-black text-blue-300 mt-1">
                {data.total_in_database ? data.total_in_database.toLocaleString('pt-BR') : 0} jogadores
              </div>
              <div className="text-[10px] text-slate-400">
                Triados: {data.scanned_count || 0} • Análise profunda: {data.analyzed_deep_count || 0} ({data.elapsed_seconds || 0}s)
              </div>
            </div>
            <div className="p-3.5 rounded-xl bg-[#0f1422] border border-[#1e283d]">
              <div className="text-[10px] uppercase font-bold text-slate-400">Carências Prioritárias</div>
              <div className="flex flex-wrap gap-1 mt-1.5">
                {(data.squad_needs || []).filter(n => n.urgency >= 16).slice(0, 4).map(n => (
                  <button
                    key={n.pos_group}
                    onClick={() => setPosFilter(n.pos_group)}
                    className="px-2 py-0.5 rounded-md text-[10px] font-bold bg-amber-500/20 text-amber-300 border border-amber-500/30 hover:bg-amber-500/30 transition"
                    title={n.reason}
                  >
                    {n.label}
                  </button>
                ))}
                {(data.squad_needs || []).filter(n => n.urgency >= 16).length === 0 && (
                  <span className="text-xs text-emerald-300 font-semibold">Elenco equilibrado</span>
                )}
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Warning / Needs Screen */}
      {data && !data.ok && (
        <div className="p-4 rounded-xl bg-amber-950/40 border border-amber-500/40 text-amber-200 text-xs font-semibold flex items-center gap-3">
          <AlertTriangle className="w-5 h-5 text-amber-400 shrink-0" />
          <span>{data.error}</span>
        </div>
      )}

      {/* Squad Needs Breakdown */}
      {data?.squad_needs?.length > 0 && (
        <div className="bg-[#161d2f] border border-[#232f48] rounded-2xl p-5 shadow-xl">
          <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3">
            <Shield className="w-4 h-4 text-amber-400" />
            Raio-X de Carências do Elenco (clique num setor para filtrar)
          </h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5">
            {data.squad_needs.slice(0, 4).map(n => (
              <button
                key={n.pos_group}
                onClick={() => setPosFilter(posFilter === n.pos_group ? 'ALL' : n.pos_group)}
                className={`text-left p-3 rounded-xl border transition ${
                  posFilter === n.pos_group
                    ? 'bg-emerald-500/15 border-emerald-500/50'
                    : 'bg-[#0f1422] border-[#1e283d] hover:border-slate-600'
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-extrabold text-white">{n.label}</span>
                  <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                    n.priority === 'Alta'
                      ? 'bg-red-500/20 text-red-300'
                      : n.priority === 'Média'
                      ? 'bg-amber-500/20 text-amber-300'
                      : 'bg-slate-700 text-slate-300'
                  }`}>
                    {n.priority}
                  </span>
                </div>
                <div className="text-[10px] text-emerald-300 font-semibold mt-0.5">Função: {n.target_role}</div>
                <div className="text-[10px] text-slate-400 mt-1 line-clamp-2">{n.reason}</div>
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Filter Bar + Results Table */}
      {data?.ok && (
        <div className="bg-[#161d2f] border border-[#232f48] rounded-2xl p-6 shadow-xl space-y-5">
          {/* Filters */}
          <div className="flex flex-col gap-3 pb-4 border-b border-[#232f48]">
            <div className="flex flex-wrap items-center gap-1.5">
              <Filter className="w-3.5 h-3.5 text-slate-400 mr-1" />
              {POS_FILTERS.map(p => (
                <button
                  key={p.id}
                  onClick={() => setPosFilter(p.id)}
                  className={`px-2.5 py-1 rounded-lg text-xs font-bold border transition ${
                    posFilter === p.id
                      ? 'bg-emerald-500/20 border-emerald-500/50 text-emerald-300'
                      : 'bg-[#0f1422] border-[#1e283d] text-slate-400 hover:text-white'
                  }`}
                >
                  {p.label}
                </button>
              ))}
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex flex-wrap items-center gap-1.5">
                {CAT_FILTERS.map(c => (
                  <button
                    key={c.id}
                    onClick={() => setCatFilter(c.id)}
                    className={`px-2.5 py-1 rounded-lg text-xs font-semibold border transition ${
                      catFilter === c.id
                        ? 'bg-blue-500/20 border-blue-500/50 text-blue-300'
                        : 'bg-[#0f1422] border-[#1e283d] text-slate-400 hover:text-white'
                    }`}
                  >
                    {c.label}
                  </button>
                ))}
              </div>

              <div className="flex flex-wrap items-center gap-3 text-xs">
                <label className="flex items-center gap-1.5 text-slate-300 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={onlyAffordable}
                    onChange={e => setOnlyAffordable(e.target.checked)}
                    className="accent-emerald-500"
                  />
                  Apenas no orçamento ({data.budgets?.transfer_budget_text})
                </label>

                <label className="flex items-center gap-1.5 text-slate-300">
                  Idade máx: <span className="font-bold text-white">{maxAge}</span>
                  <input
                    type="range"
                    min="18"
                    max="38"
                    value={maxAge}
                    onChange={e => setMaxAge(Number(e.target.value))}
                    className="w-20 accent-emerald-500"
                  />
                </label>

                <div className="relative">
                  <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-2" />
                  <input
                    type="text"
                    value={searchText}
                    onChange={e => setSearchText(e.target.value)}
                    placeholder="Buscar jogador ou clube..."
                    className="pl-8 pr-3 py-1.5 rounded-lg bg-[#0f1422] border border-[#1e283d] text-xs text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500/50"
                  />
                </div>
              </div>
            </div>
          </div>

          {/* Candidate Cards */}
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Exibindo <strong className="text-white">{candidates.length}</strong> recomendação(ões) ranqueadas pelo Índice Moneyball</span>
            <span>Ordenado por: Encaixe Tático + Eficiência Financeira + Idade</span>
          </div>

          {candidates.length === 0 ? (
            <div className="p-8 text-center text-xs text-slate-400 bg-[#0f1422] rounded-xl border border-[#1e283d]">
              Nenhum jogador corresponde aos filtros atuais. Tente desmarcar "Apenas no orçamento", aumentar a idade máxima ou filtrar no próprio FM27 por jogadores mais baratos e clicar em <strong>Re-escanear</strong>.
            </div>
          ) : (
            <div className="space-y-3">
              {candidates.map((c, idx) => (
                <div
                  key={`${c.name}-${idx}`}
                  className="bg-[#0f1422] border border-[#1e283d] hover:border-emerald-500/40 rounded-xl p-4 transition"
                >
                  <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                    {/* Left: Player Info & Rationale */}
                    <div className="space-y-1.5 flex-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-xs font-black text-slate-500">#{idx + 1}</span>
                        <span className="text-sm font-extrabold text-white">{c.name}</span>
                        <span className="text-xs text-slate-400">({c.age} anos • {c.nationality})</span>
                        <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-200 text-[11px] font-bold">
                          {c.position}
                        </span>
                        <span className="text-xs font-semibold text-blue-300">{c.club}</span>
                        <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
                          {c.category_label}
                        </span>
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${budgetBadge(c.budget_status, c.budget_label)}`}>
                          {c.budget_label}
                        </span>
                      </div>

                      {/* Top Attributes Pills */}
                      <div className="flex flex-wrap items-center gap-1.5 pt-0.5">
                        {(c.top_attributes || []).map(a => (
                          <span
                            key={a.name}
                            className="px-2 py-0.5 rounded bg-[#161d2f] border border-[#232f48] text-[10px] text-slate-300"
                          >
                            {a.name}: <strong className="text-emerald-300">{a.value}</strong>
                          </span>
                        ))}
                        {c.contract_end && c.contract_end !== '—' && (
                          <span className="px-2 py-0.5 rounded bg-[#161d2f] border border-[#232f48] text-[10px] text-slate-400 flex items-center gap-1">
                            <Clock className="w-3 h-3" /> Contrato: {c.contract_end}
                          </span>
                        )}
                      </div>

                      <p className="text-[11px] text-slate-400 leading-relaxed">{c.why_sign}</p>
                    </div>

                    {/* Right: Value + Moneyball Scores */}
                    <div className="flex flex-wrap lg:flex-nowrap items-center gap-3 shrink-0 border-t lg:border-t-0 border-[#1e283d] pt-3 lg:pt-0">
                      <div className="text-left lg:text-right min-w-[125px]">
                        <div className="text-[10px] uppercase text-slate-400 font-bold">Valor Estimado</div>
                        <div className="text-xs font-extrabold text-white">{c.value_text}</div>
                        <div className="text-[10px] text-slate-400">Salário: {c.wage_text}</div>
                      </div>

                      <div className="flex items-center gap-2">
                        <div className="px-2.5 py-2 rounded-xl bg-[#161d2f] border border-[#232f48] text-center min-w-[68px]">
                          <div className="text-[9px] uppercase text-slate-400 font-bold">Encaixe</div>
                          <div className="text-sm font-black text-blue-300">{c.tactical_fit}%</div>
                        </div>
                        <div className="px-2.5 py-2 rounded-xl bg-[#161d2f] border border-[#232f48] text-center min-w-[68px]">
                          <div className="text-[9px] uppercase text-slate-400 font-bold">Custo-Ben.</div>
                          <div className="text-sm font-black text-amber-300">{c.cost_efficiency}</div>
                        </div>
                        <div className="px-3 py-2 rounded-xl bg-emerald-500/15 border border-emerald-500/40 text-center min-w-[74px]">
                          <div className="text-[9px] uppercase text-emerald-300 font-bold">Moneyball</div>
                          <div className="text-base font-black text-emerald-300">{c.moneyball_index}</div>
                        </div>
                        {starters.length > 0 && (
                          <button
                            onClick={() => openComparator(c)}
                            className="px-3 py-2.5 rounded-xl bg-blue-500/15 hover:bg-blue-500 hover:text-slate-950 text-blue-300 border border-blue-500/40 text-[11px] font-bold transition flex items-center gap-1.5"
                            title="Comparar atributos lado a lado com o titular atual"
                          >
                            <ArrowLeftRight className="w-3.5 h-3.5" />
                            Comparar
                          </button>
                        )}
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Side-by-Side Moneyball Comparator Modal */}
      {compareTarget && starters.length > 0 && (() => {
        const curStarter = starters[compareStarterIdx] || starters[0];
        const candAttrs = compareTarget.attributes || {};
        const stAttrs = curStarter?.attributes || {};
        const commonKeys = Object.keys(candAttrs).filter(k => stAttrs[k] != null);
        const totalDelta = commonKeys.reduce((acc, k) => acc + (candAttrs[k] - stAttrs[k]), 0);

        return (
          <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
            <div className="bg-[#141c2e] border border-[#2a3b5c] rounded-2xl max-w-3xl w-full max-h-[88vh] flex flex-col shadow-2xl overflow-hidden">
              <div className="p-5 border-b border-[#22304b] flex items-center justify-between gap-3">
                <div>
                  <span className="text-[10px] font-bold uppercase tracking-wider text-emerald-400">
                    Comparador Lado a Lado • Moneyball vs Titular Atual
                  </span>
                  <h3 className="text-lg font-black text-white mt-0.5">
                    {compareTarget.name} <span className="text-slate-500 font-normal">vs</span> {curStarter?.name}
                  </h3>
                </div>
                <button
                  onClick={() => setCompareTarget(null)}
                  className="p-2 rounded-xl bg-[#0e1422] text-slate-400 hover:text-white border border-[#1d2942]"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>

              <div className="p-5 overflow-y-auto space-y-5">
                {/* Selector to switch which starter to compare against */}
                <div className="flex flex-wrap items-center justify-between gap-2 bg-[#0e1422] p-3 rounded-xl border border-[#1d2942]">
                  <span className="text-xs text-slate-400">Comparar contra o titular:</span>
                  <select
                    value={compareStarterIdx}
                    onChange={e => setCompareStarterIdx(Number(e.target.value))}
                    className="bg-[#161f33] border border-[#2a3b5c] text-white text-xs font-bold rounded-lg px-3 py-1.5 focus:outline-none"
                  >
                    {starters.map((st, idx) => (
                      <option key={st.name} value={idx}>
                        {st.name} ({st.starter_ip_pos || st.natural_position} • {st.tactical_role})
                      </option>
                    ))}
                  </select>
                </div>

                {/* Header Comparison Cards */}
                <div className="grid grid-cols-2 gap-4">
                  <div className="p-4 rounded-xl bg-emerald-950/25 border border-emerald-500/35">
                    <div className="text-[10px] font-bold uppercase text-emerald-400">Alvo do Mercado</div>
                    <div className="text-base font-black text-white mt-0.5">{compareTarget.name}</div>
                    <div className="text-xs text-slate-300 mt-1">{compareTarget.club} • {compareTarget.age} anos • {compareTarget.position}</div>
                    <div className="text-xs text-emerald-300 font-bold mt-1.5">
                      {compareTarget.value_text} • Salário: {compareTarget.wage_text}
                    </div>
                    <div className="text-[11px] text-slate-400 mt-1">
                      Encaixe: <strong className="text-white">{compareTarget.tactical_fit}%</strong> • Moneyball: <strong className="text-emerald-300">{compareTarget.moneyball_index}</strong>
                    </div>
                  </div>
                  <div className="p-4 rounded-xl bg-blue-950/25 border border-blue-500/35">
                    <div className="text-[10px] font-bold uppercase text-blue-400">Titular Atual no Clube</div>
                    <div className="text-base font-black text-white mt-0.5">{curStarter?.name}</div>
                    <div className="text-xs text-slate-300 mt-1">{club?.name} • {curStarter?.age} anos • {curStarter?.tactical_role}</div>
                    <div className="text-xs text-blue-300 font-bold mt-1.5">
                      {curStarter?.value_text || '—'} • Salário: {curStarter?.wage_text || '—'}
                    </div>
                    <div className="text-[11px] text-slate-400 mt-1">
                      Eficácia Atual: <strong className="text-white">{curStarter?.te_overall ?? '—'}%</strong> • Contrato: <strong className="text-slate-200">{curStarter?.contract_end || '—'}</strong>
                    </div>
                  </div>
                </div>

                {/* Net Attribute Summary */}
                <div className={`p-3 rounded-xl border text-xs font-bold flex items-center justify-between ${
                  totalDelta > 0
                    ? 'bg-emerald-950/30 border-emerald-500/40 text-emerald-300'
                    : totalDelta < 0
                    ? 'bg-amber-950/30 border-amber-500/40 text-amber-300'
                    : 'bg-slate-800/60 border-slate-700 text-slate-300'
                }`}>
                  <span>Saldo líquido nos {commonKeys.length} atributos comparados:</span>
                  <span className="text-sm font-black">{totalDelta > 0 ? `+${totalDelta.toFixed(0)}` : totalDelta.toFixed(0)} pontos a favor do {totalDelta >= 0 ? 'Alvo' : 'Titular'}</span>
                </div>

                {/* Attribute Bars */}
                <div className="space-y-2">
                  {commonKeys.map(k => {
                    const v1 = Math.round(candAttrs[k]);
                    const v2 = Math.round(stAttrs[k]);
                    const diff = v1 - v2;
                    return (
                      <div key={k} className="grid grid-cols-12 items-center gap-2 text-xs bg-[#0e1422] px-3 py-2 rounded-lg border border-[#1d2942]">
                        <div className="col-span-3 font-semibold text-slate-300 truncate">{k}</div>
                        <div className="col-span-4 flex items-center gap-2">
                          <span className={`w-6 text-right font-black ${diff > 0 ? 'text-emerald-400' : 'text-white'}`}>{v1}</span>
                          <div className="flex-1 h-2 bg-slate-800 rounded-full overflow-hidden">
                            <div className="h-full bg-emerald-400 rounded-full" style={{ width: `${(v1 / 20) * 100}%` }} />
                          </div>
                        </div>
                        <div className="col-span-1 text-center font-black text-[11px]">
                          <span className={diff > 0 ? 'text-emerald-400' : diff < 0 ? 'text-red-400' : 'text-slate-500'}>
                            {diff > 0 ? `+${diff}` : diff}
                          </span>
                        </div>
                        <div className="col-span-4 flex items-center gap-2">
                          <div className="flex-1 h-2 bg-slate-800 rounded-full overflow-hidden">
                            <div className="h-full bg-blue-400 rounded-full" style={{ width: `${(v2 / 20) * 100}%` }} />
                          </div>
                          <span className={`w-6 font-black ${diff < 0 ? 'text-blue-400' : 'text-slate-300'}`}>{v2}</span>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>
          </div>
        );
      })()}
    </div>
  );
}
