"""
Prancheta PRO - Auto-Updater Engine (OTA)
Permite que o aplicativo receba melhorias e correções de compatibilidade com patches
do FM27 automaticamente, sem que o usuário precise baixar o executável novamente.

Suporta dois modos transparentes:
  1. Hot-Patch (instantâneo, ~150 KB): atualiza apenas `dist/` (interface) e/ou
     `FM27AssistantPlugin.dll` (copiando inclusive para a pasta BepInEx/plugins do FM27).
  2. Atualização Completa/Core (ZIP): baixa o pacote, valida SHA-256, fecha o processo
     com segurança, substitui os binários e reabre o PranchetaPRO.exe automaticamente.

Fontes suportadas em `update_config.json`:
  - `manifest_url`: URL direta para um `manifest.json` (HTTPS ou localhost p/ testes)
  - `github_repo`:  "usuario/repositorio" (usa GitHub Releases API automaticamente)
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
import zipfile

from plugin_installer import get_install_status

APP_VERSION = "2.3.0"


def _get_app_root():
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def _get_data_dir():
    if getattr(sys, "frozen", False):
        return os.path.join(os.environ.get("LOCALAPPDATA", _get_app_root()), "PranchetaPRO")
    return os.path.join(_get_app_root(), "data")


def _config_path():
    # Config ao lado do executável (para distribuição pré-configurada), com override em %LOCALAPPDATA%
    local_cfg = os.path.join(_get_data_dir(), "update_config.json")
    app_cfg = os.path.join(_get_app_root(), "update_config.json")
    return local_cfg if os.path.isfile(local_cfg) else app_cfg


def _version_file_path():
    return os.path.join(_get_app_root(), "version.json")


def get_current_version():
    vf = _version_file_path()
    if os.path.isfile(vf):
        try:
            with open(vf, "r", encoding="utf-8") as f:
                data = json.load(f)
                if data.get("version"):
                    return str(data["version"]).lstrip("v").strip()
        except Exception:
            pass
    return APP_VERSION


def _save_current_version(ver):
    try:
        with open(_version_file_path(), "w", encoding="utf-8") as f:
            json.dump({"version": str(ver).lstrip("v").strip(), "updated_at": time.strftime("%Y-%m-%d %H:%M:%S")}, f, indent=2)
    except Exception:
        pass


def load_update_config():
    default_cfg = {
        "auto_check": True,
        "github_repo": "",
        "manifest_url": "",
        "channel": "stable",
    }
    # Carrega base do app e sobrescreve com config do usuário se existir
    for p in (os.path.join(_get_app_root(), "update_config.json"), os.path.join(_get_data_dir(), "update_config.json")):
        if os.path.isfile(p):
            try:
                with open(p, "r", encoding="utf-8") as f:
                    d = json.load(f)
                    if isinstance(d, dict):
                        default_cfg.update(d)
            except Exception:
                pass
    return default_cfg


def save_update_config(new_cfg):
    cfg = load_update_config()
    for k in ("auto_check", "github_repo", "manifest_url", "channel"):
        if k in new_cfg:
            val = new_cfg[k]
            cfg[k] = val.strip() if isinstance(val, str) else val
    target = os.path.join(_get_data_dir(), "update_config.json")
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)
    return cfg


def _parse_semver(v):
    clean = str(v or "0.0.0").lstrip("vV").split("-")[0].strip()
    parts = []
    for x in clean.split("."):
        try:
            parts.append(int(x))
        except ValueError:
            parts.append(0)
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts[:3])


def _is_url_safe(url):
    if not url:
        return False
    p = urllib.parse.urlparse(url)
    if p.scheme == "https":
        return bool(p.netloc)
    if p.scheme == "http" and p.hostname in ("127.0.0.1", "localhost"):
        return True
    return False


def _http_get_json(url, timeout=8):
    if not _is_url_safe(url):
        raise ValueError("URL de atualização inválida (use HTTPS).")
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": f"PranchetaPRO/{get_current_version()}",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().lower()


def _safe_extract_zip(zip_path, dest_dir):
    dest_abs = os.path.abspath(dest_dir)
    os.makedirs(dest_abs, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        for member in zf.infolist():
            target = os.path.abspath(os.path.join(dest_abs, member.filename))
            if not target.startswith(dest_abs + os.sep) and target != dest_abs:
                raise ValueError(f"Caminho inválido dentro do pacote ZIP: {member.filename}")
        zf.extractall(dest_abs)


class AutoUpdater:
    def __init__(self):
        self._lock = threading.Lock()
        self._state = {
            "state": "idle",  # idle | checking | available | up_to_date | downloading | applying | restarted | hot_applied | error | unconfigured
            "current_version": get_current_version(),
            "latest_version": None,
            "update_available": False,
            "update_kind": None,  # hot_patch | full_zip
            "notes": "",
            "released_at": "",
            "progress_pct": 0,
            "message": "",
            "error": None,
            "manifest": None,
            "last_checked": None,
            "requires_reload": False,
            "plugin_updated": False,
        }

    def get_status(self):
        with self._lock:
            st = dict(self._state)
        st["current_version"] = get_current_version()
        st["config"] = load_update_config()
        st.pop("manifest", None)
        return st

    def _set(self, **kwargs):
        with self._lock:
            self._state.update(kwargs)

    def _fetch_remote_manifest(self, cfg):
        manifest_url = (cfg.get("manifest_url") or "").strip()
        gh_repo = (cfg.get("github_repo") or "").strip().strip("/")

        if manifest_url:
            return _http_get_json(manifest_url, timeout=8)

        if gh_repo:
            # Caminho principal via CDN do GitHub (sem limite de API rate-limit!)
            direct_manifest = f"https://github.com/{gh_repo}/releases/latest/download/manifest.json"
            try:
                m = _http_get_json(direct_manifest, timeout=8)
                if isinstance(m, dict) and m.get("version"):
                    return m
            except Exception:
                pass

            # Fallback via GitHub Releases API (caso release antiga nao tenha manifest.json)
            api_url = f"https://api.github.com/repos/{gh_repo}/releases/latest"
            rel = _http_get_json(api_url, timeout=8)
            tag = str(rel.get("tag_name") or "").lstrip("vV")
            notes = rel.get("body") or ""
            released_at = (rel.get("published_at") or "")[:10]
            assets = rel.get("assets") or []

            # Se a release contiver um manifest.json oficial, usa-o (permite hot-patch + SHA-256!)
            for a in assets:
                if (a.get("name") or "").lower() == "manifest.json" and a.get("browser_download_url"):
                    m = _http_get_json(a["browser_download_url"], timeout=8)
                    if not m.get("notes") and notes:
                        m["notes"] = notes
                    if not m.get("released_at") and released_at:
                        m["released_at"] = released_at
                    return m

            # Fallback direto para o ZIP da release no GitHub
            zip_url = None
            for a in assets:
                nm = (a.get("name") or "").lower()
                if nm.endswith(".zip") and ("prancheta" in nm or "win64" in nm):
                    zip_url = a.get("browser_download_url")
                    break
            return {
                "version": tag,
                "released_at": released_at,
                "notes": notes,
                "zip_url": zip_url,
            }

        return None

    def check_for_updates(self):
        cfg = load_update_config()
        cur_ver = get_current_version()
        if not (cfg.get("manifest_url") or cfg.get("github_repo")):
            self._set(
                state="unconfigured",
                current_version=cur_ver,
                update_available=False,
                error=None,
                message="Configure um repositório GitHub ou URL de manifesto para ativar atualizações automáticas.",
                last_checked=time.strftime("%H:%M:%S"),
            )
            return self.get_status()

        self._set(state="checking", current_version=cur_ver, error=None, message="Verificando atualizações...")
        try:
            manifest = self._fetch_remote_manifest(cfg)
            if not isinstance(manifest, dict) or not manifest.get("version"):
                raise ValueError("Manifesto de atualização sem número de versão válido.")

            latest_ver = str(manifest["version"]).lstrip("vV").strip()
            is_newer = _parse_semver(latest_ver) > _parse_semver(cur_ver)

            hot = manifest.get("hot_patch") if isinstance(manifest.get("hot_patch"), dict) else None
            has_hot = bool(hot and (hot.get("dist_zip_url") or hot.get("plugin_dll_url")))
            needs_binary = bool(manifest.get("requires_full_update")) or (not has_hot and bool(manifest.get("zip_url")))
            update_kind = "full_zip" if needs_binary else ("hot_patch" if has_hot else "full_zip")

            self._set(
                state="available" if is_newer else "up_to_date",
                current_version=cur_ver,
                latest_version=latest_ver,
                update_available=is_newer,
                update_kind=update_kind if is_newer else None,
                notes=str(manifest.get("notes") or ""),
                released_at=str(manifest.get("released_at") or ""),
                manifest=manifest,
                error=None,
                requires_reload=False,
                plugin_updated=False,
                message=(
                    f"Nova versão v{latest_ver} disponível!" if is_newer
                    else f"Prancheta PRO v{cur_ver} já está na versão mais recente."
                ),
                last_checked=time.strftime("%H:%M:%S"),
            )
        except Exception as e:
            self._set(
                state="error",
                current_version=cur_ver,
                error=str(e),
                message=f"Não foi possível verificar atualizações: {e}",
                last_checked=time.strftime("%H:%M:%S"),
            )
        return self.get_status()

    def _download_file(self, url, dest_path, expected_sha256=None, base_pct=0, span_pct=80):
        if not _is_url_safe(url):
            raise ValueError(f"URL insegura bloqueada: {url}")
        req = urllib.request.Request(url, headers={"User-Agent": f"PranchetaPRO/{get_current_version()}"})
        os.makedirs(os.path.dirname(dest_path), exist_ok=True)
        with urllib.request.urlopen(req, timeout=30) as r:
            total = int(r.headers.get("Content-Length") or 0)
            downloaded = 0
            with open(dest_path, "wb") as f:
                while True:
                    chunk = r.read(65536)
                    if not chunk:
                        break
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total > 0:
                        pct = base_pct + int((downloaded / total) * span_pct)
                        self._set(progress_pct=min(95, pct))

        if expected_sha256:
            actual = _sha256_file(dest_path)
            if actual != expected_sha256.strip().lower():
                try:
                    os.remove(dest_path)
                except Exception:
                    pass
                raise ValueError(f"Falha na verificação SHA-256 (esperado {expected_sha256[:12]}..., obtido {actual[:12]}...).")

    def _sync_plugin_to_fm27(self, new_dll_path):
        """Se o plugin já estiver instalado na pasta do FM27, atualiza a DLL lá automaticamente!"""
        try:
            st = get_install_status()
            target_dir = st.get("selected_dir")
            if target_dir and st.get("bepinex_installed"):
                plugin_dest = os.path.join(target_dir, "BepInEx", "plugins", "FM27AssistantPlugin.dll")
                os.makedirs(os.path.dirname(plugin_dest), exist_ok=True)
                shutil.copy2(new_dll_path, plugin_dest)
                return True
        except Exception:
            pass
        return False

    def start_install(self):
        with self._lock:
            if self._state["state"] in ("downloading", "applying"):
                return {"ok": False, "error": "Atualização já está em andamento."}
            manifest = self._state.get("manifest")
            if not manifest or not self._state.get("update_available"):
                return {"ok": False, "error": "Nenhuma atualização disponível para instalar."}

        t = threading.Thread(target=self._run_install_worker, args=(manifest,), daemon=True)
        t.start()
        return {"ok": True, "message": "Download da atualização iniciado."}

    def _run_install_worker(self, manifest):
        staging = os.path.join(_get_data_dir(), "update_staging")
        app_root = _get_app_root()
        latest_ver = str(manifest.get("version") or "").lstrip("vV").strip()

        try:
            shutil.rmtree(staging, ignore_errors=True)
            os.makedirs(staging, exist_ok=True)

            hot = manifest.get("hot_patch") if isinstance(manifest.get("hot_patch"), dict) else None
            use_hot = bool(hot and (hot.get("dist_zip_url") or hot.get("plugin_dll_url")) and not manifest.get("requires_full_update"))

            if use_hot:
                self._set(state="downloading", progress_pct=10, message=f"Baixando atualização rápida v{latest_ver}...")
                plugin_updated = False

                if hot.get("dist_zip_url"):
                    dist_zip = os.path.join(staging, "dist.zip")
                    self._download_file(hot["dist_zip_url"], dist_zip, hot.get("dist_sha256"), base_pct=10, span_pct=45)
                    self._set(state="applying", progress_pct=60, message="Aplicando nova interface (HUD)...")
                    ext_dist = os.path.join(staging, "dist_extracted")
                    _safe_extract_zip(dist_zip, ext_dist)
                    # Suporta ZIP contendo index.html na raiz ou dentro de dist/
                    src_dist = os.path.join(ext_dist, "dist") if os.path.isfile(os.path.join(ext_dist, "dist", "index.html")) else ext_dist
                    if not os.path.isfile(os.path.join(src_dist, "index.html")):
                        raise ValueError("Pacote dist.zip inválido (index.html não encontrado).")
                    dest_dist = os.path.join(app_root, "dist")
                    backup_dist = os.path.join(staging, "dist_backup")
                    if os.path.isdir(dest_dist):
                        shutil.move(dest_dist, backup_dist)
                    try:
                        shutil.copytree(src_dist, dest_dist)
                    except Exception:
                        if os.path.isdir(backup_dist):
                            shutil.move(backup_dist, dest_dist)
                        raise

                if hot.get("plugin_dll_url"):
                    self._set(state="downloading", progress_pct=70, message="Atualizando plugin de ponte do FM27...")
                    dll_tmp = os.path.join(staging, "FM27AssistantPlugin.dll")
                    self._download_file(hot["plugin_dll_url"], dll_tmp, hot.get("plugin_sha256"), base_pct=70, span_pct=20)
                    assets_dll = os.path.join(app_root, "assets", "FM27AssistantPlugin.dll")
                    os.makedirs(os.path.dirname(assets_dll), exist_ok=True)
                    shutil.copy2(dll_tmp, assets_dll)
                    plugin_updated = self._sync_plugin_to_fm27(assets_dll)

                _save_current_version(latest_ver)
                shutil.rmtree(staging, ignore_errors=True)
                self._set(
                    state="hot_applied",
                    current_version=latest_ver,
                    update_available=False,
                    progress_pct=100,
                    requires_reload=True,
                    plugin_updated=plugin_updated,
                    message=(
                        f"Atualizado para v{latest_ver}!"
                        + (" Plugin do FM27 atualizado automaticamente (reinicie o FM27 para ativar a nova DLL)." if plugin_updated else " Clique em Recarregar para ver as novidades.")
                    ),
                )
                return

            # MODO COMPLETO (ZIP): baixa pacote completo, prepara swap atômico e reinicia PranchetaPRO.exe
            zip_url = manifest.get("zip_url")
            if not zip_url:
                raise ValueError("Manifesto não contém link de download (zip_url ou hot_patch).")

            self._set(state="downloading", progress_pct=5, message=f"Baixando Prancheta PRO v{latest_ver}...")
            pkg_zip = os.path.join(staging, "update.zip")
            self._download_file(zip_url, pkg_zip, manifest.get("sha256"), base_pct=5, span_pct=75)

            self._set(state="applying", progress_pct=85, message="Extraindo pacote e validando arquivos...")
            ext_dir = os.path.join(staging, "extracted")
            _safe_extract_zip(pkg_zip, ext_dir)

            # Detecta se o ZIP tem uma subpasta raiz única
            entries = [e for e in os.listdir(ext_dir) if not e.startswith("__MACOSX")]
            src_root = os.path.join(ext_dir, entries[0]) if (len(entries) == 1 and os.path.isdir(os.path.join(ext_dir, entries[0]))) else ext_dir

            # Atualiza DLL no FM27 se houver nova DLL no pacote
            new_dll = os.path.join(src_root, "assets", "FM27AssistantPlugin.dll")
            plugin_updated = False
            if os.path.isfile(new_dll):
                plugin_updated = self._sync_plugin_to_fm27(new_dll)

            # Em modo empacotado (.exe), dispara script PowerShell de swap + reinício automático
            if getattr(sys, "frozen", False):
                self._set(state="applying", progress_pct=95, message="Reiniciando Prancheta PRO para finalizar a atualização...")
                self._spawn_windows_swap_script(src_root, app_root, latest_ver, staging)
                self._set(
                    state="restarted",
                    progress_pct=100,
                    plugin_updated=plugin_updated,
                    message="Atualização aplicada! O Prancheta PRO será reiniciado em instantes...",
                )
            else:
                # Em modo dev (python server.py), copia apenas dist/ e assets/ sem matar o Python dev
                if os.path.isdir(os.path.join(src_root, "dist")):
                    shutil.rmtree(os.path.join(app_root, "dist"), ignore_errors=True)
                    shutil.copytree(os.path.join(src_root, "dist"), os.path.join(app_root, "dist"))
                _save_current_version(latest_ver)
                shutil.rmtree(staging, ignore_errors=True)
                self._set(
                    state="hot_applied",
                    current_version=latest_ver,
                    update_available=False,
                    progress_pct=100,
                    requires_reload=True,
                    plugin_updated=plugin_updated,
                    message=f"Atualização v{latest_ver} aplicada em modo dev!",
                )

        except Exception as e:
            self._set(
                state="error",
                progress_pct=0,
                error=str(e),
                message=f"Falha ao instalar atualização: {e}",
            )

    def _spawn_windows_swap_script(self, src_root, app_root, latest_ver, staging):
        ps_path = os.path.join(staging, "apply_update.ps1")
        exe_path = os.path.join(app_root, "PranchetaPRO.exe")
        script = f"""
