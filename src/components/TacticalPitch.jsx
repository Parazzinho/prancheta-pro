import React, { useState } from 'react';
import { Target, Zap, Users, AlertTriangle, X, Shield, Activity, Dumbbell } from 'lucide-react';

function StarterNode({ starter, phase, selected, onClick }) {
  const eff = starter.te_overall || 0;
  const badgeColor =
    eff >= 60
      ? 'bg-emerald-400 text-slate-950'
      : eff >= 52
      ? 'bg-blue-400 text-slate-950'
      : 'bg-amber-400 text-slate-950';

  const x = phase === 'oop' ? (starter.oop_pitch_x ?? starter.pitch_x ?? 50) : (starter.pitch_x ?? 50);
  const row = phase === 'oop' ? (starter.oop_pitch_row ?? starter.pitch_row ?? 2) : (starter.pitch_row ?? 2);

  return (
    <button
      type="button"
      onClick={() => onClick(starter)}
      className="absolute -translate-x-1/2 -translate-y-1/2 flex flex-col items-center text-center w-[112px] group transition-all duration-500 ease-out cursor-pointer focus:outline-none"
      style={{
        left: `${x}%`,
        top: `${90 - row * 16}%`,
      }}
    >
      <div
        className={`w-11 h-11 rounded-full ${badgeColor} border-2 ${
          selected ? 'border-emerald-300 ring-4 ring-emerald-400/40 scale-110' : 'border-white group-hover:scale-110'
        } flex items-center justify-center text-xs font-black shadow-lg transition`}
        title={`Clique para abrir dossiê • Geral: ${eff}% | Habilidade: ${starter.te_ability}% | Entendimento: ${starter.te_understanding}%`}
      >
        {eff}%
      </div>
      <span className="text-[11px] font-extrabold text-white mt-1 drop-shadow truncate max-w-[108px] bg-slate-950/75 px-1.5 py-0.5 rounded">
        {starter.short_name || starter.name}
      </span>
      <span className={`text-[9px] font-bold truncate max-w-[108px] drop-shadow ${phase === 'oop' ? 'text-blue-300' : 'text-emerald-300'}`}>
        {phase === 'oop' ? (starter.oop_position || starter.ip_position) : (starter.picked_role || starter.ip_position)}
      </span>
      <span className="text-[8px] text-slate-300 opacity-80">
        Hab {starter.te_ability}% • Ent {starter.te_understanding}%
      </span>
    </button>
  );
}

