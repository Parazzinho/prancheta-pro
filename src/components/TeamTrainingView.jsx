import React, { useState } from 'react';
import { Calendar, Download, Zap, ShieldCheck, Flame, Check, Sparkles, Layers } from 'lucide-react';

export default function TeamTrainingView({ schedule, schedulesList, onSelectSchedule, onExport }) {
  const [exported, setExported] = useState(false);
  const [isExporting, setIsExporting] = useState(false);
  const [selectedWeekIdx, setSelectedWeekIdx] = useState(0);

  const weeks = schedule?.weeks?.length ? schedule.weeks : null;
  const activeWeek = weeks ? (weeks[selectedWeekIdx] || weeks[0]) : null;
  const displayedDays = activeWeek ? activeWeek.days : (schedule?.days || []);

  const handleExport = async () => {
    setIsExporting(true);
    await onExport();
    setIsExporting(false);
    setExported(true);
    setTimeout(() => setExported(false), 3000);
  };

  const getIntensityBadge = (intensity) => {
    switch (intensity) {
      case 'Alta':
        return 'bg-amber-500/20 text-amber-300 border-amber-500/30';
      case 'Máxima':
        return 'bg-red-500/20 text-red-300 border-red-500/30';
      case 'Média':
        return 'bg-blue-500/20 text-blue-300 border-blue-500/30';
      case 'Baixa':
      case 'Muito Baixa':
        return 'bg-emerald-500/20 text-emerald-300 border-emerald-500/30';
      case 'Mínima':
      case 'Zero':
      default:
        return 'bg-slate-700/40 text-slate-400 border-slate-600/30';
    }
  };

  return (
    <div className="space-y-6">
      {/* Top Banner & Template Selector */}
      <div className="bg-[#161d2f] border border-[#232f48] rounded-2xl p-6 shadow-xl">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6 pb-6 border-b border-[#232f48]">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
                Periodização Inteligente
              </span>
              <span className="text-xs text-slate-400">Eficiência Tática FM27</span>
            </div>
            <h2 className="text-2xl font-extrabold text-white">{schedule?.title}</h2>
            <p className="text-sm text-slate-400 mt-1 max-w-2xl">{schedule?.description}</p>
          </div>

          {/* Action Buttons */}
          <div className="flex flex-wrap items-center gap-3">
            <button
              onClick={handleExport}
              disabled={isExporting}
              className={`flex items-center gap-2 px-4 py-2.5 rounded-xl font-bold text-xs transition active:scale-95 shadow-md ${
                exported 
                  ? 'bg-emerald-600 text-slate-950'
                  : 'bg-emerald-500 hover:bg-emerald-400 text-slate-950'
              }`}
            >
              {exported ? (
                <>
                  <Check className="w-4 h-4" />
                  Salvo em /exports!
                </>
              ) : (
                <>
                  <Download className="w-4 h-4" />
                  {isExporting ? 'Exportando...' : 'Exportar (.fmf / .json)'}
                </>
              )}
            </button>
          </div>
        </div>

        {/* Schedule Selector Chips */}
        <div className="pt-4 flex flex-wrap items-center gap-2">
          <span className="text-xs font-semibold text-slate-400 mr-2 flex items-center gap-1">
            <Layers className="w-3.5 h-3.5" /> Cenários:
          </span>
          {schedulesList.map((item) => (
            <button
              key={item.id}
              onClick={() => onSelectSchedule(item.id)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition border ${
                schedule?.id === item.id || schedule?.title === item.title
                  ? 'bg-emerald-500/10 border-emerald-500/50 text-emerald-300 shadow-sm'
                  : 'bg-[#1a2337] border-[#25324d] text-slate-300 hover:border-slate-500'
              }`}
            >
              {item.title.split('|')[0].trim()}
            </button>
          ))}
        </div>

        {/* Expected Gains Metric Banner */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 mt-5 p-4 rounded-xl bg-[#0f1422] border border-[#1e283d]">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-emerald-500/20 text-emerald-400 flex items-center justify-center font-bold">
              <Zap className="w-4 h-4" />
            </div>
            <div>
              <div className="text-[10px] uppercase font-bold text-slate-400">Ganho Tático Esperado</div>
              <div className="text-sm font-bold text-emerald-300">{schedule?.tactical_gain_expected}</div>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-blue-500/20 text-blue-400 flex items-center justify-center font-bold">
              <ShieldCheck className="w-4 h-4" />
            </div>
            <div>
              <div className="text-[10px] uppercase font-bold text-slate-400">Risco de Lesões</div>
              <div className="text-sm font-bold text-blue-300">{schedule?.injury_risk}</div>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-amber-500/20 text-amber-400 flex items-center justify-center font-bold">
              <Flame className="w-4 h-4" />
            </div>
            <div>
              <div className="text-[10px] uppercase font-bold text-slate-400">Impacto na Fadiga</div>
              <div className="text-sm font-bold text-amber-300">{schedule?.fatigue_impact}</div>
            </div>
          </div>
        </div>
      </div>

      {/* 7-Day Visual Calendar Table (with Monthly Week Tabs) */}
      <div className="bg-[#161d2f] border border-[#232f48] rounded-2xl p-6 shadow-xl">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 mb-4">
          <h3 className="text-lg font-bold text-white flex items-center gap-2">
            <Calendar className="w-5 h-5 text-emerald-400" />
            Cronograma Detalhado (3 Sessões por Dia)
          </h3>
          {weeks && weeks.length > 1 && (
            <div className="flex flex-wrap items-center gap-1.5">
              {weeks.map((w, wi) => (
                <button
                  key={w.week_start_iso || wi}
                  onClick={() => setSelectedWeekIdx(wi)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-bold border transition ${
                    (activeWeek?.week_index ?? 0) === wi
                      ? 'bg-emerald-500/20 border-emerald-500/50 text-emerald-300'
                      : 'bg-[#0f1422] border-[#1e283d] text-slate-400 hover:text-white'
                  }`}
                >
                  {w.week_label}
                </button>
              ))}
            </div>
          )}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-7 gap-3">
          {displayedDays.map((day, idx) => {
            const isMatchDay = day.day.includes('JOGO') || day.day.includes('Sábado');
            const isRestDay = day.day.includes('Domingo');

            return (
              <div
                key={idx}
                className={`rounded-xl p-3 border flex flex-col justify-between transition ${
                  isMatchDay
                    ? 'bg-gradient-to-b from-red-950/20 to-[#182032] border-red-500/30 ring-1 ring-red-500/20'
                    : isRestDay
                    ? 'bg-[#131929]/70 border-[#1c263c]'
                    : 'bg-[#182032] border-[#232f48]'
                }`}
              >
                {/* Day Header */}
                <div className="pb-2 mb-2 border-b border-[#232f48]/70">
                  <span className="text-xs font-bold text-white block truncate">{day.day}</span>
                  <span className={`inline-block mt-1 text-[9px] font-bold px-1.5 py-0.5 rounded border ${getIntensityBadge(day.intensity)}`}>
                    {day.intensity}
                  </span>
                </div>

                {/* 3 Sessions */}
                <div className="space-y-2 py-1 flex-1">
                  {/* Session 1 */}
                  <div className="bg-[#0f1422] p-2 rounded-lg border border-[#1e283d]">
                    <span className="text-[9px] uppercase font-bold text-slate-500 block">Sessão 1</span>
                    <span className="text-xs font-medium text-slate-200 line-clamp-2 mt-0.5">
                      {day.session_1}
                    </span>
                  </div>

                  {/* Session 2 */}
                  <div className="bg-[#0f1422] p-2 rounded-lg border border-[#1e283d]">
                    <span className="text-[9px] uppercase font-bold text-slate-500 block">Sessão 2</span>
                    <span className={`text-xs font-medium line-clamp-2 mt-0.5 ${
                      day.session_2.includes('PARTIDA') ? 'text-red-400 font-bold' : 'text-slate-200'
                    }`}>
                      {day.session_2}
                    </span>
                  </div>

                  {/* Session 3 */}
                  <div className="bg-[#0f1422] p-2 rounded-lg border border-[#1e283d]">
                    <span className="text-[9px] uppercase font-bold text-slate-500 block">Sessão 3</span>
                    <span className="text-xs font-medium text-slate-400 line-clamp-2 mt-0.5">
                      {day.session_3}
                    </span>
                  </div>
                </div>

                {/* Day Footer Highlight */}
                {isMatchDay && (
                  <div className="mt-2 text-center py-1 rounded bg-red-500/10 text-red-400 text-[10px] font-bold">
                    DIA DA PARTIDA
                  </div>
                )}
                {isRestDay && (
                  <div className="mt-2 text-center py-1 rounded bg-slate-800 text-slate-400 text-[10px] font-medium">
                    Regeneração
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