$ErrorActionPreference = 'SilentlyContinue'
Start-Sleep -Seconds 2
Get-Process PranchetaPRO, fm27-core -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Milliseconds 900

$src = '{src_root.replace("'", "''")}'
$dst = '{app_root.replace("'", "''")}'

# Copia tudo preservando update_config.json local se existir
Get-ChildItem -Path $src | ForEach-Object {{
    if ($_.Name -eq 'update_config.json' -and (Test-Path (Join-Path $dst 'update_config.json'))) {{
        return
    }}
    $target = Join-Path $dst $_.Name
    if ($_.PSIsContainer) {{
        if (Test-Path $target) {{ Remove-Item -Recurse -Force $target }}
        Copy-Item -Path $_.FullName -Destination $target -Recurse -Force
    }} else {{
        Copy-Item -Path $_.FullName -Destination $target -Force
    }}
}}

'{{"version":"{latest_ver}"}}' | Set-Content -Path (Join-Path $dst 'version.json') -Encoding UTF8

if (Test-Path '{exe_path.replace("'", "''")}') {{
    Start-Process -FilePath '{exe_path.replace("'", "''")}' -WorkingDirectory $dst
}}

Start-Sleep -Seconds 2
Remove-Item -Recurse -Force '{staging.replace("'", "''")}'
"""
        with open(ps_path, "w", encoding="utf-8") as f:
            f.write(script)

        creation_flags = 0x08000000 | 0x00000008  # CREATE_NO_WINDOW | DETACHED_PROCESS
        subprocess.Popen(
            ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden", "-File", ps_path],
            creationflags=creation_flags,
            close_fds=True,
        )


updater = AutoUpdater()
