"""
FM27 Assistant - Club Intelligence Module
Módulos analíticos avançados 100% alimentados por dados reais do FM27:
  1. Rotação Pré-Jogo Inteligente (quem poupar & melhor substituto do elenco)
  2. Radar de Contratos & Gestão de Elenco (alertas 6m/12m + ação recomendada)
  3. Auditoria da Equipa Técnica (9 categorias de preparadores: estrelas + carga)
  4. Evolução Histórica do Save (série temporal de Eficácia Tática e atributos)
"""

import json
import os
import sys
import re
from moneyball_engine import classify_pos_groups, POS_GROUP_LABELS, _extract_contract_months_left

if getattr(sys, "frozen", False):
    DATA_DIR = os.path.join(os.environ.get("LOCALAPPDATA", os.path.dirname(sys.executable)), "FM27Assistant", "data")
else:
    DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
HISTORY_FILE = os.path.join(DATA_DIR, "evolution_history.json")

COACH_CATEGORIES = [
    ("AttackingTacticalCategory",   "Ataque - Tático",    "Finalização, Sem Bola, Decisões ofensivas"),
    ("AttackingTechnicalCategory",  "Ataque - Técnico",   "Finalização, Cruzamentos, Técnica de ataque"),
    ("DefendingTacticalCategory",   "Defesa - Tático",    "Posicionamento, Marcação, Antecipação"),
    ("DefendingTechnicalCategory",  "Defesa - Técnico",   "Desarme, Cabeceamento defensivo"),
    ("PossessionTacticalCategory",  "Posse - Tático",     "Visão de Jogo, Compostura, Decisões"),
    ("PossessionTechnicalCategory", "Posse - Técnico",    "Passe, Primeiro Toque, Drible"),
    ("GoalkeepingCategory",         "Guarda-Redes",       "Reflexos, Jogo de Mãos, Distribuição GR"),
    ("FitnessCategory",             "Preparação Física",  "Velocidade, Aceleração, Resistência, Força"),
    ("SetPiecesCategory",           "Bolas Paradas",      "Cantos, Livres, Penáltis"),
]

WORKLOAD_LABELS = {
    0: ("Muito Ligeira", "ok"),
    1: ("Ligeira", "ok"),
    2: ("Média", "warn"),
    3: ("Pesada", "high"),
    4: ("Muito Pesada", "critical"),
}


