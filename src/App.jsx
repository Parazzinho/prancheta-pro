import React, { useState, useEffect, useRef } from 'react';
import CommandCenterView from './components/CommandCenterView.jsx';
import OptimizationView from './components/OptimizationView.jsx';
import TacticalPitch from './components/TacticalPitch.jsx';
import MatchAnalystView from './components/MatchAnalystView.jsx';
import { OpponentDossierView, SetPiecesView, LiveMatchView } from './components/TacticalExtrasViews.jsx';
import { WindowPlannerView, YouthLoansView, DressingRoomView } from './components/ClubExtrasViews.jsx';
import ScoutingMoneyballView from './components/ScoutingMoneyballView.jsx';
import ClubManagementView from './components/ClubManagementView.jsx';
import PlayerTrainingView from './components/PlayerTrainingView.jsx';
import TeamTrainingView from './components/TeamTrainingView.jsx';
import PluginSetupModal from './components/PluginSetupModal.jsx';
import UpdateModal from './components/UpdateModal.jsx';
import {
  LayoutDashboard, Dumbbell, Target, Search, Shield,
  RefreshCw, CheckCircle2, AlertTriangle, X, Settings, Download,
  Activity, Crosshair, Flag, Radio, Wallet, HeartHandshake, GraduationCap
} from 'lucide-react';

const PROFILES = [
  { id: 'conservative', label: 'Anti-Lesões' },
  { id: 'balanced', label: 'Equilibrado' },
  { id: 'aggressive', label: 'Evolução' },
];

