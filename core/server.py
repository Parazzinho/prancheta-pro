"""
FM27 Assistant - Local Micro-Server API (v2.3)
Serve leitura 100% real do FM27 (Tática, 11 Titulares Reais, Eficácia Tática Oficial,
8 Áreas Táticas, Horizonte Mensal de 4 Semanas, Elenco Completo, Cadência Mensal,
Motor Moneyball de Transferências & Observações) + Escrita Automática no Jogo.
"""

import http.server
import json
import urllib.parse
import os
import sys
import mimetypes
import time
import threading

from bepinex_bridge import BepInExLiveClient
from individual_trainer import analyze_squad
from tactical_engine import get_schedule, list_available_schedules
from tactical_optimizer import build_optimization_plan
from in_game_applier import apply_individual_change, apply_collective_change
from cadence_tracker import get_cadence_status, record_calibration
from moneyball_engine import run_moneyball_scan
from match_analyst import analyze_team_performance
from tactical_extras import build_opponent_dossier, build_set_piece_plan, get_live_match_companion
from club_extras import build_window_planner, build_youth_and_loans, build_dressing_room
from plugin_installer import get_install_status, install_plugin, uninstall_plugin
from auto_updater import updater, save_update_config
from club_intelligence import (
    build_rotation_advice,
    build_contracts_radar,
    build_staff_audit,
    record_evolution_snapshot,
    get_evolution_history,
)

PORT = 3827
bridge = BepInExLiveClient()

# Cache inteligente por (rota, clube, data_no_jogo) com TTL de 180s
# Invalida automaticamente ao avancar a data no save, trocar de clube ou receber ?force=1
_MODULE_CACHE = {}
_MODULE_CACHE_LOCK = threading.Lock()
_MODULE_CACHE_TTL = 180.0


def _cached_module(path, snap, force, compute_fn):
    club = snap.get("club") or {}
    ctx_key = f"{(club.get('name') or '').strip().lower()}|{club.get('game_date_iso') or ''}"
    now = time.time()
    with _MODULE_CACHE_LOCK:
        entry = _MODULE_CACHE.get(path)
        if not force and entry and entry["ctx"] == ctx_key and (now - entry["ts"]) < _MODULE_CACHE_TTL:
            return entry["data"]
    result = compute_fn(snap)
    if isinstance(result, dict) and result.get("ok"):
        with _MODULE_CACHE_LOCK:
            _MODULE_CACHE[path] = {"ctx": ctx_key, "ts": time.time(), "data": result}
    return result


def _resolve_dist_dir():
    # Suporta execucao normal (dev) e empacotado via PyInstaller (_MEIPASS ou ao lado do exe)
    candidates = []
    if getattr(sys, "frozen", False):
        exe_dir = os.path.dirname(sys.executable)
        candidates.append(os.path.join(exe_dir, "dist"))
        if hasattr(sys, "_MEIPASS"):
            candidates.append(os.path.join(sys._MEIPASS, "dist"))
    base = os.path.dirname(os.path.abspath(__file__))
    candidates.append(os.path.join(base, "..", "dist"))
    for c in candidates:
        if os.path.isfile(os.path.join(c, "index.html")):
            return os.path.abspath(c)
    return None


DIST_DIR = _resolve_dist_dir()