def build_rotation_advice(club, squad):
    """
    Identifica titulares sobrecarregados/em risco EXCLUSIVAMENTE em dias de jogo
    (evitando falsos alertas causados pela fadiga natural de recuperação pós-jogo)
    e encontra o melhor substituto SAUDÁVEL E DISPONÍVEL no elenco.
    """
    starters = [p for p in squad if p.get("is_starter")]
    reserves = [p for p in squad if not p.get("is_starter")]
    unavailable_players = [
        {"name": p["name"], "position": p.get("natural_position") or p.get("position") or "—", "status": p.get("availability_status", "Indisponível")}
        for p in squad
        if not p.get("is_available", True)
    ]
    next_match = club.get("next_match") or {}
    match_ctx = club.get("match_context") or {}
    days_left = match_ctx.get("days_until_next_match")
    if days_left is None:
        days_left = next_match.get("days_left", 3)
    days_since_last = match_ctx.get("days_since_last_match")
    is_matchday = bool(match_ctx.get("is_matchday") or next_match.get("is_matchday") or days_left == 0)
    is_post_match_recovery = bool(match_ctx.get("is_post_match_recovery") or (days_since_last == 1 and not is_matchday))
    next_opp = next_match.get("opponent") or "Próximo adversário"
    next_date = next_match.get("date_display") or match_ctx.get("next_match_date") or ""

    # Regra de Ouro: fora de dia de jogo, não sugerimos trocas no 11 titular por fadiga/risco
    # pois o elenco ainda está em recuperação natural após o último jogo.
    if not is_matchday:
        avail_starters = sum(1 for s in starters if s.get("is_available", True))
        if is_post_match_recovery:
            status_msg = (
                f"Dia pós-jogo (1 dia após a última partida): a fadiga atual é esperada na recuperação natural. "
                f"Sugestões de rodízio nos titulares só serão ativadas no dia do jogo contra {next_opp}"
                + (f" ({next_date})." if next_date else ".")
            )
        else:
            status_msg = (
                f"Faltam {days_left} dia(s) para o jogo contra {next_opp}"
                + (f" ({next_date})" if next_date else "")
                + ". As sugestões de rodízio nos titulares para evitar lesões são ativadas automaticamente no dia da partida."
            )
        return {
            "is_matchday": False,
            "is_post_match_recovery": is_post_match_recovery,
            "days_since_last_match": days_since_last,
            "status_mode": "post_match_recovery" if is_post_match_recovery else "waiting_matchday",
            "status_message": status_msg,
            "next_opponent": next_opp,
            "next_match_date": next_date,
            "days_left": days_left,
            "days_text": next_match.get("days_text") or "",
            "safe_starters_count": avail_starters,
            "at_risk_starters_count": 0,
            "unavailable_count": len(unavailable_players),
            "unavailable_players": unavailable_players,
            "alerts": [],
        }

    alerts = []
    safe_starters = 0
    used_subs = set()

    for st in starters:
        cond = st.get("condition", 95)
        fat = st.get("fatigue", 20)
        risk = st.get("injury_risk", "Baixo")
        needs_rest = (not st.get("is_available", True)) or (risk in ("Elevado", "Lesionado")) or (cond < 88) or (fat >= 48)

        if not needs_rest:
            safe_starters += 1
            continue

        st_pos = st.get("starter_ip_pos") or st.get("natural_position") or st.get("position") or ""
        st_groups = set(classify_pos_groups(st_pos))
        st_attrs = st.get("attributes") or {}
        st_avg = round(sum(st_attrs.values()) / max(1, len(st_attrs)), 1) if st_attrs else 12.0

        # Procura APENAS reservas realmente disponíveis (fora de férias, não lesionados, disponíveis p/ jogo/treino)
        best_sub = None
        best_sub_score = -1
        for res in reserves:
            if not res.get("is_available", True):
                continue
            if res.get("is_on_holiday") or res.get("is_injured") or res.get("injury_risk") == "Lesionado":
                continue
            if res["name"] in used_subs:
                continue
            r_groups = set(classify_pos_groups(res.get("position") or res.get("natural_position") or ""))
            if not (st_groups & r_groups):
                continue
            r_cond = res.get("condition", 90)
            r_risk = res.get("injury_risk", "Baixo")
            # Evita sugerir um reserva também exausto/quebrado se houver opção mais fresca
            r_attrs = res.get("attributes") or {}
            r_avg = round(sum(r_attrs.values()) / max(1, len(r_attrs)), 1) if r_attrs else 11.0
            risk_pen = 28 if r_risk == "Elevado" else (8 if r_risk == "Médio" else 0)
            cond_pen = 20 if r_cond < 85 else 0
            score = r_avg * 4.5 + r_cond * 0.55 - risk_pen - cond_pen
            if score > best_sub_score:
                best_sub_score = score
                best_sub = {
                    "name": res["name"],
                    "age": res.get("age"),
                    "position": res.get("natural_position") or res.get("position"),
                    "condition": r_cond,
                    "injury_risk": r_risk,
                    "sharpness": res.get("sharpness", 75),
                    "avg_attr": r_avg,
                    "delta_attr": round(r_avg - st_avg, 1),
                }

        if best_sub:
            used_subs.add(best_sub["name"])

        severity = "Crítico" if (risk in ("Elevado", "Lesionado") or cond < 82) else "Atenção"
        reasons = []
        if risk in ("Elevado", "Lesionado"):
            reasons.append(f"risco de lesão {risk}")
        if cond < 88:
            reasons.append(f"condição em {cond}%")
        if fat >= 48:
            reasons.append(f"fadiga acumulada ({fat}%)")

        alerts.append({
            "starter_name": st["name"],
            "starter_slot": st.get("starter_slot"),
            "position": st_pos,
            "role": st.get("tactical_role") or "—",
            "condition": cond,
            "fatigue": fat,
            "injury_risk": risk,
            "severity": severity,
            "reason": f"Dia de jogo vs {next_opp}: " + ", ".join(reasons) + ".",
            "recommended_sub": best_sub,
        })

    alerts.sort(key=lambda x: (0 if x["severity"] == "Crítico" else 1, x["condition"]))
    return {
        "is_matchday": True,
        "is_post_match_recovery": False,
        "days_since_last_match": days_since_last,
        "status_mode": "matchday_active",
        "status_message": f"Dia de jogo contra {next_opp}! Análise ativa de fadiga e risco de lesão para proteger os titulares.",
        "next_opponent": next_opp,
        "next_match_date": next_date,
        "days_left": 0,
        "days_text": next_match.get("days_text") or "Hoje",
        "safe_starters_count": safe_starters,
        "at_risk_starters_count": len(alerts),
        "unavailable_count": len(unavailable_players),
        "unavailable_players": unavailable_players,
        "alerts": alerts,
    }


