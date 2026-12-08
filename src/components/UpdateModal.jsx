import React, { useState, useEffect } from 'react';
import {
  X, Download, RefreshCw, CheckCircle2, AlertTriangle,
  Sparkles, Settings2, RotateCw, ShieldCheck
} from 'lucide-react';

export default function UpdateModal({ onClose, updateStatus, onStatusChange }) {
  const [st, setSt] = useState(updateStatus || null);
  const [showConfig, setShowConfig] = useState(false);
  const [ghRepo, setGhRepo] = useState(updateStatus?.config?.github_repo || '');
  const [manifestUrl, setManifestUrl] = useState(updateStatus?.config?.manifest_url || '');
  const [autoCheck, setAutoCheck] = useState(updateStatus?.config?.auto_check !== false);
  const [savingCfg, setSavingCfg] = useState(false);
  const [cfgSaved, setCfgSaved] = useState(false);

  const syncStatus = async () => {
    try {
      const res = await fetch('/api/updater/status').then(r => r.json());
      setSt(res);
      onStatusChange?.(res);
      if (res?.config) {
        setGhRepo(prev => prev || res.config.github_repo || '');
        setManifestUrl(prev => prev || res.config.manifest_url || '');
        setAutoCheck(res.config.auto_check !== false);
      }
      return res;
    } catch {
      return null;
    }
  };

  useEffect(() => {
    syncStatus();
  }, []);

  // Poll progresso enquanto baixa ou aplica atualização
  useEffect(() => {
    if (!st || !['downloading', 'applying'].includes(st.state)) return;
    const id = setInterval(() => {
      syncStatus();
    }, 500);
    return () => clearInterval(id);
  }, [st?.state]);

  const handleCheck = async () => {
    setSt(prev => ({ ...(prev || {}), state: 'checking', message: 'Verificando atualizações...' }));
    try {
      const res = await fetch('/api/updater/check', { method: 'POST' }).then(r => r.json());
      setSt(res);
      onStatusChange?.(res);
    } catch (e) {
      setSt(prev => ({ ...(prev || {}), state: 'error', error: e.message, message: e.message }));
    }
  };

  const handleInstall = async () => {
    try {
      const res = await fetch('/api/updater/install', { method: 'POST' }).then(r => r.json());
      if (res?.ok) {
        await syncStatus();
      } else {
        setSt(prev => ({ ...(prev || {}), state: 'error', error: res?.error || 'Falha ao iniciar atualização.' }));
      }
    } catch (e) {
      setSt(prev => ({ ...(prev || {}), state: 'error', error: e.message }));
    }
  };

  const handleSaveConfig = async () => {
    setSavingCfg(true);
    setCfgSaved(false);
    try {
      const res = await fetch('/api/updater/config', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          github_repo: ghRepo.trim(),
          manifest_url: manifestUrl.trim(),
          auto_check: autoCheck,
        }),
      }).then(r => r.json());
      if (res?.ok && res.status) {
        setSt(res.status);
        onStatusChange?.(res.status);
        setCfgSaved(true);
        setTimeout(() => setCfgSaved(false), 2500);
      }
    } finally {
      setSavingCfg(false);
    }
  };

  const busy = ['checking', 'downloading', 'applying'].includes(st?.state);
  const hasSource = Boolean((st?.config?.github_repo || '').trim() || (st?.config?.manifest_url || '').trim());

  return (
    <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="bg-[#101726] border border-[#24324e] rounded-2xl max-w-lg w-full shadow-2xl overflow-hidden">
        {/* Header */}
        <div className="px-6 py-4 border-b border-[#1d2a45] flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <Sparkles className="w-5 h-5 text-emerald-400" />
            <div>
              <h3 className="text-sm font-black text-white">Atualizações Automáticas — Prancheta PRO</h3>
              <p className="text-[11px] text-slate-400">Versão instalada: <strong className="text-slate-200">v{st?.current_version || '2.2.0'}</strong></p>
            </div>
          </div>
          <button onClick={onClose} className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800">
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="p-6 space-y-4 text-xs">
          {/* Status Card */}
          <div className={`p-4 rounded-xl border space-y-2.5 ${
            st?.state === 'available'
              ? 'bg-emerald-950/35 border-emerald-500/40'
              : st?.state === 'hot_applied' || st?.state === 'restarted'
              ? 'bg-emerald-950/50 border-emerald-400/50'
              : st?.state === 'error'
              ? 'bg-red-950/35 border-red-500/40'
              : 'bg-[#0b1120] border-[#1d2a45]'
          }`}>
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2 font-extrabold text-white">
                {st?.state === 'available' && <Download className="w-4 h-4 text-emerald-400" />}
                {(st?.state === 'up_to_date' || st?.state === 'hot_applied' || st?.state === 'restarted') && <CheckCircle2 className="w-4 h-4 text-emerald-400" />}
                {st?.state === 'error' && <AlertTriangle className="w-4 h-4 text-red-400" />}
                {busy && <RefreshCw className="w-4 h-4 text-emerald-400 animate-spin" />}
                <span>
                  {st?.state === 'available'
                    ? `Nova versão v${st.latest_version} pronta!`
                    : st?.state === 'hot_applied'
                    ? `Atualizado para v${st.current_version}!`
                    : st?.state === 'restarted'
                    ? 'Reiniciando Prancheta PRO...'
                    : st?.state === 'up_to_date'
                    ? 'Você já está na versão mais recente'
                    : st?.state === 'unconfigured'
                    ? 'Canal de atualizações não configurado'
                    : st?.message || 'Pronto para verificar atualizações'}
                </span>
              </div>
              {st?.update_kind && st?.state === 'available' && (
                <span className="text-[10px] font-black px-2 py-0.5 rounded-md bg-emerald-500/20 text-emerald-300 shrink-0">
                  {st.update_kind === 'hot_patch' ? 'Hot-Patch Rápido' : 'Atualização Completa'}
                </span>
              )}
            </div>

            {st?.message && st?.state !== 'available' && (
              <p className="text-slate-300 leading-relaxed">{st.message}</p>
            )}

            {st?.state === 'available' && (
              <div className="space-y-1.5">
                {st.released_at && <div className="text-[11px] text-slate-400">Publicado em {st.released_at}</div>}
                {st.notes && (
                  <div className="p-3 rounded-lg bg-[#090d16]/70 border border-white/5 text-slate-200 whitespace-pre-line leading-relaxed max-h-36 overflow-y-auto">
                    {st.notes}
                  </div>
                )}
              </div>
            )}

            {(st?.state === 'downloading' || st?.state === 'applying') && (
              <div className="space-y-1.5 pt-1">
                <div className="flex justify-between text-[11px] font-bold text-emerald-300">
                  <span>{st.message}</span>
                  <span>{st.progress_pct ?? 0}%</span>
                </div>
                <div className="h-2 rounded-full bg-slate-800 overflow-hidden">
                  <div
                    className="h-full bg-emerald-400 transition-all duration-300"
                    style={{ width: `${Math.max(4, st.progress_pct ?? 0)}%` }}
                  />
                </div>
              </div>
            )}
          </div>

          {/* Primary Actions */}
          <div className="flex flex-wrap items-center gap-2.5">
            {st?.state === 'hot_applied' ? (
              <button
                onClick={() => window.location.reload()}
                className="flex-1 flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-black transition"
              >
                <RotateCw className="w-4 h-4" />
                Recarregar Prancheta PRO Agora
              </button>
            ) : st?.state === 'available' ? (
              <button
                disabled={busy}
                onClick={handleInstall}
                className="flex-1 flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 disabled:opacity-50 text-slate-950 font-black transition"
              >
                <Download className="w-4 h-4" />
                Baixar e Instalar v{st.latest_version}
              </button>
            ) : (
              <button
                disabled={busy || !hasSource}
                onClick={handleCheck}
                className="flex-1 flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 disabled:bg-[#18233a] disabled:text-slate-400 text-slate-950 font-black transition"
              >
                <RefreshCw className={`w-4 h-4 ${busy ? 'animate-spin' : ''}`} />
                {busy ? 'Verificando...' : 'Verificar Atualizações Agora'}
              </button>
            )}

            <button
              onClick={() => setShowConfig(v => !v)}
              className="flex items-center gap-1.5 px-3.5 py-2.5 rounded-xl bg-[#152036] hover:bg-[#1c2b48] border border-[#243559] text-slate-200 font-bold transition"
            >
              <Settings2 className="w-4 h-4" />
              Canal
            </button>
          </div>

          {/* Config Section (Collapsible — auto-expanded if unconfigured) */}
          {(showConfig || !hasSource) && (
            <div className="p-4 rounded-xl bg-[#0b1120] border border-[#1d2a45] space-y-3">
              <div className="flex items-center gap-1.5 text-[11px] font-extrabold uppercase tracking-wider text-slate-400">
                <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" />
                Origem das Atualizações Automáticas
              </div>
              <p className="text-[11px] text-slate-400 leading-relaxed">
                Conecte um repositório <strong>GitHub Releases</strong> ou uma URL HTTPS de <code className="text-emerald-300">manifest.json</code>. Pré-preenchendo o arquivo <code className="text-slate-300">update_config.json</code> antes de distribuir, seus usuários recebem updates automaticamente!
              </p>

              <div className="space-y-2">
                <label className="block space-y-1">
                  <span className="text-[11px] font-bold text-slate-300">Repositório GitHub (ex: usuario/prancheta-pro)</span>
                  <input
                    type="text"
                    value={ghRepo}
                    onChange={e => setGhRepo(e.target.value)}
                    placeholder="seu-usuario/prancheta-pro"
                    className="w-full px-3 py-2 rounded-lg bg-[#101726] border border-[#243559] text-white text-xs focus:outline-none focus:border-emerald-500"
                  />
                </label>

                <label className="block space-y-1">
                  <span className="text-[11px] font-bold text-slate-300">Ou URL direta do manifest.json (HTTPS)</span>
                  <input
                    type="text"
                    value={manifestUrl}
                    onChange={e => setManifestUrl(e.target.value)}
                    placeholder="https://seudominio.com/prancheta/manifest.json"
                    className="w-full px-3 py-2 rounded-lg bg-[#101726] border border-[#243559] text-white text-xs focus:outline-none focus:border-emerald-500"
                  />
                </label>

                <label className="flex items-center gap-2 pt-1 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={autoCheck}
                    onChange={e => setAutoCheck(e.target.checked)}
                    className="rounded accent-emerald-500"
                  />
                  <span className="text-[11px] text-slate-300">Verificar automaticamente ao abrir o Prancheta PRO</span>
                </label>
              </div>

              <div className="flex items-center justify-between pt-1">
                <span className="text-[11px] text-emerald-400 font-bold">
                  {cfgSaved ? 'Configuração salva!' : ''}
                </span>
                <button
                  disabled={savingCfg}
                  onClick={handleSaveConfig}
                  className="px-3.5 py-1.5 rounded-lg bg-emerald-500/20 hover:bg-emerald-500/30 border border-emerald-500/40 text-emerald-300 font-bold text-xs transition"
                >
                  {savingCfg ? 'Salvando...' : 'Salvar Canal'}
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