export default function App() {
  const [activeTab, setActiveTab] = useState('command');
  const [trainingSubTab, setTrainingSubTab] = useState('plan'); // 'plan' | 'calendar' | 'squad'
  const [analystData, setAnalystData] = useState(null);
  const [analystLoading, setAnalystLoading] = useState(false);
  const [analystError, setAnalystError] = useState(null);
  const [oppData, setOppData] = useState(null);
  const [oppLoading, setOppLoading] = useState(false);
  const [oppError, setOppError] = useState(null);
  const [spData, setSpData] = useState(null);
  const [spLoading, setSpLoading] = useState(false);
  const [spError, setSpError] = useState(null);
  const [liveData, setLiveData] = useState(null);
  const [liveLoading, setLiveLoading] = useState(false);
  const [liveError, setLiveError] = useState(null);
  const [winData, setWinData] = useState(null);
  const [winLoading, setWinLoading] = useState(false);
  const [winError, setWinError] = useState(null);
  const [dynData, setDynData] = useState(null);
  const [dynLoading, setDynLoading] = useState(false);
  const [dynError, setDynError] = useState(null);
  const [youthData, setYouthData] = useState(null);
  const [youthLoading, setYouthLoading] = useState(false);
  const [youthError, setYouthError] = useState(null);
  const [horizon, setHorizon] = useState(() => {
    try { return localStorage.getItem('prancheta_horizon') || 'month'; } catch { return 'month'; }
  });
  const [profile, setProfile] = useState(() => {
    try { return localStorage.getItem('prancheta_profile') || 'balanced'; } catch { return 'balanced'; }
  });
  const prevClubKeyRef = useRef(null);
  const [showSetup, setShowSetup] = useState(false);
  const [showUpdateModal, setShowUpdateModal] = useState(false);
  const [updateStatus, setUpdateStatus] = useState(null);

  const [status, setStatus] = useState(null);
  const [squad, setSquad] = useState([]);
  const [plan, setPlan] = useState(null);
  const [intelligence, setIntelligence] = useState(null);
  const [schedulesList, setSchedulesList] = useState([]);
  const [selectedScheduleId, setSelectedScheduleId] = useState('live_current_week');
  const [currentSchedule, setCurrentSchedule] = useState(null);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [toast, setToast] = useState(null);

  const showToast = (t) => {
    setToast(t);
    setTimeout(() => setToast(prev => (prev === t ? null : prev)), 4500);
  };

  const fetchData = async (force = false, targetHorizon = horizon, targetProfile = profile) => {
    try {
      setIsRefreshing(true);
      const q = force ? '?force=1' : '';

      const [resStatus, resSquad, resPlan, resIntel, resSchedules, resSched] = await Promise.all([
        fetch(`/api/status${q}`).then(r => r.json()).catch(() => null),
        fetch(`/api/squad`).then(r => r.json()).catch(() => null),
        fetch(`/api/plan?horizon=${targetHorizon}&profile=${targetProfile}`).then(r => r.json()).catch(() => null),
        fetch(`/api/intelligence`).then(r => r.json()).catch(() => null),
        fetch(`/api/schedules`).then(r => r.json()).catch(() => null),
        fetch(`/api/schedule?id=${selectedScheduleId}`).then(r => r.json()).catch(() => null),
      ]);

      if (resStatus) setStatus(resStatus);
      if (resSquad) setSquad(resSquad);
      if (resPlan) setPlan(resPlan);
      if (resIntel) setIntelligence(resIntel);
      if (resSchedules) setSchedulesList(resSchedules);
      if (resSched) setCurrentSchedule(resSched);
    } catch (err) {
      console.warn('Erro ao consultar backend local:', err);
    } finally {
      setIsRefreshing(false);
    }
  };

  useEffect(() => {
    fetchData(true);
    const interval = setInterval(() => {
      if (!document.hidden) fetchData(false);
    }, 60000);

    // Verificação silenciosa de atualização OTA 3s após abrir (sem travar inicialização)
    const updTimer = setTimeout(async () => {
      try {
        const st = await fetch('/api/updater/status').then(r => r.json());
        setUpdateStatus(st);
        const cfg = st?.config || {};
        if (cfg.auto_check !== false && (cfg.github_repo || cfg.manifest_url)) {
          const checked = await fetch('/api/updater/check', { method: 'POST' }).then(r => r.json());
          setUpdateStatus(checked);
        }
      } catch {}
    }, 3000);

    return () => {
      clearInterval(interval);
      clearTimeout(updTimer);
    };
  }, []);

  const handleChangeHorizon = async (newHorizon) => {
    setHorizon(newHorizon);
    try { localStorage.setItem('prancheta_horizon', newHorizon); } catch {}
    await fetchData(false, newHorizon, profile);
  };

  const handleChangeProfile = async (newProfile) => {
    setProfile(newProfile);
    try { localStorage.setItem('prancheta_profile', newProfile); } catch {}
    await fetchData(false, horizon, newProfile);
  };

  const handleSelectSchedule = async (scheduleId) => {
    setSelectedScheduleId(scheduleId);
    try {
      const res = await fetch(`/api/schedule?id=${scheduleId}`).then(r => r.json());
      if (res) setCurrentSchedule(res);
    } catch (err) {
      console.error(err);
    }
  };

  const makeLoader = (endpoint, setData, setLoading, setError) => async (force = false) => {
    try {
      setLoading(true);
      setError(null);
      const q = force ? '?force=1' : '';
      const res = await fetch(`${endpoint}${q}`).then(r => r.json());
      if (res && res.ok) setData(res);
      else setError(res?.error || 'Não foi possível consultar o FM27.');
    } catch (err) {
      setError(err?.message || 'Erro de comunicação com o backend local.');
    } finally {
      setLoading(false);
    }
  };

  const fetchAnalyst = makeLoader('/api/analyst', setAnalystData, setAnalystLoading, setAnalystError);
  const fetchOpponent = makeLoader('/api/tactics/opponent', setOppData, setOppLoading, setOppError);
  const fetchSetPieces = makeLoader('/api/tactics/set-pieces', setSpData, setSpLoading, setSpError);
  const fetchLiveMatch = makeLoader('/api/tactics/live-match', setLiveData, setLiveLoading, setLiveError);
  const fetchWindowPlanner = makeLoader('/api/window-planner', setWinData, setWinLoading, setWinError);
  const fetchDynamics = makeLoader('/api/club/dynamics', setDynData, setDynLoading, setDynError);
  const fetchYouthLoans = makeLoader('/api/club/youth-loans', setYouthData, setYouthLoading, setYouthError);

  useEffect(() => {
    if (activeTab === 'analyst' && !analystData && !analystLoading) fetchAnalyst(false);
    if (activeTab === 'opponent' && !oppData && !oppLoading) fetchOpponent(false);
    if (activeTab === 'setpieces' && !spData && !spLoading) fetchSetPieces(false);
    if (activeTab === 'live' && !liveData && !liveLoading) fetchLiveMatch(false);
    if (activeTab === 'window' && !winData && !winLoading) fetchWindowPlanner(false);
    if (activeTab === 'dynamics' && !dynData && !dynLoading) fetchDynamics(false);
    if (activeTab === 'youth' && !youthData && !youthLoading) fetchYouthLoans(false);
  }, [activeTab]);

  const handleApplyCollective = async (changes, skipRefresh = false) => {
    const res = await fetch('/api/apply/collective', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ changes })
    }).then(r => r.json());
    if (res.ok && !skipRefresh) {
      await fetchData(true);
      showToast({ type: 'ok', text: `${res.applied_count ?? 1} sessão(ões) aplicada(s) no FM27!` });
    }
    return res;
  };

  const handleApplyIndividual = async (items, skipRefresh = false) => {
    const res = await fetch('/api/apply/individual', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ items })
    }).then(r => r.json());
    if (res.ok && !skipRefresh) {
      await fetchData(true);
      showToast({ type: 'ok', text: `${res.applied_count ?? 1} ajuste(s) individual(is) aplicado(s)!` });
    }
    return res;
  };

  const handleExportSchedule = async () => {
    try {
      const res = await fetch('/api/export-schedule', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ schedule_id: currentSchedule?.id || selectedScheduleId })
      }).then(r => r.json());
      if (res.success) showToast({ type: 'ok', text: 'Cronograma salvo na pasta /exports!' });
    } catch (err) {
      showToast({ type: 'error', text: err.message });
    }
  };

  const club = status?.club || {};
  const connected = Boolean(status?.connected);
  const isMatchday = Boolean(connected && (club?.match_context?.is_matchday || club?.next_match?.is_matchday));

  // Limpa caches das abas automaticamente se o usuário trocar de save/clube no FM27
  useEffect(() => {
    if (!connected || !club?.name || club.name === 'FM27 Desconectado') return;
    const key = `${club.name}::${club.manager || ''}`;
    if (prevClubKeyRef.current && prevClubKeyRef.current !== key) {
      setAnalystData(null);
      setOppData(null);
      setSpData(null);
      setLiveData(null);
      setWinData(null);
      setDynData(null);
      setYouthData(null);
      showToast({ type: 'ok', text: `Save alterado para ${club.name} — painéis sincronizados!` });
    }
    prevClubKeyRef.current = key;
  }, [connected, club?.name, club?.manager]);
  const editableIndStarters = (plan?.individual_changes || []).filter(i => i.is_starter && i.human_controlled !== false).length;
  const totalPendingChanges = (plan?.collective_changes?.length || 0) + editableIndStarters;
  const clubAlerts = (intelligence?.rotation?.at_risk_starters_count || 0) + (intelligence?.contracts?.summary?.critical_6m || 0);

  const navGroups = [
    {
      title: 'Geral',
      items: [
        { id: 'command', label: 'Início', icon: LayoutDashboard, badge: null },
      ],
    },
    {
      title: 'Tática & Jogo',
      items: [
        { id: 'tactical_pitch', label: 'Prancheta Tática', icon: Target, badge: null },
        { id: 'analyst', label: 'Análise & Partidas', icon: Activity, badge: null },
        { id: 'opponent', label: 'Dossiê Rival', icon: Crosshair, badge: null },
        { id: 'setpieces', label: 'Bolas Paradas', icon: Flag, badge: null },
        { id: 'live', label: 'Beira de Campo', icon: Radio, badge: liveData?.is_live ? 'LIVE' : null, tone: 'emerald' },
      ],
    },
    {
      title: 'Treino & Mercado',
      items: [
        { id: 'training', label: 'Treinos', icon: Dumbbell, badge: totalPendingChanges || null, tone: 'emerald' },
        { id: 'scouting', label: 'Moneyball', icon: Search, badge: null },
        { id: 'window', label: 'Plano de Janela', icon: Wallet, badge: null },
      ],
    },
    {
      title: 'Clube',
      items: [
        { id: 'management', label: 'Gestão & Contratos', icon: Shield, badge: clubAlerts || null, tone: 'amber' },
        { id: 'dynamics', label: 'Vestiário & Moral', icon: HeartHandshake, badge: dynData?.alerts?.length || null, tone: 'amber' },
        { id: 'youth', label: 'Base & Empréstimos', icon: GraduationCap, badge: null },
      ],
    },
  ];

  const allNavItems = navGroups.flatMap(g => g.items);
  const activeNav = allNavItems.find(n => n.id === activeTab) || allNavItems[0];

  return (
    <div className="min-h-screen bg-[#090d16] text-slate-100 flex flex-col lg:flex-row">
      {/* GROUPED CLEAN SIDEBAR */}
      <aside className="w-full lg:w-64 shrink-0 bg-[#0d1322] border-b lg:border-b-0 lg:border-r border-[#1a243b] flex flex-col justify-between lg:sticky lg:top-0 lg:h-screen">
        <div className="p-4 flex-1 min-h-0 flex flex-col gap-4 overflow-y-auto">
          {/* Brand */}
          <div className="flex items-center justify-between px-1 shrink-0">
            <div className="flex items-center gap-2.5">
              <img
                src="/logo.png"
                alt="Prancheta PRO"
                className="w-9 h-9 rounded-xl object-cover border border-emerald-500/35 shadow-md shadow-emerald-500/15"
              />
              <div className="leading-tight">
                <div className="text-sm font-black tracking-tight text-white flex items-center gap-1.5">
                  Prancheta
                  <span className="text-[10px] font-black px-1.5 py-0.5 rounded bg-emerald-500 text-slate-950 tracking-wider">PRO</span>
                </div>
                <div className="text-[10px] font-semibold text-slate-500">Inteligência Tática</div>
              </div>
            </div>
            <span className={`w-2.5 h-2.5 rounded-full ${connected ? 'bg-emerald-400 shadow-[0_0_8px_#34d399]' : 'bg-red-500'}`} title={connected ? `Conectado (v${status?.plugin_version})` : 'FM27 desconectado'} />
          </div>

          {/* Minimal Club Pill */}
          <div className="px-3 py-2 rounded-xl bg-[#121a2d] border border-[#1d2a45] shrink-0">
            <div className="text-xs font-extrabold text-white truncate">{club?.name || 'Aguardando FM27'}</div>
            <div className="text-[11px] text-slate-400 mt-0.5 truncate">
              {club?.game_date || 'Offline'} {club?.next_match?.opponent && club.next_match.opponent !== '—' ? `• vs ${club.next_match.opponent}` : ''}
            </div>
          </div>

          {/* Grouped Navigation */}
          <nav className="space-y-3.5">
            {navGroups.map((group) => (
              <div key={group.title} className="space-y-0.5">
                <div className="px-2.5 pb-1 text-[10px] font-extrabold uppercase tracking-wider text-slate-500">
                  {group.title}
                </div>
                {group.items.map((item) => {
                  const Icon = item.icon;
                  const isActive = activeTab === item.id;
                  return (
                    <button
                      key={item.id}
                      onClick={() => setActiveTab(item.id)}
                      className={`w-full flex items-center justify-between px-3 py-2 rounded-xl text-xs font-bold transition ${
                        isActive
                          ? 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/35'
                          : 'text-slate-400 hover:text-slate-100 hover:bg-[#141e33] border border-transparent'
                      }`}
                    >
                      <span className="flex items-center gap-2.5 truncate">
                        <Icon className="w-4 h-4 shrink-0" />
                        <span className="truncate">{item.label}</span>
                      </span>
                      {item.badge != null && (
                        <span className={`px-1.5 py-0.5 rounded-md text-[10px] font-extrabold shrink-0 ${
                          item.tone === 'amber' ? 'bg-amber-500/20 text-amber-300' : 'bg-emerald-500/20 text-emerald-300'
                        }`}>
                          {item.badge}
                        </span>
                      )}
                    </button>
                  );
                })}
              </div>
            ))}
          </nav>
        </div>

        {/* Footer Controls */}
        <div className="p-4 border-t border-[#1a243b] space-y-2">
          <button
            onClick={() => fetchData(true)}
            disabled={isRefreshing}
            className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-xl bg-[#152036] hover:bg-[#1b2945] border border-[#243559] text-xs font-bold text-slate-200 transition disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 text-emerald-400 ${isRefreshing ? 'animate-spin' : ''}`} />
            {isRefreshing ? 'Sincronizando...' : 'Atualizar'}
          </button>
          <button
            onClick={() => setShowSetup(true)}
            className="w-full flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-lg text-[11px] font-semibold text-slate-400 hover:text-white transition"
          >
            <Settings className="w-3.5 h-3.5" />
            Instalar / Plugin FM27
          </button>
          <button
            onClick={() => setShowUpdateModal(true)}
            className={`w-full flex items-center justify-between px-3 py-1.5 rounded-lg text-[11px] font-semibold transition ${
              updateStatus?.update_available
                ? 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/35'
                : 'text-slate-500 hover:text-slate-200'
            }`}
          >
            <span className="flex items-center gap-1.5">
              <Download className="w-3.5 h-3.5" />
              {updateStatus?.update_available ? `Atualizar v${updateStatus.latest_version}` : 'Atualizações'}
            </span>
            <span className="text-[10px] font-mono opacity-80">v{updateStatus?.current_version || '2.2.0'}</span>
          </button>
        </div>
      </aside>

      {/* MAIN CONTENT */}
      <div className="flex-1 min-w-0 flex flex-col">
        {/* Ultra-Clean Top Bar */}
        <header className="sticky top-0 z-20 bg-[#090d16]/90 backdrop-blur-md border-b border-[#1a243b] px-6 py-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <activeNav.icon className="w-4 h-4 text-emerald-400" />
            <span className="text-sm font-extrabold text-white">{activeNav.label}</span>
          </div>

          {/* Manager Philosophy Profile Switcher */}
          <div className="flex items-center gap-3">
            {updateStatus?.update_available && (
              <button
                onClick={() => setShowUpdateModal(true)}
                className="flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-emerald-500/15 hover:bg-emerald-500/25 border border-emerald-500/40 text-[11px] font-black text-emerald-300 transition"
              >
                <Download className="w-3.5 h-3.5" />
                v{updateStatus.latest_version} disponível
              </button>
            )}
            <div className="flex items-center bg-[#0f1626] border border-[#1d2a45] rounded-lg p-0.5 text-[11px]">
              {PROFILES.map(p => (
                <button
                  key={p.id}
                  onClick={() => handleChangeProfile(p.id)}
                  className={`px-2.5 py-1 rounded-md font-bold transition ${
                    profile === p.id
                      ? 'bg-emerald-500/20 text-emerald-300'
                      : 'text-slate-400 hover:text-slate-200'
                  }`}
                >
                  {p.label}
                </button>
              ))}
            </div>
            <span className="hidden sm:inline text-xs font-extrabold text-emerald-300 bg-[#121a2d] border border-[#1d2a45] px-2.5 py-1 rounded-lg">
              {club?.current_tactic?.tactical_effectiveness?.overall ?? 0}%
            </span>
          </div>
        </header>

        {/* MATCHDAY QUICK-ACTION STRIP (ONLY ON MATCHDAYS) */}
        {isMatchday && (
          <div className="bg-emerald-950/45 border-b border-emerald-500/30 px-6 py-2.5 flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2.5 text-xs">
              <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse shrink-0" />
              <span className="font-black uppercase tracking-wider text-emerald-300">Dia de Jogo</span>
              <span className="text-slate-300 font-semibold">
                vs <strong className="text-white">{club?.next_match?.opponent || 'Adversário'}</strong>
                {club?.next_match?.competition ? ` • ${club.next_match.competition}` : ''}
              </span>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <button
                onClick={() => setActiveTab('opponent')}
                className="px-2.5 py-1 rounded-lg bg-[#0f172a] hover:bg-[#172540] border border-emerald-500/35 text-[11px] font-bold text-emerald-200 transition"
              >
                1. Dossiê Rival
              </button>
              <button
                onClick={() => setActiveTab('management')}
                className="px-2.5 py-1 rounded-lg bg-[#0f172a] hover:bg-[#172540] border border-amber-500/35 text-[11px] font-bold text-amber-200 transition"
              >
                2. Checar Rodízio
              </button>
              <button
                onClick={() => setActiveTab('live')}
                className="px-2.5 py-1 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-[11px] font-black text-slate-950 transition"
              >
                3. Beira de Campo
              </button>
            </div>
          </div>
        )}

        <main className="flex-1 p-5 md:p-7 max-w-[1320px] w-full mx-auto">
          {activeTab === 'command' && (
            <CommandCenterView
              status={status}
              plan={plan}
              intelligence={intelligence}
              onNavigate={(tab) => setActiveTab(tab === 'optimizer' ? 'training' : tab)}
              onOpenSetup={() => setShowSetup(true)}
              onApplyCollective={handleApplyCollective}
              onApplyIndividual={handleApplyIndividual}
              onToast={async (t) => {
                await fetchData(true);
                showToast(t);
              }}
            />
          )}

          {activeTab === 'training' && (
            <div className="space-y-5">
              {/* Clean Training Sub-Nav */}
              <div className="flex items-center gap-1.5 bg-[#0f1626] border border-[#1d2a45] rounded-xl p-1 w-fit">
                {[
                  { id: 'plan', label: 'Plano Automático' },
                  { id: 'calendar', label: 'Calendário (4 sem.)' },
                  { id: 'squad', label: `Elenco (${squad.length})` },
                ].map(st => (
                  <button
                    key={st.id}
                    onClick={() => setTrainingSubTab(st.id)}
                    className={`px-3.5 py-1.5 rounded-lg text-xs font-bold transition ${
                      trainingSubTab === st.id
                        ? 'bg-emerald-500/20 text-emerald-300'
                        : 'text-slate-400 hover:text-white'
                    }`}
                  >
                    {st.label}
                  </button>
                ))}
              </div>

              {trainingSubTab === 'plan' && (
                <OptimizationView
                  plan={plan}
                  club={club}
                  horizon={horizon}
                  onChangeHorizon={handleChangeHorizon}
                  onApplyCollective={handleApplyCollective}
                  onApplyIndividual={handleApplyIndividual}
                />
              )}
              {trainingSubTab === 'calendar' && (
                <TeamTrainingView
                  schedule={currentSchedule}
                  schedulesList={schedulesList}
                  onSelectSchedule={handleSelectSchedule}
                  onExport={handleExportSchedule}
                />
              )}
              {trainingSubTab === 'squad' && (
                <PlayerTrainingView squad={squad} />
              )}
            </div>
          )}

          {activeTab === 'tactical_pitch' && (
            <TacticalPitch
              tactic={club?.current_tactic}
              squad={squad}
              club={club}
            />
          )}

          {activeTab === 'analyst' && (
            <MatchAnalystView
              data={analystData}
              loading={analystLoading}
              error={analystError}
              onRefresh={fetchAnalyst}
            />
          )}

          {activeTab === 'opponent' && (
            <OpponentDossierView
              data={oppData}
              loading={oppLoading}
              error={oppError}
              onRefresh={fetchOpponent}
            />
          )}

          {activeTab === 'setpieces' && (
            <SetPiecesView
              data={spData}
              loading={spLoading}
              error={spError}
              onRefresh={fetchSetPieces}
            />
          )}

          {activeTab === 'live' && (
            <LiveMatchView
              data={liveData}
              loading={liveLoading}
              error={liveError}
              onRefresh={fetchLiveMatch}
            />
          )}

          {activeTab === 'scouting' && (
            <ScoutingMoneyballView club={club} squad={squad} />
          )}

          {activeTab === 'window' && (
            <WindowPlannerView
              data={winData}
              loading={winLoading}
              error={winError}
              onRefresh={fetchWindowPlanner}
            />
          )}

          {activeTab === 'management' && (
            <ClubManagementView intelligence={intelligence} club={club} />
          )}

          {activeTab === 'dynamics' && (
            <DressingRoomView
              data={dynData}
              loading={dynLoading}
              error={dynError}
              onRefresh={fetchDynamics}
            />
          )}

          {activeTab === 'youth' && (
            <YouthLoansView
              data={youthData}
              loading={youthLoading}
              error={youthError}
              onRefresh={fetchYouthLoans}
            />
          )}
        </main>
      </div>

      {/* PLUGIN INSTALLER MODAL */}
      {showSetup && (
        <PluginSetupModal
          onClose={() => setShowSetup(false)}
          connected={connected}
          pluginVersion={status?.plugin_version}
        />
      )}

      {/* AUTO-UPDATER MODAL */}
      {showUpdateModal && (
        <UpdateModal
          onClose={() => setShowUpdateModal(false)}
          updateStatus={updateStatus}
          onStatusChange={setUpdateStatus}
        />
      )}

      {/* FLOATING TOAST */}
      {toast && (
        <div className="fixed bottom-5 right-5 z-50 max-w-sm">
          <div className={`px-4 py-3 rounded-xl border shadow-2xl flex items-center gap-2.5 text-xs font-bold ${
            toast.type === 'ok'
              ? 'bg-emerald-950/95 border-emerald-500/50 text-emerald-200'
              : toast.type === 'warn'
              ? 'bg-amber-950/95 border-amber-500/50 text-amber-200'
              : 'bg-red-950/95 border-red-500/50 text-red-200'
          }`}>
            {toast.type === 'ok' ? <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" /> : <AlertTriangle className="w-4 h-4 shrink-0" />}
            <span className="flex-1">{toast.text}</span>
            <button onClick={() => setToast(null)} className="text-slate-400 hover:text-white">
              <X className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