def build_contracts_radar(club, squad):
    """
    Classifica o vencimento de contrato de todo o elenco com recomendação automática
    de Renovação, Venda ou Liberação.
    """
    game_date_iso = club.get("game_date_iso") or "2026-07-25"
    items = []
    counts = {"critical_6m": 0, "warning_12m": 0, "plan_24m": 0, "safe": 0}

    for p in squad:
        c_end = p.get("contract_end") or "—"
        months = _extract_contract_months_left(c_end, game_date_iso)
        age = p.get("age") or 25
        is_starter = bool(p.get("is_starter"))
        te_ov = p.get("te_overall") or 60

        if months is None:
            urgency = "unknown"
            urgency_label = "Sem data"
            counts["safe"] += 1
        elif months <= 6:
            urgency = "critical"
            urgency_label = f"Crítico ({months}m)"
            counts["critical_6m"] += 1
        elif months <= 12:
            urgency = "warning"
            urgency_label = f"Último ano ({months}m)"
            counts["warning_12m"] += 1
        elif months <= 24:
            urgency = "plan"
            urgency_label = f"{months} meses"
            counts["plan_24m"] += 1
        else:
            urgency = "safe"
            urgency_label = f"{months} meses"
            counts["safe"] += 1

        # Recomendação inteligente de gestão
        if urgency in ("critical", "warning"):
            if age <= 28 and (is_starter or te_ov >= 62):
                action = "Renovar Prioritário"
                action_tone = "renew"
                note = "Ativo jovem/titular com risco de pré-contrato. Renove antes da próxima janela."
            elif age >= 32:
                action = "Renovar 1 ano ou Liberar"
                action_tone = "release"
                note = "Veterano em fim de ciclo — evite renovação longa com salário alto."
            else:
                action = "Vender ou Renovar Curto"
                action_tone = "sell"
                note = "Último ano de contrato: decida entre fazer caixa agora ou estender para não perder de graça."
        elif urgency == "plan":
            if age <= 25 and is_starter:
                action = "Planejar Renovação"
                action_tone = "plan"
                note = "Titular jovem entra na janela ideal de renovação sem pressão."
            else:
                action = "Acompanhar"
                action_tone = "ok"
                note = "Situação sob controlo para a próxima temporada."
        else:
            action = "Seguro"
            action_tone = "ok"
            note = "Contrato longo protegido."

        items.append({
            "name": p["name"],
            "age": age,
            "position": p.get("natural_position") or p.get("position") or "—",
            "is_starter": is_starter,
            "role": p.get("tactical_role") or "—",
            "contract_end": c_end,
            "months_left": months,
            "wage_text": p.get("wage_text") or "—",
            "wage_value": p.get("wage_value") or 0,
            "value_text": p.get("value_text") or "—",
            "urgency": urgency,
            "urgency_label": urgency_label,
            "recommended_action": action,
            "action_tone": action_tone,
            "note": note,
        })

    items.sort(key=lambda x: (x["months_left"] if x["months_left"] is not None else 999, 0 if x["is_starter"] else 1, -x["wage_value"]))
    return {"summary": counts, "players": items}


def build_staff_audit(club):
    """
    Avalia as 9 categorias oficiais de preparadores do FM27 (estrelas 0..5 + carga)
    e recomenda exatamente qual especialista contratar ou realocar.
    """
    raw = club.get("coach_audit_raw") or {}
    ratings = raw.get("ratings") or {}
    workloads = raw.get("workloads") or {}

    categories = []
    weak_list = []
    overloaded_list = []

    # Calcula média real do staff para adaptar a régua (clube de 4ª divisão com 2.5★ vs gigante europeu com 4.5★)
    raw_stars_all = [round(ratings.get(k) / 4.0, 2) for k, _, _ in COACH_CATEGORIES if isinstance(ratings.get(k), (int, float))]
    club_avg_stars = (sum(raw_stars_all) / len(raw_stars_all)) if raw_stars_all else 4.0
    weak_star_cut = 3.75 if club_avg_stars >= 3.8 else max(2.0, round(club_avg_stars - 0.35, 2))
    good_star_cut = 4.25 if club_avg_stars >= 3.8 else min(4.25, round(club_avg_stars + 0.35, 2))

    for key, label, focus_desc in COACH_CATEGORIES:
        r20 = ratings.get(key)
        stars = round(r20 / 4.0, 2) if isinstance(r20, (int, float)) else None
        wl_code = workloads.get(key)
        wl_label, wl_tone = WORKLOAD_LABELS.get(wl_code, ("—", "ok"))

        status = "Excelente"
        advice = "Qualidade e carga ideais para o nível do clube."
        if wl_code is not None and wl_code >= 3:
            status = "Sobrecarregado"
            advice = f"Carga {wl_label}: realoque um preparador ou contrate apoio para {label}."
            overloaded_list.append(label)
        elif stars is not None and stars < weak_star_cut:
            status = "Gargalo Técnico"
            advice = f"Abaixo da média do clube ({stars:.1f}★): contratar especialista em {label} acelera {focus_desc}."
            weak_list.append(label)
        elif stars is not None and stars < good_star_cut:
            status = "Bom (Melhorável)"
            advice = f"{stars:.1f}★ — nível sólido para a divisão, pode evoluir se houver vaga no staff."

        categories.append({
            "key": key,
            "label": label,
            "focus": focus_desc,
            "rating_20": r20,
            "stars": stars,
            "workload_code": wl_code,
            "workload_label": wl_label,
            "workload_tone": wl_tone,
            "status": status,
            "advice": advice,
        })

    valid_stars = [c["stars"] for c in categories if c["stars"] is not None]
    avg_stars = round(sum(valid_stars) / len(valid_stars), 2) if valid_stars else 0.0

    return {
        "average_stars": avg_stars,
        "weak_categories": weak_list,
        "overloaded_categories": overloaded_list,
        "categories": categories,
    }


