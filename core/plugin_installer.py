"""
Prancheta PRO - Automatic BepInEx 6 IL2CPP + Plugin Installer / Detector
Detecta automaticamente pastas do Football Manager 27 em qualquer loja/drive:
  - Steam (via Windows Registry + libraryfolders.vdf)
  - Epic Games (via LauncherInstalled.dat)
  - Xbox App / Microsoft Store (varredura de drives)
Verifica status do BepInEx 6 e FM27AssistantPlugin.dll e instala/atualiza em 1 clique.
"""

import json
import os
import re
import shutil
import sys
import urllib.request
import zipfile

try:
    import winreg
except ImportError:
    winreg = None

BEPINEX_URL = "https://builds.bepinex.dev/projects/bepinex_be/793/BepInEx-Unity.IL2CPP-win-x64-6.0.0-be.793%2Bdbc82f0.zip"
PLUGIN_DLL_NAME = "FM27AssistantPlugin.dll"

COMMON_PATHS = [
    r"D:\XBOX\Football Manager 27\Content",
    r"C:\XboxGames\Football Manager 27\Content",
    r"D:\XboxGames\Football Manager 27\Content",
    r"E:\XboxGames\Football Manager 27\Content",
    r"C:\Program Files (x86)\Steam\steamapps\common\Football Manager 27",
    r"D:\SteamLibrary\steamapps\common\Football Manager 27",
    r"E:\SteamLibrary\steamapps\common\Football Manager 27",
    r"C:\Program Files\Epic Games\FootballManager27",
    r"D:\Epic Games\FootballManager27",
]


def _get_bundled_plugin_dll():
    candidates = []
    if getattr(sys, "frozen", False):
        exe_dir = os.path.dirname(sys.executable)
        candidates.append(os.path.join(exe_dir, "assets", PLUGIN_DLL_NAME))
        candidates.append(os.path.join(exe_dir, PLUGIN_DLL_NAME))
    base_dir = os.path.dirname(os.path.abspath(__file__))
    candidates.extend([
        os.path.join(base_dir, "assets", PLUGIN_DLL_NAME),
        os.path.join(base_dir, "..", "assets", PLUGIN_DLL_NAME),
        os.path.join(base_dir, "..", "plugin", "FM27AssistantPlugin", "bin", "Release", "net6.0", PLUGIN_DLL_NAME),
    ])
    for p in candidates:
        if os.path.exists(p):
            return os.path.abspath(p)
    return None


def _is_valid_fm27_dir(path):
    if not path or not os.path.isdir(path):
        return False
    return os.path.exists(os.path.join(path, "fm.exe")) or os.path.exists(os.path.join(path, "GameAssembly.dll"))


def _detect_steam_fm27_paths():
    paths = []
    steam_roots = [r"C:\Program Files (x86)\Steam", r"C:\Program Files\Steam"]
    if winreg is not None:
        for hive, subkey, valname in [
            (winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", "SteamPath"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Valve\Steam", "InstallPath"),
        ]:
            try:
                with winreg.OpenKey(hive, subkey) as k:
                    val, _ = winreg.QueryValueEx(k, valname)
                    if val:
                        steam_roots.append(os.path.normpath(val))
            except Exception:
                pass

    libs = list(steam_roots)
    for sr in steam_roots:
        vdf = os.path.join(sr, "steamapps", "libraryfolders.vdf")
        if os.path.isfile(vdf):
            try:
                txt = open(vdf, "r", encoding="utf-8", errors="ignore").read()
                for m in re.finditer(r'"path"\s+"([^"]+)"', txt):
                    libs.append(os.path.normpath(m.group(1).replace("\\\\", "\\")))
            except Exception:
                pass

    for lib in libs:
        for folder_name in ("Football Manager 27", "Football Manager 2027"):
            paths.append(os.path.join(lib, "steamapps", "common", folder_name))
    return paths


def _detect_epic_fm27_paths():
    paths = []
    epic_manifest = r"C:\ProgramData\Epic\UnrealEngineLauncher\LauncherInstalled.dat"
    if os.path.isfile(epic_manifest):
        try:
            data = json.load(open(epic_manifest, "r", encoding="utf-8", errors="ignore"))
            for item in data.get("InstallationList", []):
                loc = item.get("InstallLocation") or ""
                if "football" in loc.lower() and ("27" in loc or "manager" in loc.lower()):
                    paths.append(loc)
        except Exception:
            pass
    return paths