export default function TacticalPitch({ tactic, squad, club }) {
  const [phase, setPhase] = useState('ip'); // 'ip' | 'oop'
  const [selectedName, setSelectedName] = useState(null);

  const pickedEleven = tactic?.picked_eleven || [];
  const te = tactic?.tactical_effectiveness || {};
  const areas = te.areas || [];
  const advice = te.advice || {};
  const benchPlayers = (squad || []).filter(p => !p.is_starter);

  const selectedPlayer = selectedName
    ? (squad || []).find(p => p.name === selectedName)
    : null;
  const selectedStarter = selectedName
    ? pickedEleven.find(s => s.name === selectedName)
    : null;

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      {/* Left 2 cols: Interactive IP/OOP 2D Pitch */}
      <div className="lg:col-span-2 bg-[#141c2e] border border-[#22304b] rounded-2xl p-6 shadow-xl flex flex-col items-center">
        <div className="w-full flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-4 border-b border-[#22304b] mb-4">
          <div>
            <div className="flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
              <span className="text-[10px] font-bold uppercase tracking-wider text-emerald-400">
                Prancheta Interativa • Clique em qualquer jogador
              </span>
            </div>
            <h3 className="text-lg font-extrabold text-white flex items-center gap-2 mt-0.5">
              <Target className="w-5 h-5 text-emerald-400" />
              {tactic?.name || tactic?.formation || 'Tática Ativa'}
            </h3>
            <p className="text-xs text-slate-400 mt-0.5">
              Com Posse: <span className="text-emerald-400 font-semibold">{tactic?.ip_formation || '—'}</span> •
              Sem Posse: <span className="text-blue-400 font-semibold">{tactic?.oop_formation || '—'}</span>
            </p>
          </div>

          {/* IP <-> OOP Phase Toggle */}
          <div className="flex items-center bg-[#0c1220] border border-[#22304b] rounded-xl p-1 text-xs shrink-0">
            <button
              onClick={() => setPhase('ip')}
              className={`px-3 py-1.5 rounded-lg font-bold transition ${
                phase === 'ip' ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/40' : 'text-slate-400 hover:text-white'
              }`}
            >
              Com Posse (IP)
            </button>
            <button
              onClick={() => setPhase('oop')}
              className={`px-3 py-1.5 rounded-lg font-bold transition ${
                phase === 'oop' ? 'bg-blue-500/20 text-blue-300 border border-blue-500/40' : 'text-slate-400 hover:text-white'
              }`}
            >
              Sem Posse (OOP)
            </button>
          </div>
        </div>

        {/* 2D Pitch */}
        <div className="relative w-full max-w-[560px] h-[560px] bg-gradient-to-b from-[#153b24] via-[#12331f] to-[#0f2b1a] rounded-2xl border-4 border-emerald-800/40 shadow-inner overflow-hidden">
          <div className="absolute inset-0 pointer-events-none opacity-20">
            <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-32 h-32 rounded-full border-2 border-white"></div>
            <div className="absolute top-1/2 left-0 right-0 h-0.5 bg-white -translate-y-1/2"></div>
            <div className="absolute top-0 left-1/2 -translate-x-1/2 w-52 h-20 border-b-2 border-l-2 border-r-2 border-white"></div>
            <div className="absolute bottom-0 left-1/2 -translate-x-1/2 w-52 h-20 border-t-2 border-l-2 border-r-2 border-white"></div>
          </div>

          <div className="absolute top-3 left-3 px-2.5 py-1 rounded-lg bg-slate-950/60 border border-white/10 text-[10px] font-bold uppercase tracking-wider text-slate-200">
            {phase === 'ip' ? `Fase Com Posse • ${tactic?.ip_formation || ''}` : `Fase Sem Posse • ${tactic?.oop_formation || ''}`}
          </div>

          {pickedEleven.length > 0 ? (
            pickedEleven.map((st) => (
              <StarterNode
                key={st.slot_index}
                starter={st}
                phase={phase}
                selected={selectedName === st.name}
                onClick={(s) => setSelectedName(selectedName === s.name ? null : s.name)}
              />
            ))
          ) : (
            <div className="absolute inset-0 flex items-center justify-center text-xs text-slate-300">
              Aguardando leitura da escalação ativa no FM27...
            </div>
          )}
        </div>

        {/* Bench / Rest of Squad */}
        {benchPlayers.length > 0 && (
          <div className="w-full mt-4 pt-3 border-t border-[#22304b] flex items-start gap-2">
            <Users className="w-4 h-4 text-slate-400 shrink-0 mt-1" />
            <div className="flex flex-wrap gap-1.5">
              {benchPlayers.map((bp) => (
                <button
                  key={bp.id}
                  type="button"
                  onClick={() => setSelectedName(selectedName === bp.name ? null : bp.name)}
                  className={`text-[11px] px-2 py-0.5 rounded border font-medium transition ${
                    selectedName === bp.name
                      ? 'bg-emerald-500/20 border-emerald-500/50 text-emerald-300'
                      : 'bg-[#0e1422] border-[#1d2942] text-slate-300 hover:border-slate-500'
                  }`}
                >
                  {bp.name} ({bp.natural_position || bp.position})
                </button>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Right Column: Player Dossier Drawer (when selected) OR Official 8 Tactical Areas */}
      <div className="space-y-4">
        {selectedPlayer ? (
          <div className="bg-[#141c2e] border border-emerald-500/40 rounded-2xl p-5 shadow-2xl space-y-4">
            <div className="flex items-start justify-between gap-2 pb-3 border-b border-[#22304b]">
              <div>
                <span className="text-[10px] font-bold uppercase tracking-wider text-emerald-400">
                  Dossiê do Jogador {selectedPlayer.is_starter ? `• Titular #${selectedPlayer.starter_slot + 1}` : '• Reserva'}
                </span>
                <h3 className="text-lg font-black text-white mt-0.5">{selectedPlayer.name}</h3>
                <p className="text-xs text-slate-400">
                  {selectedPlayer.age} anos • {selectedPlayer.position} • {selectedPlayer.tactical_role}
                </p>
              </div>
              <button
                onClick={() => setSelectedName(null)}
                className="p-1.5 rounded-lg bg-[#0e1422] text-slate-400 hover:text-white border border-[#1d2942]"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {/* Physical & TE Metrics */}
            <div className="grid grid-cols-3 gap-2 text-center">
              <div className="bg-[#0e1422] border border-[#1d2942] rounded-xl p-2.5">
                <div className="text-[10px] text-slate-400 font-bold">Condição</div>
                <div className="text-base font-black text-emerald-400">{selectedPlayer.condition}%</div>
              </div>
              <div className="bg-[#0e1422] border border-[#1d2942] rounded-xl p-2.5">
                <div className="text-[10px] text-slate-400 font-bold">Risco Lesão</div>
                <div className={`text-sm font-black mt-0.5 ${
                  selectedPlayer.injury_risk === 'Elevado' ? 'text-red-400' : selectedPlayer.injury_risk === 'Médio' ? 'text-amber-300' : 'text-emerald-300'
                }`}>
                  {selectedPlayer.injury_risk}
                </div>
              </div>
              <div className="bg-[#0e1422] border border-[#1d2942] rounded-xl p-2.5">
                <div className="text-[10px] text-slate-400 font-bold">Eficácia</div>
                <div className="text-base font-black text-blue-300">{selectedStarter?.te_overall ?? selectedPlayer.tactical_efficiency}%</div>
              </div>
            </div>

            {/* Current Training & Bottleneck */}
            <div className="p-3.5 rounded-xl bg-[#0e1422] border border-[#1d2942] space-y-1.5 text-xs">
              <div className="flex items-center gap-1.5 text-[10px] font-bold uppercase text-blue-400">
                <Dumbbell className="w-3.5 h-3.5" /> Treino Individual Atual
              </div>
              <div className="flex justify-between"><span className="text-slate-400">Função IP:</span><strong className="text-white">{selectedPlayer.current_training?.ip_role || '—'}</strong></div>
              <div className="flex justify-between"><span className="text-slate-400">Função OOP:</span><strong className="text-white">{selectedPlayer.current_training?.oop_role || '—'}</strong></div>
              <div className="flex justify-between"><span className="text-slate-400">Foco Adicional:</span><strong className="text-emerald-300">{selectedPlayer.current_training?.additional_focus || 'Nenhum'}</strong></div>
              <div className="flex justify-between"><span className="text-slate-400">Intensidade:</span><strong className="text-amber-300">{selectedPlayer.current_training?.intensity || '—'}</strong></div>
              {selectedPlayer.training_analysis?.bottleneck_attribute && (
                <div className="pt-1.5 mt-1.5 border-t border-[#1d2942] text-[11px] text-amber-200">
                  Gargalo principal: <strong>{selectedPlayer.training_analysis.bottleneck_attribute}</strong> ({selectedPlayer.training_analysis.bottleneck_current_value}/20)
                </div>
              )}
            </div>

            {/* Contract & Value */}
            <div className="flex items-center justify-between text-xs px-3 py-2.5 rounded-xl bg-[#0e1422] border border-[#1d2942]">
              <span className="text-slate-400">Contrato: <strong className="text-white">{selectedPlayer.contract_end || '—'}</strong></span>
              <span className="text-slate-400">Valor: <strong className="text-emerald-300">{selectedPlayer.value_text || '—'}</strong></span>
            </div>

            {/* Real Attributes Grid */}
            <div>
              <div className="text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-2">Atributos Reais no FM27</div>
              <div className="grid grid-cols-2 gap-1.5 max-h-60 overflow-y-auto pr-1">
                {Object.entries(selectedPlayer.attributes || {})
                  .sort((a, b) => b[1] - a[1])
                  .map(([attr, val]) => (
                    <div key={attr} className="flex items-center justify-between px-2.5 py-1 rounded bg-[#0e1422] border border-[#1d2942] text-[11px]">
                      <span className="text-slate-300 truncate">{attr}</span>
                      <span className={`font-black ${val >= 16 ? 'text-emerald-400' : val >= 13 ? 'text-blue-300' : val <= 9 ? 'text-amber-400' : 'text-slate-200'}`}>
                        {val}
                      </span>
                    </div>
                  ))}
              </div>
            </div>
          </div>
        ) : (
          <>
            {/* Pillars Summary */}
            <div className="bg-[#141c2e] border border-[#22304b] rounded-2xl p-5 shadow-xl">
              <h3 className="text-sm font-bold text-white mb-3 flex items-center gap-2">
                <Zap className="w-4 h-4 text-emerald-400" />
                Pilares Oficiais de Eficácia Tática
              </h3>
              <div className="grid grid-cols-3 gap-2 text-center">
                <div className="bg-[#0e1422] border border-[#1d2942] rounded-xl p-2.5">
                  <div className="text-[10px] text-slate-400 uppercase font-bold">Habilidade</div>
                  <div className="text-lg font-extrabold text-emerald-400">{te.player_ability ?? 0}%</div>
                </div>
                <div className="bg-[#0e1422] border border-[#1d2942] rounded-xl p-2.5">
                  <div className="text-[10px] text-slate-400 uppercase font-bold">Entendimento</div>
                  <div className="text-lg font-extrabold text-amber-400">{te.tactical_understanding ?? 0}%</div>
                </div>
                <div className="bg-[#0e1422] border border-[#1d2942] rounded-xl p-2.5">
                  <div className="text-[10px] text-slate-400 uppercase font-bold">Adesão</div>
                  <div className="text-lg font-extrabold text-blue-400">{te.player_buy_in ?? 0}%</div>
                </div>
              </div>
            </div>

            {/* 8 Official Tactical Understanding Areas */}
            <div className="bg-[#141c2e] border border-[#22304b] rounded-2xl p-5 shadow-xl">
              <h3 className="text-sm font-bold text-white mb-3 flex items-center justify-between">
                <span>8 Áreas de Entendimento Tático</span>
                <span className="text-[10px] text-slate-400 font-normal">Menor → Maior</span>
              </h3>

              <div className="space-y-3">
                {areas.map((area) => {
                  const barColor =
                    area.overall < 50 ? 'bg-red-500' : area.overall < 62 ? 'bg-amber-400' : 'bg-emerald-400';
                  const textColor =
                    area.overall < 50 ? 'text-red-400' : area.overall < 62 ? 'text-amber-400' : 'text-emerald-400';

                  return (
                    <div key={area.key}>
                      <div className="flex justify-between text-xs mb-1 font-semibold">
                        <span className="text-slate-200">{area.label}</span>
                        <span className={textColor}>
                          {area.overall}% <span className="text-[10px] text-slate-500 font-normal">(Treino: {area.training_contribution}%)</span>
                        </span>
                      </div>
                      <div className="h-2 w-full bg-slate-800 rounded-full overflow-hidden">
                        <div className={`h-full ${barColor} rounded-full`} style={{ width: `${area.overall}%` }}></div>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Official FM27 Advice */}
            {(advice.tactical_areas || advice.comprehension) && (
              <div className="bg-gradient-to-tr from-amber-950/30 to-[#141c2e] border border-amber-500/30 rounded-2xl p-4 shadow-xl space-y-2">
                <div className="flex items-center gap-2">
                  <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0" />
                  <h4 className="text-xs font-bold uppercase tracking-wider text-amber-400">Relatório Oficial do FM27</h4>
                </div>
                {advice.tactical_areas && <p className="text-xs text-slate-200 leading-relaxed">• {advice.tactical_areas}</p>}
                {advice.comprehension && <p className="text-xs text-slate-300 leading-relaxed">• {advice.comprehension}</p>}
                {advice.ability && <p className="text-xs text-slate-400 leading-relaxed">• {advice.ability}</p>}
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
