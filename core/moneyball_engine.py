"""
FM27 Assistant - Moneyball Transfers & Scouting Engine
Lê passivamente o nó PersonSearch ativo no FM27 (Base de Dados de Jogadores),
diagnostica carências reais do elenco/tática e ranqueia contratações pelo Índice Moneyball:
  Encaixe Tático (atributos reais + estilo do time + TacticalSuitability oficial do FM27)
  vs Custo (valor de mercado + salário + contrato restante + curva de idade/revenda).
"""

import re
import time
import urllib.request
import urllib.parse
import json

from bepinex_bridge import BRIDGE_BASE, clean_fm_text

# Atributos-chave para triagem Moneyball (16 de linha + 6 de GR)
MB_OUTFIELD_ATTRS = [
    ("AttributePassing", "Passe"),
    ("AttributeVision", "Visão de Jogo"),
    ("AttributeFirstTouch", "Primeiro Toque"),
    ("AttributeTechnique", "Técnica"),
    ("AttributeDecisions", "Decisões"),
    ("AttributeComposure", "Compostura"),
    ("AttributeAnticipation", "Antecipação"),
    ("AttributeOffTheBall", "Sem Bola"),
    ("AttributeWorkRate", "Índice de Trabalho"),
    ("AttributeStamina", "Resistência"),
    ("AttributeAcceleration", "Aceleração"),
    ("AttributePace", "Velocidade"),
    ("AttributeTackling", "Desarme"),
    ("AttributeMarking", "Marcação"),
    ("AttributePositioning", "Posicionamento"),
    ("AttributeFinishing", "Finalização"),
]

MB_GK_ATTRS = [
    ("AttributeReflexes", "Reflexos"),
    ("AttributeHandling", "Jogo de Mãos"),
    ("AttributeOneOnOnes", "Um Para Um"),
    ("AttributeAerialReach", "Alcance Aéreo"),
    ("AttributeCommandOfArea", "Comando de Área"),
    ("AttributeKicking", "Chute"),
    ("AttributePassing", "Passe"),
    ("AttributeFirstTouch", "Primeiro Toque"),
    ("AttributeComposure", "Compostura"),
    ("AttributePositioning", "Posicionamento"),
    ("AttributeAnticipation", "Antecipação"),
]

# Perfis de estilo tático (DNA do time inferido automaticamente do nome/formação da tática)
STYLE_PROFILES = {
    "tiki_taka": {
        "label": "Posse / Tiki-Taka",
        "weights": {"Passe": 1.6, "Primeiro Toque": 1.5, "Visão de Jogo": 1.5, "Técnica": 1.4, "Decisões": 1.4, "Compostura": 1.3, "Antecipação": 1.1},
        "summary": "Prioriza inteligência associativa: Passe, Primeiro Toque, Visão de Jogo, Técnica, Decisões e Compostura."
    },
    "gegenpress": {
        "label": "Pressão Alta / Gegenpress",
        "weights": {"Índice de Trabalho": 1.7, "Resistência": 1.6, "Aceleração": 1.5, "Velocidade": 1.4, "Antecipação": 1.4, "Desarme": 1.2, "Decisões": 1.2},
        "summary": "Prioriza motor físico e pressão intensa: Índice de Trabalho, Resistência, Aceleração, Velocidade e Antecipação."
    },
    "counter": {
        "label": "Transição Rápida / Contra-Ataque",
        "weights": {"Velocidade": 1.6, "Aceleração": 1.6, "Sem Bola": 1.5, "Decisões": 1.3, "Finalização": 1.3, "Antecipação": 1.3, "Passe": 1.2},
        "summary": "Prioriza verticalidade e explosão: Velocidade, Aceleração, Sem Bola, Antecipação e Finalização."
    },
    "wing_play": {
        "label": "Jogo pelas Alas",
        "weights": {"Aceleração": 1.5, "Velocidade": 1.5, "Resistência": 1.4, "Técnica": 1.3, "Sem Bola": 1.3, "Passe": 1.2, "Índice de Trabalho": 1.2},
        "summary": "Prioriza amplitude e profundidade pelos lados: Aceleração, Velocidade, Resistência e Técnica."
    },
    "balanced": {
        "label": "Equilibrado / Controle",
        "weights": {"Decisões": 1.4, "Passe": 1.3, "Primeiro Toque": 1.3, "Antecipação": 1.3, "Compostura": 1.3, "Índice de Trabalho": 1.2, "Aceleração": 1.2},
        "summary": "Prioriza consistência técnica e mental equilibrada em todas as fases do jogo."
    },
}

