import React, { useState, useEffect } from 'react';
import { X, CheckCircle2, AlertTriangle, Download, Trash2, FolderOpen, RefreshCw, ShieldCheck } from 'lucide-react';

export default function PluginSetupModal({ onClose, connected, pluginVersion }) {
  const [info, setInfo] = useState(null);
  const [customDir, setCustomDir] = useState('');
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState(null);

  const loadStatus = async (dir = '') => {
    try {
      const q = dir ? `?dir=${encodeURIComponent(dir)}` : '';
      const res = await fetch(`/api/installer/status${q}`).then(r => r.json());
      setInfo(res);
      if (res?.selected_dir && !dir) setCustomDir(res.selected_dir);
    } catch (e) {
      setMsg({ type: 'error', text: e.message });
    }
  };

  useEffect(() => {
    loadStatus();
  }, []);

  const handleInstall = async () => {
    setBusy(true);
    setMsg(null);
    try {
      const res = await fetch('/api/installer/install', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ target_dir: customDir })
      }).then(r => r.json());
      setMsg({ type: res.ok ? 'ok' : 'error', text: res.message || res.error });
      if (res.status) setInfo(res.status);
    } catch (e) {
      setMsg({ type: 'error', text: e.message });
    } finally {
      setBusy(false);
    }
  };

  const handleUninstall = async () => {
    setBusy(true);
    setMsg(null);
    try {
      const res = await fetch('/api/installer/uninstall', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ target_dir: customDir })
      }).then(r => r.json());
      setMsg({ type: res.ok ? 'ok' : 'error', text: res.message || res.error });
      if (res.status) setInfo(res.status);
    } catch (e) {
      setMsg({ type: 'error', text: e.message });
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="bg-[#111827] border border-[#24324e] rounded-2xl max-w-lg w-full shadow-2xl overflow-hidden">
        <div className="px-6 py-4 border-b border-[#1f2b44] flex items-center justify-between">
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-5 h-5 text-emerald-400" />
            <h3 className="text-sm font-black text-white">Instalação do Plugin no FM27</h3>
          </div>
          <button onClick={onClose} className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800">
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="p-6 space-y-5 text-xs">
          {/* Status Checks */}
          <div className="grid grid-cols-3 gap-2.5 text-center">
            <div className="p-3 rounded-xl bg-[#0b101c] border border-[#1d2840]">
              <div className="text-[10px] text-slate-400 font-bold">BepInEx 6</div>
              <div className={`mt-1 font-extrabold ${info?.bepinex_installed ? 'text-emerald-400' : 'text-amber-300'}`}>
                {info?.bepinex_installed ? 'Instalado' : 'Pendente'}
              </div>
            </div>
            <div className="p-3 rounded-xl bg-[#0b101c] border border-[#1d2840]">
              <div className="text-[10px] text-slate-400 font-bold">Plugin FM27</div>
              <div className={`mt-1 font-extrabold ${info?.plugin_installed ? 'text-emerald-400' : 'text-amber-300'}`}>
                {info?.plugin_installed ? 'Instalado' : 'Pendente'}
              </div>
            </div>
            <div className="p-3 rounded-xl bg-[#0b101c] border border-[#1d2840]">
              <div className="text-[10px] text-slate-400 font-bold">Conexão Live</div>
              <div className={`mt-1 font-extrabold ${connected ? 'text-emerald-400' : 'text-slate-400'}`}>
                {connected ? `v${pluginVersion}` : 'Offline'}
              </div>
            </div>
          </div>

          {/* Folder Input */}
          <div className="space-y-1.5">
            <label className="text-[11px] font-bold text-slate-300 flex items-center gap-1.5">
              <FolderOpen className="w-3.5 h-3.5 text-emerald-400" />
              Pasta de instalação do Football Manager 27 (contendo fm.exe)
            </label>
            <div className="flex gap-2">
              <input
                type="text"
                value={customDir}
                onChange={e => setCustomDir(e.target.value)}
                placeholder="Ex: D:\XBOX\Football Manager 27\Content"
                className="flex-1 px-3 py-2 rounded-xl bg-[#0b101c] border border-[#24324e] text-white text-xs focus:outline-none focus:border-emerald-500/50"
              />
              <button
                onClick={() => loadStatus(customDir)}
                className="px-3 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 font-bold"
                title="Verificar pasta"
              >
                <RefreshCw className="w-3.5 h-3.5" />
              </button>
            </div>
            {info?.detected_dirs?.length > 0 && (
              <div className="flex flex-wrap gap-1 pt-1">
                {info.detected_dirs.map(d => (
                  <button
                    key={d}
                    onClick={() => { setCustomDir(d); loadStatus(d); }}
                    className="text-[10px] px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-300 border border-emerald-500/30 hover:bg-emerald-500/20"
                  >
                    Detectado: {d}
                  </button>
                ))}
              </div>
            )}
          </div>

          {msg && (
            <div className={`p-3 rounded-xl border flex items-center gap-2 font-semibold ${
              msg.type === 'ok'
                ? 'bg-emerald-950/50 border-emerald-500/40 text-emerald-200'
                : 'bg-red-950/50 border-red-500/40 text-red-200'
            }`}>
              {msg.type === 'ok' ? <CheckCircle2 className="w-4 h-4 shrink-0" /> : <AlertTriangle className="w-4 h-4 shrink-0" />}
              <span>{msg.text}</span>
            </div>
          )}

          {/* Actions */}
          <div className="flex items-center justify-between gap-3 pt-2 border-t border-[#1f2b44]">
            <button
              onClick={handleUninstall}
              disabled={busy || !info?.plugin_installed}
              className="flex items-center gap-1.5 px-3.5 py-2.5 rounded-xl bg-red-500/10 hover:bg-red-500/20 disabled:opacity-40 text-red-300 border border-red-500/30 font-bold transition"
            >
              <Trash2 className="w-3.5 h-3.5" />
              Remover Plugin
            </button>
            <button
              onClick={handleInstall}
              disabled={busy || !customDir.trim()}
              className="flex items-center gap-1.5 px-5 py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 disabled:opacity-40 text-slate-950 font-black transition"
            >
              <Download className="w-4 h-4" />
              {busy ? 'Processando...' : info?.plugin_installed ? 'Atualizar Plugin' : 'Instalar em 1 Clique'}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
