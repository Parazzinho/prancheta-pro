import React, { useState } from 'react';
import { AlertTriangle, ShieldAlert, Zap, TrendingUp, Search, ChevronDown, ChevronUp, Star } from 'lucide-react';

export default function PlayerTrainingView({ squad }) {
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedFilter, setSelectedFilter] = useState('starters');
  const [expandedId, setExpandedId] = useState(null);

  const filteredSquad = squad.filter(player => {
    const matchesSearch =
      player.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      (player.position || '').toLowerCase().includes(searchTerm.toLowerCase()) ||
      (player.tactical_role || '').toLowerCase().includes(searchTerm.toLowerCase());

    if (!matchesSearch) return false;

    if (selectedFilter === 'starters') return Boolean(player.is_starter);
    if (selectedFilter === 'high_risk') return player.injury_risk === 'Elevado' || player.injury_risk === 'Lesionado';
    if (selectedFilter === 'low_sharpness') return (player.sharpness || 80) < 75;
    if (selectedFilter === 'double_intensity') return player.training_analysis?.intensity_recommendation?.includes('Dobrada');
    return true;
  });

  if (!squad || squad.length === 0) {
    return (
      <div className="bg-[#161d2f] border border-[#232f48] rounded-2xl p-10 text-center text-slate-400 text-sm">
        Nenhum jogador carregado. Verifique se o FM27 está aberto com um save carregado e clique em <strong>Sincronizar Agora</strong>.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="bg-[#161d2f] border border-[#232f48] rounded-2xl p-4 flex flex-col md:flex-row md:items-center justify-between gap-4 shadow-xl">
        <div className="relative flex-1 max-w-md">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder="Buscar jogador, posição ou função real..."
            className="w-full bg-[#0f1422] border border-[#25324d] rounded-xl pl-9 pr-4 py-2 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500 transition"
          />
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={() => setSelectedFilter('starters')}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition border ${
              selectedFilter === 'starters'
                ? 'bg-emerald-500/15 border-emerald-500/50 text-emerald-300'
                : 'bg-[#182032] border-[#25324d] text-slate-300 hover:border-slate-500'
            }`}
          >
            <Star className="w-3.5 h-3.5 text-emerald-400" />
            11 Escalados ({squad.filter(p => p.is_starter).length})
          </button>
          <button
            onClick={() => setSelectedFilter('all')}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition border ${
              selectedFilter === 'all'
                ? 'bg-emerald-500/10 border-emerald-500/50 text-emerald-300'
                : 'bg-[#182032] border-[#25324d] text-slate-300 hover:border-slate-500'
            }`}
          >
            Todos ({squad.length})
          </button>
          <button
            onClick={() => setSelectedFilter('high_risk')}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition border ${
              selectedFilter === 'high_risk'
                ? 'bg-red-500/10 border-red-500/50 text-red-300'
                : 'bg-[#182032] border-[#25324d] text-slate-300 hover:border-slate-500'
            }`}
          >
            <ShieldAlert className="w-3.5 h-3.5 text-red-400" />
            Risco / Lesionado ({squad.filter(p => p.injury_risk === 'Elevado' || p.injury_risk === 'Lesionado').length})
          </button>
          <button
            onClick={() => setSelectedFilter('double_intensity')}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition border ${
              selectedFilter === 'double_intensity'
                ? 'bg-emerald-500/10 border-emerald-500/50 text-emerald-300'
                : 'bg-[#182032] border-[#25324d] text-slate-300 hover:border-slate-500'
            }`}
          >
            <TrendingUp className="w-3.5 h-3.5 text-emerald-400" />
            Carga Dobrada
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {filteredSquad.map((player) => {
          const analysis = player.training_analysis || {};
          const ct = player.current_training || {};
          const isHighRisk = player.injury_risk === 'Elevado' || player.injury_risk === 'Lesionado';
          const isExpanded = expandedId === player.id;
          const attrEntries = Object.entries(player.attributes || {}).sort((a, b) => b[1] - a[1]);

          return (
            <div
              key={player.id}
              className={`bg-[#161d2f] border rounded-2xl p-5 shadow-lg flex flex-col justify-between transition hover:border-slate-500 ${
                isHighRisk
                  ? 'border-red-500/40 bg-gradient-to-r from-red-950/10 to-[#161d2f]'
                  : player.is_starter
                  ? 'border-emerald-500/30'
                  : 'border-[#232f48]'
              }`}
            >
              <div className="flex items-start justify-between gap-3 pb-3 border-b border-[#232f48]">
                <div className="flex items-center gap-3">
                  <div className="w-11 h-11 rounded-xl bg-[#20293f] border border-[#2d3a58] flex items-center justify-center font-bold text-slate-200 text-xs">
                    {player.is_starter ? `#${player.starter_slot + 1}` : player.name.split(' ').map(s => s[0]).join('').slice(0, 2).toUpperCase()}
                  </div>
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <h4 className="font-extrabold text-white text-base">{player.name}</h4>
                      {player.is_starter && (
                        <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-emerald-500/20 text-emerald-300 border border-emerald-500/30">
                          TITULAR
                        </span>
                      )}
                      <span className="text-[11px] font-bold px-2 py-0.5 rounded bg-slate-800 text-emerald-400 border border-slate-700">
                        {player.starter_ip_pos || player.natural_position || player.position}
                      </span>
                    </div>
                    <span className="text-xs text-slate-400 block mt-0.5">
                      {player.is_starter ? 'Escalado como: ' : 'Função sugerida: '}
                      <span className="text-slate-200 font-semibold">{player.tactical_role}</span>
                      {player.te_overall != null && (
                        <span className="ml-2 text-emerald-400 font-bold">• Eficácia {player.te_overall}%</span>
                      )}
                    </span>
                  </div>
                </div>

                <div className="text-right shrink-0">
                  <span className={`inline-block text-[10px] font-bold px-2 py-0.5 rounded-full border ${
                    player.injury_risk === 'Lesionado'
                      ? 'bg-red-500/20 text-red-300 border-red-500/40'
                      : player.injury_risk === 'Elevado'
                      ? 'bg-amber-500/20 text-amber-300 border-amber-500/40'
                      : 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
                  }`}>
                    Risco: {player.injury_risk}
                  </span>
                  {player.age && <div className="text-[11px] text-slate-400 mt-1">{player.age} anos</div>}
                </div>
              </div>

              {/* Current In-Game Individual Training Strip */}
              <div className="grid grid-cols-3 gap-2 py-2.5 border-b border-[#232f48]/70 text-[11px]">
                <div className="bg-[#0f1422] px-2.5 py-1.5 rounded-lg border border-[#1e283d]">
                  <span className="text-[9px] uppercase text-slate-500 font-bold block">Treino Função Atual</span>
                  <span className="text-slate-200 font-semibold truncate block">{ct.ip_role || '—'}</span>
                </div>
                <div className="bg-[#0f1422] px-2.5 py-1.5 rounded-lg border border-[#1e283d]">
                  <span className="text-[9px] uppercase text-slate-500 font-bold block">Foco Adicional Atual</span>
                  <span className="text-blue-300 font-semibold truncate block">{ct.additional_focus || 'Nenhum'}</span>
                </div>
                <div className="bg-[#0f1422] px-2.5 py-1.5 rounded-lg border border-[#1e283d]">
                  <span className="text-[9px] uppercase text-slate-500 font-bold block">Intensidade / Carga</span>
                  <span className="text-slate-200 font-semibold truncate block">{ct.intensity || '—'} ({ct.workload || '—'})</span>
                </div>
              </div>

              {/* Condition & Sharpness */}
              <div className="grid grid-cols-2 gap-3 py-3 border-b border-[#232f48]/70">
                <div>
                  <div className="flex justify-between text-[11px] mb-1 font-semibold">
                    <span className="text-slate-400">Condição</span>
                    <span className={player.condition < 80 ? 'text-red-400' : 'text-emerald-400'}>
                      {player.condition}% ({player.condition_text})
                    </span>
                  </div>
                  <div className="h-1.5 w-full bg-slate-800 rounded-full overflow-hidden">
                    <div className={`h-full rounded-full ${player.condition < 80 ? 'bg-red-500' : 'bg-emerald-400'}`} style={{ width: `${player.condition}%` }}></div>
                  </div>
                </div>

                <div>
                  <div className="flex justify-between text-[11px] mb-1 font-semibold">
                    <span className="text-slate-400">Ritmo de Jogo</span>
                    <span className={player.sharpness < 75 ? 'text-amber-400' : 'text-emerald-400'}>
                      {player.sharpness}% ({player.sharpness_text || '—'})
                    </span>
                  </div>
                  <div className="h-1.5 w-full bg-slate-800 rounded-full overflow-hidden">
                    <div className={`h-full rounded-full ${player.sharpness < 75 ? 'bg-amber-400' : 'bg-emerald-400'}`} style={{ width: `${player.sharpness}%` }}></div>
                  </div>
                </div>
              </div>

              {/* Bottleneck & Training Recommendation */}
              <div className="pt-3 space-y-2.5">
                <div className="p-2.5 rounded-xl bg-[#0f1422] border border-[#1e283d] flex items-center justify-between gap-2">
                  <div>
                    <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500 block">
                      Atributo Gargalo (Real no Save)
                    </span>
                    <div className="flex items-center gap-1.5 mt-0.5">
                      <span className="text-xs font-bold text-white">{analysis.bottleneck_attribute}</span>
                      <span className="text-[11px] font-extrabold px-1.5 rounded bg-amber-500/20 text-amber-300 border border-amber-500/30">
                        {analysis.bottleneck_current_value}/20
                      </span>
                      <span className="text-[10px] text-slate-400">({analysis.bottleneck_type})</span>
                    </div>
                  </div>
                  <div className="text-right">
                    <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500 block">
                      Foco Recomendado
                    </span>
                    <span className="text-xs font-bold text-emerald-400">{analysis.recommended_focus}</span>
                  </div>
                </div>

                <div className={`p-2.5 rounded-xl border text-xs flex items-start gap-2.5 ${
                  analysis.intensity_color === 'red'
                    ? 'bg-red-950/20 border-red-500/30 text-red-200'
                    : analysis.intensity_color === 'emerald'
                    ? 'bg-emerald-950/20 border-emerald-500/30 text-emerald-200'
                    : 'bg-blue-950/20 border-blue-500/30 text-blue-200'
                }`}>
                  <Zap className="w-4 h-4 shrink-0 mt-0.5" />
                  <div>
                    <div className="font-bold">Carga: {analysis.intensity_recommendation}</div>
                    <p className="text-[11px] opacity-90 mt-0.5">{analysis.intensity_reason}</p>
                  </div>
                </div>

                <button
                  onClick={() => setExpandedId(isExpanded ? null : player.id)}
                  className="w-full flex items-center justify-between px-3 py-1.5 rounded-lg bg-[#0f1422] hover:bg-[#141c2e] border border-[#1e283d] text-[11px] font-semibold text-slate-300 transition"
                >
                  <span>Ver atributos reais lidos do FM27 ({attrEntries.length})</span>
                  {isExpanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
                </button>

                {isExpanded && (
                  <div className="grid grid-cols-2 sm:grid-cols-3 gap-1.5 p-2.5 rounded-xl bg-[#0c101a] border border-[#1e283d]">
                    {attrEntries.map(([attrName, attrVal]) => (
                      <div key={attrName} className="flex items-center justify-between px-2 py-1 rounded bg-[#141c2e] text-[11px]">
                        <span className="text-slate-300 truncate mr-1">{attrName}</span>
                        <span className={`font-extrabold ${
                          attrVal >= 16 ? 'text-emerald-400' : attrVal >= 12 ? 'text-blue-300' : 'text-amber-400'
                        }`}>
                          {attrVal}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
