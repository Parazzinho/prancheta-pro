"""
FM27 Assistant - Monthly Cadence Tracker (Periodicidade de 30 dias no save)
Registra a data no jogo (GameDate ISO) da última calibração coletiva/individual por clube+save
e calcula automaticamente quando a próxima revisão mensal é recomendada.
"""

import json
import os
import sys
from datetime import date, timedelta

if getattr(sys, "frozen", False):
    DATA_DIR = os.path.join(os.environ.get("LOCALAPPDATA", os.path.dirname(sys.executable)), "FM27Assistant", "data")
else:
    DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
STATE_FILE = os.path.join(DATA_DIR, "cadence_state.json")
CADENCE_DAYS = 30


def _load_state():
    try:
        if os.path.exists(STATE_FILE):
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception:
        pass
    return {"clubs": {}}


def _save_state(state):
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2, ensure_ascii=False)
    except Exception:
        pass


def _club_key(club):
    name = (club.get("name") or "unknown").strip().lower()
    mgr = (club.get("manager") or "manager").strip().lower()
    return f"{name}::{mgr}"


def _parse_iso(s):
    if not s or len(s) < 10:
        return None
    try:
        y, m, d = s[:10].split("-")
        return date(int(y), int(m), int(d))
    except Exception:
        return None


def _fmt_br(d):
    return f"{d.day:02d}/{d.month:02d}/{d.year:04d}" if d else "—"


def record_calibration(club, kind, applied_count, focus_players=None):
    """Registra calibração coletiva/individual e bloqueia churn de foco por 30 dias por jogador."""
    if not club or applied_count <= 0:
        return
    state = _load_state()
    key = _club_key(club)
    g_iso = club.get("game_date_iso") or ""
    tactic = (club.get("current_tactic") or {})
    te_ov = (tactic.get("tactical_effectiveness") or {}).get("overall", 0)

    entry = state["clubs"].get(key) or {
        "club_name": club.get("name"),
        "manager": club.get("manager"),
        "history": [],
        "player_focus_locks": {}
    }
    entry["last_calibrated_iso"] = g_iso
    entry["last_calibrated_display"] = club.get("game_date") or g_iso
    entry["last_tactic_name"] = tactic.get("name") or tactic.get("formation") or ""
    entry["last_te_overall"] = te_ov
    if kind == "collective":
        entry["last_collective_iso"] = g_iso
        entry["last_collective_count"] = applied_count
    elif kind == "individual":
        entry["last_individual_iso"] = g_iso
        entry["last_individual_count"] = applied_count
        if focus_players and g_iso:
            locks = entry.get("player_focus_locks") or {}
            for pname in focus_players:
                locks[pname.strip().lower()] = g_iso
            entry["player_focus_locks"] = locks

    hist = entry.get("history") or []
    hist.insert(0, {
        "date_iso": g_iso,
        "date_display": club.get("game_date") or g_iso,
        "kind": kind,
        "applied_count": applied_count,
        "te_overall": te_ov,
        "tactic": entry["last_tactic_name"],
    })
    entry["history"] = hist[:15]
    state["clubs"][key] = entry
    _save_state(state)


def is_player_focus_locked(club, player_name, cooldown_days=28):
    """Retorna True se o foco adicional deste jogador já foi alterado nos últimos N dias no save."""
    if not club or not player_name:
        return False
    cur_d = _parse_iso(club.get("game_date_iso"))
    if not cur_d:
        return False
    state = _load_state()
    entry = state["clubs"].get(_club_key(club)) or {}
    locks = entry.get("player_focus_locks") or {}
    last_iso = locks.get(player_name.strip().lower())
    last_d = _parse_iso(last_iso)
    if not last_d:
        return False
    days_diff = (cur_d - last_d).days
    return 0 <= days_diff < cooldown_days


def get_cadence_status(club):
    """Calcula o status da periodicidade mensal (30 dias no calendário do save)."""
    state = _load_state()
    key = _club_key(club)
    entry = state["clubs"].get(key)

    cur_d = _parse_iso(club.get("game_date_iso"))
    cur_tactic = ((club.get("current_tactic") or {}).get("name")
                  or (club.get("current_tactic") or {}).get("formation") or "")
    high_risk = club.get("high_risk_count", 0)

    if not entry or not entry.get("last_calibrated_iso"):
        return {
            "cadence_days": CADENCE_DAYS,
            "status": "never",
            "status_label": "Primeira calibração mensal pendente",
            "last_calibrated_display": "Nunca calibrado",
            "next_recommended_display": _fmt_br(cur_d) if cur_d else "Hoje",
            "days_since_last": None,
            "days_until_next": 0,
            "needs_review": True,
            "reason": "Execute sua primeira calibração mensal de treinos (horizonte de 4 semanas) para alinhar a equipe à Eficácia Tática.",
            "history": []
        }

    last_d = _parse_iso(entry.get("last_calibrated_iso"))
    days_since = (cur_d - last_d).days if (cur_d and last_d) else 0
    if days_since < 0:
        # Usuário recarregou um save anterior
        days_since = 0

    next_d = (last_d + timedelta(days=CADENCE_DAYS)) if last_d else None
    days_until = max(0, CADENCE_DAYS - days_since)

    tactic_changed = bool(entry.get("last_tactic_name") and cur_tactic and entry["last_tactic_name"] != cur_tactic)

    if days_since >= CADENCE_DAYS:
        status = "due"
        label = f"Revisão mensal recomendada ({days_since} dias desde o último ajuste)"
        reason = "Já se passou 1 mês no save. Recalibre os treinos coletivos e individuais conforme a evolução recente e nova agenda de jogos."
        needs_review = True
    elif tactic_changed:
        status = "tactic_changed"
        label = "Tática alterada — recalibração recomendada"
        reason = f"A tática mudou de '{entry.get('last_tactic_name')}' para '{cur_tactic}'. Recomendado realinhar funções e treinos agora."
        needs_review = True
    elif high_risk >= 8:
        status = "injury_alert"
        label = f"Alerta físico ({high_risk} jogadores em risco elevado)"
        reason = "Apesar de ainda estar dentro do ciclo mensal, há muitos jogadores sobrecarregados — vale aliviar a carga agora."
        needs_review = True
    else:
        status = "up_to_date"
        label = f"Calibração mensal em dia (próxima em {days_until} dia(s))"
        reason = f"Último ajuste em {entry.get('last_calibrated_display')}. Você pode avançar o save tranquilo até {_fmt_br(next_d)}."
        needs_review = False

    return {
        "cadence_days": CADENCE_DAYS,
        "status": status,
        "status_label": label,
        "last_calibrated_iso": entry.get("last_calibrated_iso"),
        "last_calibrated_display": entry.get("last_calibrated_display"),
        "next_recommended_iso": next_d.isoformat() if next_d else None,
        "next_recommended_display": _fmt_br(next_d),
        "days_since_last": days_since,
        "days_until_next": days_until,
        "needs_review": needs_review,
        "reason": reason,
        "last_te_overall": entry.get("last_te_overall"),
        "history": entry.get("history", [])[:6]
    }