# Pesos por macro-grupo posicional
POS_GROUP_WEIGHTS = {
    "GR": {"Reflexos": 1.6, "Um Para Um": 1.4, "Jogo de Mãos": 1.4, "Comando de Área": 1.3, "Alcance Aéreo": 1.2, "Passe": 1.3, "Compostura": 1.2, "Posicionamento": 1.3},
    "ZAG": {"Marcação": 1.5, "Desarme": 1.5, "Posicionamento": 1.6, "Antecipação": 1.4, "Compostura": 1.3, "Passe": 1.2, "Decisões": 1.3, "Velocidade": 1.1},
    "LAT": {"Aceleração": 1.5, "Velocidade": 1.4, "Resistência": 1.5, "Índice de Trabalho": 1.4, "Desarme": 1.3, "Posicionamento": 1.3, "Passe": 1.2, "Primeiro Toque": 1.1},
    "VOL": {"Desarme": 1.5, "Posicionamento": 1.5, "Antecipação": 1.4, "Passe": 1.4, "Decisões": 1.4, "Índice de Trabalho": 1.4, "Resistência": 1.3, "Compostura": 1.3},
    "MEI": {"Passe": 1.6, "Visão de Jogo": 1.5, "Primeiro Toque": 1.4, "Técnica": 1.4, "Decisões": 1.4, "Compostura": 1.3, "Sem Bola": 1.2, "Resistência": 1.2},
    "PON": {"Aceleração": 1.6, "Velocidade": 1.5, "Técnica": 1.5, "Primeiro Toque": 1.4, "Sem Bola": 1.4, "Finalização": 1.3, "Visão de Jogo": 1.2, "Compostura": 1.2},
    "ATA": {"Finalização": 1.7, "Compostura": 1.5, "Sem Bola": 1.6, "Antecipação": 1.4, "Primeiro Toque": 1.4, "Aceleração": 1.4, "Velocidade": 1.3, "Decisões": 1.2},
}

POS_GROUP_LABELS = {
    "GR": "Guarda-Redes",
    "ZAG": "Defesa Central",
    "LAT": "Lateral / Ala",
    "VOL": "Médio Defensivo",
    "MEI": "Médio Centro / Ofensivo",
    "PON": "Extremo / Ponta",
    "ATA": "Ponta de Lança",
}