def detect_fm27_directories():
    found = []
    seen = set()
    extra = _detect_steam_fm27_paths() + _detect_epic_fm27_paths()
    for drv in ["C", "D", "E", "F", "G", "H"]:
        if not os.path.exists(f"{drv}:\\"):
            continue
        extra.extend([
            f"{drv}:\\XBOX\\Football Manager 27\\Content",
            f"{drv}:\\XboxGames\\Football Manager 27\\Content",
            f"{drv}:\\SteamLibrary\\steamapps\\common\\Football Manager 27",
            f"{drv}:\\Games\\Football Manager 27",
            f"{drv}:\\Jogos\\Football Manager 27",
            f"{drv}:\\Epic Games\\FootballManager27",
        ])
    for p in COMMON_PATHS + extra:
        norm = os.path.normpath(p)
        low = norm.lower()
        if low in seen:
            continue
        seen.add(low)
        if _is_valid_fm27_dir(norm):
            found.append(norm)
    return found


def get_install_status(custom_dir=None):
    dirs = detect_fm27_directories()
    target_dir = custom_dir if (custom_dir and _is_valid_fm27_dir(custom_dir)) else (dirs[0] if dirs else None)

    bepinex_installed = False
    plugin_installed = False
    if target_dir:
        bepinex_installed = os.path.isdir(os.path.join(target_dir, "BepInEx")) and os.path.exists(os.path.join(target_dir, "winhttp.dll"))
        plugin_installed = os.path.exists(os.path.join(target_dir, "BepInEx", "plugins", PLUGIN_DLL_NAME))

    return {
        "detected_dirs": dirs,
        "selected_dir": target_dir,
        "bepinex_installed": bepinex_installed,
        "plugin_installed": plugin_installed,
        "bundled_plugin_ready": _get_bundled_plugin_dll() is not None,
    }


def install_plugin(target_dir):
    if not _is_valid_fm27_dir(target_dir):
        return {"ok": False, "error": "Pasta inválida: selecione a pasta do FM27 que contém o arquivo 'fm.exe'."}

    plugin_src = _get_bundled_plugin_dll()
    if not plugin_src:
        return {"ok": False, "error": "Arquivo FM27AssistantPlugin.dll não encontrado no pacote."}

    bepinex_dir = os.path.join(target_dir, "BepInEx")
    winhttp = os.path.join(target_dir, "winhttp.dll")

    # 1. Instala BepInEx 6 IL2CPP (be.793) se ainda não estiver instalado
    if not (os.path.isdir(bepinex_dir) and os.path.exists(winhttp)):
        tmp_zip = os.path.join(os.environ.get("LOCALAPPDATA", os.path.dirname(os.path.abspath(__file__))), "PranchetaPRO", "bepinex_be793.zip")
        os.makedirs(os.path.dirname(tmp_zip), exist_ok=True)
        try:
            if not os.path.exists(tmp_zip):
                req = urllib.request.Request(BEPINEX_URL, headers={"User-Agent": "PranchetaPRO/2.2"})
                with urllib.request.urlopen(req, timeout=45) as resp, open(tmp_zip, "wb") as out:
                    shutil.copyfileobj(resp, out)
            with zipfile.ZipFile(tmp_zip, "r") as zf:
                zf.extractall(target_dir)
        except Exception as e:
            return {"ok": False, "error": f"Falha ao baixar/extrair BepInEx 6 IL2CPP: {e}"}

    # 2. Copia FM27AssistantPlugin.dll para BepInEx/plugins
    plugins_dir = os.path.join(bepinex_dir, "plugins")
    os.makedirs(plugins_dir, exist_ok=True)
    dst = os.path.join(plugins_dir, PLUGIN_DLL_NAME)
    try:
        shutil.copy2(plugin_src, dst)
    except PermissionError:
        return {"ok": False, "error": "O FM27 está aberto e travou o arquivo do plugin. Feche o FM27 e clique em Instalar novamente."}
    except Exception as e:
        return {"ok": False, "error": f"Falha ao copiar plugin: {e}"}

    return {
        "ok": True,
        "message": f"Plugin instalado com sucesso em {dst}! Abra (ou reinicie) o FM27 para conectar.",
        "status": get_install_status(target_dir)
    }


def uninstall_plugin(target_dir):
    if not target_dir or not os.path.isdir(target_dir):
        return {"ok": False, "error": "Pasta do FM27 não informada."}
    dst = os.path.join(target_dir, "BepInEx", "plugins", PLUGIN_DLL_NAME)
    if os.path.exists(dst):
        try:
            os.remove(dst)
        except PermissionError:
            return {"ok": False, "error": "Feche o FM27 antes de remover o plugin."}
        except Exception as e:
            return {"ok": False, "error": str(e)}
    return {
        "ok": True,
        "message": "Plugin Prancheta PRO removido com sucesso (seus outros mods BepInEx foram preservados).",
        "status": get_install_status(target_dir)
    }