class FMRequestHandler(http.server.BaseHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def do_GET(self):
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path
        query = urllib.parse.parse_qs(parsed_url.query)
        force = query.get("force", ["0"])[0] == "1"

        # Rotas de instalador e auto-updater nao dependem do FM27 estar conectado
        if path == "/api/installer/status":
            custom_dir = query.get("dir", [None])[0]
            self._send_json(get_install_status(custom_dir))
            return

        if path == "/api/updater/status":
            self._send_json(updater.get_status())
            return

        # Servir frontend estatico (modo .exe standalone sem Vite!)
        if not path.startswith("/api/"):
            self._serve_static(path)
            return

        snap = None
        try:
            snap = bridge.fetch_live_snapshot(force=force)
        except Exception as e:
            sys.stderr.write(f"[FM27 Core] Erro ao consultar BepInEx Bridge: {e}\n")

        if path == "/api/status":
            if snap:
                record_evolution_snapshot(snap["club"], snap["squad"])
                club = snap["club"]
                te = (club.get("current_tactic") or {}).get("tactical_effectiveness") or {}
                data = {
                    "connected": True,
                    "source": "bepinex_live",
                    "plugin_version": snap.get("plugin_version"),
                    "unity_version": snap.get("unity_version"),
                    "mode": f"BepInEx v{snap.get('plugin_version')} • {club['name']} (Eficácia: {te.get('overall', 0)}%)",
                    "is_exact_view": True,
                    "club": club
                }
            else:
                data = {
                    "connected": False,
                    "source": "offline",
                    "mode": "Aguardando FM27 (BepInEx na porta 3828)...",
                    "is_exact_view": False,
                    "club": {
                        "name": "FM27 Desconectado",
                        "manager": "Abra o jogo e carregue um save",
                        "season": "Offline",
                        "next_match": {"opponent": "—", "days_text": "—"},
                        "current_tactic": {"formation": "—", "overall_familiarity": 0, "picked_eleven": [], "tactical_effectiveness": {"overall": 0, "areas": []}}
                    }
                }
            self._send_json(data)

        elif path == "/api/squad":
            squad_data = snap["squad"] if snap else []
            analyzed = analyze_squad(squad_data)
            result = [{**player, "training_analysis": analysis} for player, analysis in zip(squad_data, analyzed)]
            self._send_json(result)

        elif path == "/api/plan":
            if not snap:
                self._send_json({"summary": {}, "collective_changes": [], "individual_changes": [], "cadence": None})
                return
            horizon = query.get("horizon", ["month"])[0]
            profile = query.get("profile", ["balanced"])[0]
            squad_data = snap["squad"]
            analyzed = analyze_squad(squad_data)
            plan = build_optimization_plan(snap["club"], squad_data, analyzed, snap.get("live_schedule"), horizon=horizon, profile=profile)
            plan["cadence"] = get_cadence_status(snap["club"])
            self._send_json(plan)

        elif path == "/api/schedules":
            schedules = list_available_schedules()
            if snap and snap.get("live_schedule"):
                live = snap["live_schedule"]
                schedules = [{
                    "id": live["id"],
                    "title": f"🔴 Ao Vivo no Jogo | {live['title']}",
                    "description": live["description"],
                    "tactical_gain": live["tactical_gain_expected"],
                    "injury_risk": live["injury_risk"]
                }] + schedules
            self._send_json(schedules)

        elif path == "/api/schedule":
            default_id = "live_current_week" if (snap and snap.get("live_schedule")) else "one_match_gegenpress"
            schedule_id = query.get("id", [default_id])[0]
            if schedule_id == "live_current_week" and snap and snap.get("live_schedule"):
                schedule = snap["live_schedule"]
            else:
                schedule = get_schedule(schedule_id)
            self._send_json(schedule)

        elif path == "/api/intelligence":
            if not snap:
                self._send_json({
                    "ok": False,
                    "rotation": None,
                    "contracts": None,
                    "staff_audit": None,
                    "evolution": None
                })
                return
            record_evolution_snapshot(snap["club"], snap["squad"])
            self._send_json({
                "ok": True,
                "rotation": build_rotation_advice(snap["club"], snap["squad"]),
                "contracts": build_contracts_radar(snap["club"], snap["squad"]),
                "staff_audit": build_staff_audit(snap["club"]),
                "evolution": get_evolution_history(snap["club"]),
            })

        elif path == "/api/analyst":
            if not snap:
                self._send_json({"ok": False, "error": "FM27 desconectado"}, 503)
                return
            try:
                self._send_json(_cached_module(path, snap, force, analyze_team_performance))
            except Exception as e:
                self._send_json({"ok": False, "error": f"Erro ao gerar análise tática: {e}"}, 500)

        elif path == "/api/tactics/opponent":
            if not snap:
                self._send_json({"ok": False, "error": "FM27 desconectado"}, 503)
                return
            try:
                self._send_json(_cached_module(path, snap, force, build_opponent_dossier))
            except Exception as e:
                self._send_json({"ok": False, "error": f"Erro ao montar dossiê do adversário: {e}"}, 500)

        elif path == "/api/tactics/set-pieces":
            if not snap:
                self._send_json({"ok": False, "error": "FM27 desconectado"}, 503)
                return
            try:
                self._send_json(_cached_module(path, snap, force, build_set_piece_plan))
            except Exception as e:
                self._send_json({"ok": False, "error": f"Erro ao calcular bolas paradas: {e}"}, 500)

        elif path == "/api/tactics/live-match":
            if not snap:
                self._send_json({"ok": False, "error": "FM27 desconectado"}, 503)
                return
            try:
                self._send_json(get_live_match_companion(snap))
            except Exception as e:
                self._send_json({"ok": False, "error": f"Erro no companheiro ao vivo: {e}"}, 500)

        elif path == "/api/window-planner":
            if not snap:
                self._send_json({"ok": False, "error": "FM27 desconectado"}, 503)
                return
            try:
                self._send_json(_cached_module(path, snap, force, build_window_planner))
            except Exception as e:
                self._send_json({"ok": False, "error": f"Erro no planejador de janela: {e}"}, 500)

        elif path == "/api/club/youth-loans":
            if not snap:
                self._send_json({"ok": False, "error": "FM27 desconectado"}, 503)
                return
            try:
                self._send_json(_cached_module(path, snap, force, build_youth_and_loans))
            except Exception as e:
                self._send_json({"ok": False, "error": f"Erro na central da base e empréstimos: {e}"}, 500)

        elif path == "/api/club/dynamics":
            if not snap:
                self._send_json({"ok": False, "error": "FM27 desconectado"}, 503)
                return
            try:
                self._send_json(_cached_module(path, snap, force, build_dressing_room))
            except Exception as e:
                self._send_json({"ok": False, "error": f"Erro no termômetro do vestiário: {e}"}, 500)

        elif path == "/api/scouting/scan":
            if not snap:
                self._send_json({"ok": False, "error": "FM27 desconectado"}, 503)
                return
            try:
                max_scan = int(query.get("limit", ["200"])[0])
                max_scan = max(25, min(200, max_scan))
                result = run_moneyball_scan(snap, max_scan=max_scan)
                self._send_json(result)
            except Exception as e:
                self._send_json({"ok": False, "error": f"Erro ao escanear base de jogadores: {e}"}, 500)

        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length).decode('utf-8') if content_length > 0 else "{}"

        if path == "/api/refresh":
            try:
                snap = bridge.fetch_live_snapshot(force=True)
                self._send_json({"ok": snap is not None, "squad_count": len(snap["squad"]) if snap else 0})
            except Exception as e:
                self._send_json({"ok": False, "error": str(e)}, 500)

        elif path == "/api/apply/collective":
            try:
                payload = json.loads(body)
                snap = bridge.fetch_live_snapshot(force=False)
                if not snap:
                    self._send_json({"ok": False, "error": "FM27 desconectado"}, 503)
                    return
                refs = snap["club"].get("refs") or {}
                changes = payload.get("changes")
                if not changes:
                    analyzed = analyze_squad(snap["squad"])
                    plan = build_optimization_plan(snap["club"], snap["squad"], analyzed, snap.get("live_schedule"))
                    changes = plan["collective_changes"]
                results = []
                for ch in changes:
                    r = apply_collective_change(refs.get("calendar"), refs.get("team_training"), ch)
                    results.append({"id": ch.get("id"), **r})
                    if r.get("needs_restart"):
                        self._send_json({"ok": False, "needs_restart": True, "error": r["error"], "results": results})
                        return
                verified_cnt = sum(1 for r in results if r.get("applied"))
                failed = [r for r in results if not r.get("applied")]
                if verified_cnt > 0:
                    record_calibration(snap["club"], "collective", verified_cnt)
                bridge.fetch_live_snapshot(force=True)
                self._send_json({
                    "ok": verified_cnt > 0,
                    "applied_count": verified_cnt,
                    "total_count": len(results),
                    "failed_count": len(failed),
                    "error": failed[0].get("error") if (failed and verified_cnt == 0) else None,
                    "results": results
                })
            except Exception as e:
                self._send_json({"ok": False, "error": str(e)}, 500)

        elif path == "/api/apply/individual":
            try:
                payload = json.loads(body)
                snap = bridge.fetch_live_snapshot(force=False)
                if not snap:
                    self._send_json({"ok": False, "error": "FM27 desconectado"}, 503)
                    return
                refs = snap["club"].get("refs") or {}
                items = payload.get("items")
                if not items:
                    analyzed = analyze_squad(snap["squad"])
                    plan = build_optimization_plan(snap["club"], snap["squad"], analyzed, snap.get("live_schedule"))
                    items = plan["individual_changes"]
                results = []
                for it in items:
                    pt_ref = it.get("player_training_ref")
                    for act in it.get("actions", []):
                        r = apply_individual_change(pt_ref, refs.get("team_training"), refs.get("manager"), refs.get("team"), act)
                        results.append({"player": it.get("player_name"), "action": act.get("label"), **r})
                        if r.get("needs_restart"):
                            self._send_json({
                                "ok": False,
                                "needs_restart": True,
                                "error": r["error"],
                                "results": results
                            })
                            return
                        if r.get("needs_manual_control"):
                            break
                verified_cnt = sum(1 for r in results if r.get("applied"))
                failed = [r for r in results if not r.get("applied")]
                all_manual_ctrl = (verified_cnt == 0 and len(failed) > 0 and all(r.get("needs_manual_control") for r in failed))
                if verified_cnt > 0:
                    changed_focus_players = [
                        r.get("player")
                        for r in results
                        if r.get("applied") and "foco" in (r.get("action") or "").lower()
                    ]
                    record_calibration(snap["club"], "individual", verified_cnt, focus_players=changed_focus_players)
                bridge.fetch_live_snapshot(force=True)
                self._send_json({
                    "ok": verified_cnt > 0,
                    "needs_manual_control": all_manual_ctrl,
                    "applied_count": verified_cnt,
                    "total_count": len(results),
                    "failed_count": len(failed),
                    "error": failed[0].get("error") if (failed and verified_cnt == 0) else None,
                    "results": results
                })
            except Exception as e:
                self._send_json({"ok": False, "error": str(e)}, 500)

        elif path == "/api/export-schedule":
            try:
                payload = json.loads(body)
                schedule_id = payload.get("schedule_id", "live_current_week")
                snap = bridge.fetch_live_snapshot(force=False)
                if schedule_id == "live_current_week" and snap and snap.get("live_schedule"):
                    sched = snap["live_schedule"]
                else:
                    sched = get_schedule(schedule_id)

                export_dir = os.path.join(os.path.dirname(__file__), "..", "exports")
                os.makedirs(export_dir, exist_ok=True)
                export_file = os.path.join(export_dir, f"{schedule_id}.json")
                with open(export_file, "w", encoding="utf-8") as f:
                    json.dump(sched, f, indent=2, ensure_ascii=False)

                self._send_json({
                    "success": True,
                    "message": f"Cronograma salvo com sucesso em {export_file}",
                    "file_path": export_file
                })
            except Exception as e:
                self._send_json({"success": False, "error": str(e)}, 500)
        elif path == "/api/installer/install":
            try:
                payload = json.loads(body)
                target_dir = payload.get("target_dir")
                self._send_json(install_plugin(target_dir))
            except Exception as e:
                self._send_json({"ok": False, "error": str(e)}, 500)

        elif path == "/api/installer/uninstall":
            try:
                payload = json.loads(body)
                target_dir = payload.get("target_dir")
                self._send_json(uninstall_plugin(target_dir))
            except Exception as e:
                self._send_json({"ok": False, "error": str(e)}, 500)

        elif path == "/api/updater/check":
            try:
                self._send_json(updater.check_for_updates())
            except Exception as e:
                self._send_json({"ok": False, "error": str(e)}, 500)

        elif path == "/api/updater/install":
            try:
                self._send_json(updater.start_install())
            except Exception as e:
                self._send_json({"ok": False, "error": str(e)}, 500)

        elif path == "/api/updater/config":
            try:
                payload = json.loads(body)
                cfg = save_update_config(payload if isinstance(payload, dict) else {})
                st = updater.get_status()
                st["config"] = cfg
                self._send_json({"ok": True, "status": st})
            except Exception as e:
                self._send_json({"ok": False, "error": str(e)}, 500)

        else:
            self.send_response(404)
            self.end_headers()

    def _serve_static(self, req_path):
        dist = DIST_DIR or _resolve_dist_dir()
        if not dist:
            self.send_response(404)
            self.end_headers()
            return
        rel = req_path.lstrip("/") or "index.html"
        full_path = os.path.normpath(os.path.join(dist, rel))
        if not full_path.startswith(dist) or not os.path.isfile(full_path):
            full_path = os.path.join(dist, "index.html")
        ctype, _ = mimetypes.guess_type(full_path)
        self.send_response(200)
        self.send_header("Content-Type", ctype or "application/octet-stream")
        self.end_headers()
        with open(full_path, "rb") as f:
            self.wfile.write(f.read())

    def _send_json(self, data, status_code=200):
        self.send_response(status_code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))

    def log_message(self, format, *args):
        pass


def run():
    server_address = ('127.0.0.1', PORT)
    httpd = http.server.ThreadingHTTPServer(server_address, FMRequestHandler)
    print(f"FM27 Core API v2.3 (Threaded) rodando em http://127.0.0.1:{PORT}")
    httpd.serve_forever()


if __name__ == "__main__":
    run()