def _get(path, timeout=15):
    with urllib.request.urlopen(BRIDGE_BASE + path, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _post(path, body, timeout=20):
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(BRIDGE_BASE + path, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _parse_attr(val):
    if val is None:
        return None
    s = clean_fm_text(str(val))
    if not s or s == "-":
        return None
    try:
        if "-" in s:
            parts = [float(x.strip()) for x in s.split("-") if x.strip()]
            if len(parts) == 2:
                return round((parts[0] + parts[1]) / 2.0, 1)
        v = float(s)
        if 1 <= v <= 20:
            return v
    except Exception:
        pass
    return None


def classify_pos_groups(pos_str):
    """Mapeia string de posição do FM27 (PT/EN) para lista de macro-grupos."""
    s = (pos_str or "").upper()
    groups = []
    if "GR" in s or "GK" in s:
        return ["GR"]
    if re.search(r'\bD\b[^A-Z]*\(.*C', s) or "DC" in s or "D (C)" in s or "D (DC)" in s or "D (EC)" in s or "D (DEC)" in s:
        groups.append("ZAG")
    if re.search(r'\bD\b[^A-Z]*\(.*[DE]', s) or "DA" in s or "WB" in s or "DL" in s or "DR" in s or "D (D)" in s or "D (E)" in s:
        groups.append("LAT")
    if "MD" in s or "DM" in s:
        groups.append("VOL")
    if re.search(r'\bM\b[^A-Z]*\(.*C', s) or "MO (C)" in s or "MO (DC)" in s or "MO (EC)" in s or "MO (DEC)" in s or "MC" in s or "AMC" in s:
        groups.append("MEI")
    if re.search(r'\bMO?\b[^A-Z]*\(.*[DE]', s) or "AML" in s or "AMR" in s or "ML" in s or "MR" in s:
        groups.append("PON")
    if "PL" in s or "ST" in s or "AC" in s or "CF" in s:
        groups.append("ATA")
    return groups or ["MEI"]


def detect_tactical_style(club):
    """Infere o estilo de jogo real a partir do nome/formação da tática ativa no FM27."""
    t = (club.get("current_tactic") or {})
    tname = (t.get("name") or "").lower()
    if any(k in tname for k in ["tiki", "posse", "control", "guardiola", "possession"]):
        key = "tiki_taka"
    elif any(k in tname for k in ["gegen", "press", "klopp", "alta"]):
        key = "gegenpress"
    elif any(k in tname for k in ["contra", "counter", "direto", "direct", "vertical"]):
        key = "counter"
    elif any(k in tname for k in ["ala", "wing", "extremo", "flanco"]):
        key = "wing_play"
    else:
        key = "balanced"
    return key, STYLE_PROFILES[key]


def diagnose_squad_needs(club, squad):
    """
    Diagnostica automaticamente as maiores carências do elenco atual com base nos
    11 titulares reais (Eficácia Tática, idade e profundidade por setor).
    """
    starters = [p for p in squad if p.get("is_starter")]
    depth_counts = {g: 0 for g in POS_GROUP_LABELS}
    for p in squad:
        for g in classify_pos_groups(p.get("natural_position") or p.get("position")):
            depth_counts[g] = depth_counts.get(g, 0) + 1

    needs = []
    seen_groups = {}
    for st in starters:
        pos_s = st.get("starter_ip_pos") or st.get("natural_position") or st.get("position") or ""
        groups = classify_pos_groups(pos_s)
        g = groups[0]
        age = st.get("age") or 25
        te_ov = st.get("te_overall") or 65
        te_ab = st.get("te_ability") or 65
        reasons = []
        urgency = 0

        if age >= 32:
            urgency += 35 if age >= 34 else 22
            reasons.append(f"titular {st['name']} tem {age} anos (sucessor prioritário)")
        if te_ov < 55:
            urgency += 28
            reasons.append(f"baixa eficácia tática ({te_ov}%) na função '{st.get('tactical_role')}'")
        elif te_ab < 60:
            urgency += 18
            reasons.append(f"capacidade tática ({te_ab}%) abaixo do ideal para '{st.get('tactical_role')}'")
        if depth_counts.get(g, 0) <= 2:
            urgency += 16
            reasons.append(f"pouca profundidade no elenco ({depth_counts.get(g, 0)} opção(ões))")

        prev = seen_groups.get(g)
        if not prev or urgency > prev["urgency"]:
            seen_groups[g] = {
                "pos_group": g,
                "label": POS_GROUP_LABELS.get(g, g),
                "target_role": st.get("tactical_role") or POS_GROUP_LABELS.get(g, g),
                "current_starter": st["name"],
                "starter_age": age,
                "starter_te": te_ov,
                "depth": depth_counts.get(g, 0),
                "urgency": urgency,
                "priority": "Alta" if urgency >= 30 else ("Média" if urgency >= 16 else "Monitorar"),
                "reason": "; ".join(reasons) if reasons else f"Setor estável ({st['name']}, {age}a, Eficácia {te_ov}%)"
            }

    needs = sorted(seen_groups.values(), key=lambda x: x["urgency"], reverse=True)
    return needs


def _format_money(val):
    if val is None or val <= 0:
        return "Livre / N/D"
    if val >= 1_000_000:
        return f"€{val / 1_000_000:.1f}M"
    if val >= 1_000:
        return f"€{val / 1_000:.0f}m"
    return f"€{int(val)}"


def _extract_contract_months_left(end_str, game_date_iso):
    """Estima meses restantes de contrato a partir de EndDateShortText (ex: '30/06/2027')."""
    if not end_str or not game_date_iso or len(game_date_iso) < 10:
        return None
    s = clean_fm_text(str(end_str))
    m = re.search(r'(\d{1,2})/(\d{1,2})/(\d{4})', s)
    if not m:
        m2 = re.search(r'(\d{4})', s)
        if m2:
            ey = int(m2.group(1))
            cy = int(game_date_iso[:4])
            cm = int(game_date_iso[5:7])
            return max(0, (ey - cy) * 12 + (6 - cm))
        return None
    d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
    cy, cm = int(game_date_iso[:4]), int(game_date_iso[5:7])
    return max(0, (y - cy) * 12 + (mo - cm))


def run_moneyball_scan(snap, max_scan=150):
    """
    Executa varredura Moneyball 100% passiva sobre o PersonSearch aberto no FM27.
    Nunca dispara bindings experimentais com contextos chutados — apenas lê o PersonSearch ativo!
    """
    t0 = time.time()
    club = snap["club"]
    squad = snap["squad"]
    refs = club.get("refs") or {}
    mgr_ref = refs.get("manager")
    team_ref = refs.get("team")
    club_name = (club.get("name") or "").strip().lower()
    game_date_iso = club.get("game_date_iso") or "2026-07-25"

    style_key, style_info = detect_tactical_style(club)
    squad_needs = diagnose_squad_needs(club, squad)
    needs_by_group = {n["pos_group"]: n for n in squad_needs}

    # 1. Ler orçamento real do clube (TransferBudget & RemainingWageBudget)
    transfer_budget = 0
    wage_budget = 0
    remaining_wage_budget = 0
    remaining_wage_text = ""
    try:
        club_res = _get(f"/query?ref={team_ref}&path=Club&timeout=2000")
        club_ref = (club_res.get("value") or {}).get("__ref") if isinstance(club_res.get("value"), dict) else None
        if club_ref:
            b_res = _post("/batch", [
                {"id": "tb", "ref": club_ref, "path": "TransferBudget"},
                {"id": "wb", "ref": club_ref, "path": "WageBudget"},
                {"id": "rwb", "ref": club_ref, "path": "RemainingWageBudget"},
                {"id": "rwb_txt", "ref": club_ref, "path": "RemainingWageBudgetWithText"},
            ]).get("results", {})
            transfer_budget = int(b_res.get("tb") or 0)
            wage_budget = int(b_res.get("wb") or 0)
            remaining_wage_budget = int(b_res.get("rwb") or 0)
            remaining_wage_text = clean_fm_text(b_res.get("rwb_txt")) or _format_money(remaining_wage_budget)
    except Exception:
        pass

    budgets = {
        "transfer_budget": transfer_budget,
        "transfer_budget_text": _format_money(transfer_budget),
        "wage_budget": wage_budget,
        "wage_budget_text": _format_money(wage_budget),
        "remaining_wage_budget": remaining_wage_budget,
        "remaining_wage_text": remaining_wage_text or _format_money(remaining_wage_budget),
    }

    # 2. Localizar PASSIVAMENTE o PersonSearch aberto no FM27 (/tree/find?refType=personsearch)
    found = _get("/tree/find?refType=personsearch&limit=5", timeout=10)
    matches = found.get("matches", [])
    ps_ref = None
    for m in matches:
        v = m.get("value")
        if isinstance(v, dict) and "__ref" in v:
            ps_ref = v["__ref"]
            break

    if not ps_ref:
        return {
            "ok": False,
            "needs_scouting_screen": True,
            "error": "Abra a tela 'Recrutamento → Base de dados de jogadores' dentro do FM27 (mesmo em segundo plano) e clique em 'Analisar Base do Save' para ler os jogadores disponíveis com 100% de segurança.",
            "style": {"key": style_key, **style_info},
            "budgets": budgets,
            "squad_needs": squad_needs,
            "candidates": [],
            "total_in_database": 0,
            "scanned_count": 0
        }

    # 3. Ler PersonList e total da base filtrada no jogo
    meta_res = _post("/batch", [
        {"id": "list", "ref": ps_ref, "path": "PersonList"},
        {"id": "cnt", "ref": ps_ref, "path": "PersonListCount"},
    ], timeout=15).get("results", {})

    plist_obj = meta_res.get("list")
    total_db = int(meta_res.get("cnt") or (plist_obj.get("count") if isinstance(plist_obj, dict) else 0) or 0)
    raw_items = plist_obj.get("items", []) if isinstance(plist_obj, dict) else []
    player_refs = [it["__ref"] for it in raw_items[:max_scan] if isinstance(it, dict) and "__ref" in it]

    if not player_refs:
        return {
            "ok": False,
            "needs_scouting_screen": True,
            "error": "A lista de jogadores da Base de Dados está vazia. Limpe os filtros no FM27 ou abra 'Base de dados de jogadores' e tente novamente.",
            "style": {"key": style_key, **style_info},
            "budgets": budgets,
            "squad_needs": squad_needs,
            "candidates": [],
            "total_in_database": total_db,
            "scanned_count": 0
        }

    # 4. PASSO 1 (Triagem ultra-rápida em chunks de 50 jogadores -> sem FullContract que trava em agentes livres!)
    triage = []
    ctx_h = {"human": mgr_ref}
    ctx_ht = {"human": mgr_ref, "team": team_ref}
    squad_names = {(p.get("name") or "").strip().lower() for p in squad}

    chunk_sz = 50
    for start in range(0, len(player_refs), chunk_sz):
        batch = []
        sub = player_refs[start:start + chunk_sz]
        for local_i, ph in enumerate(sub):
            idx = start + local_i
            batch.extend([
                {"id": f"{idx}|name", "ref": ph, "path": "Name"},
                {"id": f"{idx}|age", "ref": ph, "path": "Age"},
                {"id": f"{idx}|pos", "ref": ph, "path": "PositionCombinedString"},
                {"id": f"{idx}|npos", "ref": ph, "path": "NaturalPositionShortString"},
                {"id": f"{idx}|club", "ref": ph, "path": "Club.Name"},
                {"id": f"{idx}|nat", "ref": ph, "path": "NationalityText"},
                {"id": f"{idx}|tv_str", "ref": ph, "path": "TransferValueRange.TransferValueRangeString", "ctx": ctx_h},
                {"id": f"{idx}|tv_max", "ref": ph, "path": "TransferValueRange.TransferValueRangeMaxValue", "ctx": ctx_h},
                {"id": f"{idx}|wage_s", "ref": ph, "path": "ContextContractWeeklyWage.DisplayValue"},
                {"id": f"{idx}|wage_v", "ref": ph, "path": "ContextContractWeeklyWage.PropertyValue"},
                {"id": f"{idx}|tsuit", "ref": ph, "path": "TacticalSuitability", "ctx": ctx_ht},
                {"id": f"{idx}|srec", "ref": ph, "path": "ScoutRecommendation", "ctx": ctx_h},
            ])
        res = _post("/batch", batch, timeout=20).get("results", {})
        for local_i, ph in enumerate(sub):
            idx = start + local_i
            name = clean_fm_text(res.get(f"{idx}|name")) or ""
            if not name:
                continue
            p_club = clean_fm_text(res.get(f"{idx}|club")) or "Livre"
            # Ignora jogadores que já pertencem ao próprio clube!
            if club_name and (p_club.lower() == club_name or name.lower() in squad_names):
                continue

            age = res.get(f"{idx}|age")
            age = int(age) if isinstance(age, (int, float)) and 14 <= age <= 50 else 25
            pos_comb = clean_fm_text(res.get(f"{idx}|pos")) or clean_fm_text(res.get(f"{idx}|npos")) or "—"
            nat_pos = clean_fm_text(res.get(f"{idx}|npos")) or pos_comb
            nat = clean_fm_text(res.get(f"{idx}|nat")) or "—"
            tv_str = clean_fm_text(res.get(f"{idx}|tv_str")) or "—"
            tv_max_raw = res.get(f"{idx}|tv_max")
            tv_max = int(tv_max_raw) if isinstance(tv_max_raw, (int, float)) and tv_max_raw > 0 else 0
            wage_s = clean_fm_text(res.get(f"{idx}|wage_s")) or "—"
            wage_v_raw = res.get(f"{idx}|wage_v")
            wage_v = int(wage_v_raw) if isinstance(wage_v_raw, (int, float)) and wage_v_raw > 0 else 0
            tsuit_raw = res.get(f"{idx}|tsuit")
            tsuit_pct = round(min(100, max(0, float(tsuit_raw) / 100.0)), 1) if isinstance(tsuit_raw, (int, float)) and tsuit_raw > 0 else 65.0
            srec = clean_fm_text(res.get(f"{idx}|srec")) or ""

            pos_groups = classify_pos_groups(pos_comb)
            primary_group = pos_groups[0]
            need_bonus = (needs_by_group.get(primary_group, {}).get("urgency", 0)) * 0.35

            tv_str_low = tv_str.lower()
            is_not_for_sale = ("não está à venda" in tv_str_low or "not for sale" in tv_str_low or (p_club != "Livre" and tv_max == 0 and tv_str not in ("0 €", "€0", "0")))
            price_m = tv_max / 1_000_000.0 if tv_max > 0 else 0.0
            budget_m = max(5.0, transfer_budget / 1_000_000.0) if transfer_budget > 0 else 25.0
            if is_not_for_sale:
                afford_bonus = -30
            elif p_club == "Livre" or tv_str in ("0 €", "€0", "0"):
                afford_bonus = 20
            elif tv_max > 0 and tv_max <= transfer_budget:
                afford_bonus = 22
            elif tv_max > 0 and tv_max <= transfer_budget * 2.2:
                afford_bonus = 10
            else:
                afford_bonus = 0
            age_bonus = 20 if age <= 23 else (14 if age <= 27 else (4 if age <= 29 else (-15 if age <= 32 else -32)))
            pre_score = tsuit_pct + afford_bonus + age_bonus + need_bonus - min(22, price_m / max(1.0, budget_m) * 4.0)

            triage.append({
                "ref_handle": ph,
                "name": name,
                "age": age,
                "position": pos_comb,
                "natural_position": nat_pos,
                "pos_groups": pos_groups,
                "primary_group": primary_group,
                "club": p_club,
                "nationality": nat,
                "value_text": tv_str,
                "max_value": tv_max,
                "is_not_for_sale": is_not_for_sale,
                "wage_text": wage_s,
                "wage_value": wage_v,
                "contract_end": "—",
                "months_left": None,
                "tactical_suitability": tsuit_pct,
                "scout_recommendation": srec,
                "avg_rating": None,
                "pre_score": pre_score,
            })

    # Ordena e pega os Top 40 finalistas para leitura profunda de atributos + fim de contrato
    triage.sort(key=lambda x: x["pre_score"], reverse=True)
    deep_pool = triage[:40]

    # 5. PASSO 2 (Leitura profunda dos atributos reais + contrato dos 40 finalistas em 2 chunks de 20)
    attr_chunk = 20
    for start in range(0, len(deep_pool), attr_chunk):
        batch = []
        sub = deep_pool[start:start + attr_chunk]
        for local_i, cand in enumerate(sub):
            idx = start + local_i
            if cand["club"] != "Livre":
                batch.append({"id": f"{idx}|exp", "ref": cand["ref_handle"], "path": "FullContract.EndDateShortText", "ctx": ctx_h})
            attrs_spec = MB_GK_ATTRS if cand["primary_group"] == "GR" else MB_OUTFIELD_ATTRS
            for prop, _ in attrs_spec:
                batch.append({"id": f"{idx}|{prop}", "ref": cand["ref_handle"], "path": f"{prop}.PropertyValue"})
        res = _post("/batch", batch, timeout=20).get("results", {})
        for local_i, cand in enumerate(sub):
            idx = start + local_i
            if cand["club"] != "Livre":
                exp_str = clean_fm_text(res.get(f"{idx}|exp")) or "—"
                cand["contract_end"] = exp_str
                cand["months_left"] = _extract_contract_months_left(exp_str, game_date_iso)
            attrs_spec = MB_GK_ATTRS if cand["primary_group"] == "GR" else MB_OUTFIELD_ATTRS
            parsed_attrs = {}
            for prop, pt_label in attrs_spec:
                v = _parse_attr(res.get(f"{idx}|{prop}"))
                if v is not None:
                    parsed_attrs[pt_label] = v
            cand["attributes"] = parsed_attrs

    # 6. CÁLCULO DO ÍNDICE MONEYBALL (Estilo + Posição + Custo-Benefício + Curva de Idade — adaptável a qualquer divisão!)
    style_w = style_info["weights"]
    scored = []
    # Respeita orçamento real (inclusive €0 para clubes pequenos focarem em agentes livres!)
    budget_eur = max(0, int(transfer_budget or 0))
    starter_avgs = [
        sum((p.get("attributes") or {}).values()) / len(p.get("attributes") or {})
        for p in squad if p.get("is_starter") and p.get("attributes")
    ]
    squad_avg_attr = (sum(starter_avgs) / len(starter_avgs)) if starter_avgs else 12.5
    club_fit_baseline = max(42.0, min(72.0, (squad_avg_attr / 20.0) * 100.0))

    for cand in deep_pool:
        attrs = cand.get("attributes") or {}
        pg = cand["primary_group"]
        pos_w = POS_GROUP_WEIGHTS.get(pg, POS_GROUP_WEIGHTS["MEI"])

        # Combina pesos da posição + pesos do estilo tático do clube
        weighted_sum = 0.0
        weight_total = 0.0
        attr_ranked = []
        for attr_name, val in attrs.items():
            w = pos_w.get(attr_name, 0.7) * style_w.get(attr_name, 1.0)
            weighted_sum += (val / 20.0) * 100.0 * w
            weight_total += w
            attr_ranked.append((attr_name, val, w))

        attr_fit = round(weighted_sum / weight_total, 1) if weight_total > 0 else cand["tactical_suitability"]
        # Mescla atributos reais (70%) com TacticalSuitability oficial do FM27 (30%)
        tactical_fit = round(min(99.0, attr_fit * 0.70 + cand["tactical_suitability"] * 0.30), 1)

        # Eficiência financeira (Moneyball Value Score 0..100)
        max_val = cand["max_value"]
        months_left = cand["months_left"]
        is_not_for_sale = bool(cand.get("is_not_for_sale"))
        is_free = (not is_not_for_sale) and (cand["club"] == "Livre" or cand["value_text"] in ("0 €", "€0", "0"))
        is_expiring = (months_left is not None and months_left <= 12)
        within_budget = (not is_not_for_sale) and (is_free or (max_val > 0 and max_val <= budget_eur))
        installment_feasible = (not is_not_for_sale) and (not within_budget and max_val > 0 and max_val <= budget_eur * 2.5)

        if is_not_for_sale:
            cost_efficiency = 22.0
        elif is_free:
            cost_efficiency = 95.0
        else:
            # Escala relativa ao bolso real do clube (funciona de €50k na Série D até €150M na Europa!)
            price_m = max(0.05, max_val / 1_000_000.0)
            ref_scale = max(0.15, (budget_eur / 1_000_000.0) if budget_eur > 0 else 0.5)
            rel_cost = max(0.25, price_m / ref_scale)
            raw_eff = (tactical_fit / (rel_cost ** 0.34)) * 1.35
            cost_efficiency = min(98.0, max(20.0, raw_eff))
            if is_expiring:
                cost_efficiency = min(99.0, cost_efficiency + 14.0)
            if within_budget:
                cost_efficiency = min(99.0, cost_efficiency + 8.0)

        # Curva de idade / potencial de valorização (Moneyball valoriza pico/revenda e penaliza veteranos 32+)
        age = cand["age"]
        if age <= 21:
            age_score = 98.0
        elif age <= 24:
            age_score = 94.0
        elif age <= 27:
            age_score = 84.0
        elif age <= 29:
            age_score = 70.0
        elif age <= 31:
            age_score = 48.0
        elif age <= 33:
            age_score = 28.0
        else:
            age_score = 10.0

        # Bônus de carência real do elenco
        need_info = needs_by_group.get(pg)
        need_urg = need_info["urgency"] if need_info else 0
        need_boost = min(8.0, need_urg * 0.18)

        moneyball_index = round(min(99.0, tactical_fit * 0.45 + cost_efficiency * 0.32 + age_score * 0.23 + need_boost), 1)

        # Categoria principal (limiar adaptável à divisão real do clube!)
        tags = []
        mb_fit_cut = max(48.0, club_fit_baseline - 2.0)
        young_fit_cut = max(45.0, club_fit_baseline - 4.0)
        upgrade_fit_cut = max(52.0, club_fit_baseline + 4.0)
        if is_free or is_expiring:
            tags.append("Fim de Contrato")
        if within_budget and age <= 30 and tactical_fit >= mb_fit_cut and moneyball_index >= max(58.0, club_fit_baseline):
            tags.append("Moneyball")
        if age <= 23 and tactical_fit >= young_fit_cut:
            tags.append("Jovem / Sucessor")
        if need_info and not is_not_for_sale and tactical_fit >= upgrade_fit_cut:
            tags.append("Upgrade Titular")

        if "Moneyball" in tags:
            category = "moneyball"
            category_label = "💎 Achado Moneyball"
        elif "Jovem / Sucessor" in tags:
            category = "wonderkid"
            category_label = "🌱 Jovem / Sucessor"
        elif "Upgrade Titular" in tags:
            category = "upgrade"
            category_label = "⭐ Upgrade Imediato"
        elif "Fim de Contrato" in tags and age <= 31:
            category = "expiring"
            category_label = "⏳ Oportunidade de Contrato"
        elif age >= 32 and within_budget:
            category = "veteran"
            category_label = "⚡ Experiência / Curto Prazo"
        else:
            category = "target"
            category_label = "🎯 Alvo Tático"

        # Top 4 atributos de destaque no estilo do time
        attr_ranked.sort(key=lambda x: (x[1] * x[2]), reverse=True)
        top_attrs = [{"name": n, "value": int(round(v))} for n, v, _ in attr_ranked[:4]]

        # Budget status
        if is_not_for_sale:
            budget_status = "not_for_sale"
            budget_label = "Não está à venda"
        elif is_free:
            budget_status = "free"
            budget_label = "Livre / Sem custo"
        elif within_budget:
            budget_status = "within"
            budget_label = "Dentro do orçamento"
        elif installment_feasible:
            budget_status = "stretch"
            budget_label = "Parcelável / Venda"
        else:
            budget_status = "above"
            budget_label = "Acima do orçamento"

        # Explicação Moneyball em português claro
        why_parts = [f"Encaixe de {tactical_fit}% no estilo {style_info['label']}"]
        if top_attrs:
            best_str = ", ".join(f"{a['name']} {a['value']}" for a in top_attrs[:3])
            why_parts.append(f"destaque em {best_str}")
        if is_expiring and not is_free:
            why_parts.append(f"contrato acaba em {cand['contract_end']} (alto poder de barganha)")
        elif within_budget and not is_free:
            why_parts.append(f"cabe no caixa atual ({cand['value_text']})")
        if need_info and need_urg >= 20:
            why_parts.append(f"atende carência em {need_info['label']} ({need_info['reason']})")

        scored.append({
            "name": cand["name"],
            "age": age,
            "club": cand["club"],
            "nationality": cand["nationality"],
            "position": cand["position"],
            "natural_position": cand["natural_position"],
            "pos_group": pg,
            "pos_group_label": POS_GROUP_LABELS.get(pg, pg),
            "pos_groups": cand["pos_groups"],
            "value_text": cand["value_text"],
            "max_value": max_val,
            "wage_text": cand["wage_text"],
            "wage_value": cand["wage_value"],
            "contract_end": cand["contract_end"],
            "months_left": months_left,
            "budget_status": budget_status,
            "budget_label": budget_label,
            "tactical_fit": tactical_fit,
            "fm_tactical_suitability": cand["tactical_suitability"],
            "cost_efficiency": round(cost_efficiency, 1),
            "age_score": round(age_score, 1),
            "moneyball_index": moneyball_index,
            "category": category,
            "category_label": category_label,
            "tags": tags,
            "top_attributes": top_attrs,
            "attributes": attrs,
            "avg_rating": cand["avg_rating"],
            "scout_recommendation": cand["scout_recommendation"],
            "addresses_need": need_info["label"] if (need_info and need_urg >= 18) else None,
            "why_sign": ". ".join(why_parts) + "."
        })

    scored.sort(key=lambda x: x["moneyball_index"], reverse=True)

    return {
        "ok": True,
        "elapsed_seconds": round(time.time() - t0, 2),
        "total_in_database": total_db,
        "scanned_count": len(player_refs),
        "analyzed_deep_count": len(scored),
        "style": {"key": style_key, **style_info},
        "budgets": budgets,
        "squad_needs": squad_needs,
        "candidates": scored
    }