def _load_history():
    try:
        if os.path.exists(HISTORY_FILE):
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception:
        pass
    return {"clubs": {}}


def _save_history(data):
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception:
        pass


def record_evolution_snapshot(club, squad):
    """
    Registra 1 ponto por data no jogo (deduplicado por game_date_iso) para traçar
    a curva real de evolução da Eficácia Tática e atributos dos titulares no save!
    """
    if not club or not club.get("game_date_iso"):
        return
    data = _load_history()
    key = f"{(club.get('name') or '').strip().lower()}::{(club.get('manager') or '').strip().lower()}"
    entries = data["clubs"].get(key) or []

    g_iso = club["game_date_iso"]
    te = (club.get("current_tactic") or {}).get("tactical_effectiveness") or {}
    starters = [p for p in squad if p.get("is_starter")]
    avg_cond = round(sum(p.get("condition", 90) for p in starters) / max(1, len(starters)), 1) if starters else 0
    starter_attr_sums = {
        p["name"]: sum((p.get("attributes") or {}).values())
        for p in starters
        if p.get("attributes")
    }

    point = {
        "date_iso": g_iso,
        "date_display": club.get("game_date") or g_iso,
        "te_overall": te.get("overall", 0),
        "te_ability": te.get("player_ability", 0),
        "te_understanding": te.get("tactical_understanding", 0),
        "te_buy_in": te.get("player_buy_in", 0),
        "high_risk_count": club.get("high_risk_count", 0),
        "avg_starter_condition": avg_cond,
        "areas": {a["key"]: a["overall"] for a in (te.get("areas") or [])},
        "starter_attr_sums": starter_attr_sums,
    }

    # Substitui ponto da mesma data ou insere ordenado cronologicamente
    replaced = False
    for i, e in enumerate(entries):
        if e.get("date_iso") == g_iso:
            entries[i] = point
            replaced = True
            break
    if not replaced:
        entries.append(point)
    entries.sort(key=lambda x: x.get("date_iso", ""))
    data["clubs"][key] = entries[-24:]
    _save_history(data)


def get_evolution_history(club):
    data = _load_history()
    key = f"{(club.get('name') or '').strip().lower()}::{(club.get('manager') or '').strip().lower()}"
    entries = data["clubs"].get(key) or []

    # Calcula deltas entre o primeiro e último snapshot
    deltas = None
    top_improvers = []
    if len(entries) >= 2:
        first, last = entries[0], entries[-1]
        deltas = {
            "te_overall": (last.get("te_overall") or 0) - (first.get("te_overall") or 0),
            "te_understanding": (last.get("te_understanding") or 0) - (first.get("te_understanding") or 0),
            "te_buy_in": (last.get("te_buy_in") or 0) - (first.get("te_buy_in") or 0),
        }
        f_attrs = first.get("starter_attr_sums") or {}
        l_attrs = last.get("starter_attr_sums") or {}
        for pname, l_sum in l_attrs.items():
            if pname in f_attrs:
                diff = l_sum - f_attrs[pname]
                if diff != 0:
                    top_improvers.append({"name": pname, "delta_points": diff})
        top_improvers.sort(key=lambda x: x["delta_points"], reverse=True)

    return {
        "points_count": len(entries),
        "points": entries,
        "deltas": deltas,
        "top_improvers": top_improvers[:8],
    }
