"""
Prancheta PRO - Club & Market Extras Engine
1. Planejador de Janela de Transferências (Transfer Window Planner)
2. Central da Base & Empréstimos (Wonderkid & Loan Hub)
3. Termômetro do Vestiário & Hierarquia (Squad Dynamics & Morale)
100% alimentado por dados reais do FM27.
"""

import json
import urllib.request
from bepinex_bridge import BRIDGE_BASE, clean_fm_text
from moneyball_engine import classify_pos_groups, POS_GROUP_LABELS, _extract_contract_months_left


def _get(path, timeout=12):
    with urllib.request.urlopen(BRIDGE_BASE + path, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _post(path, body, timeout=18):
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(BRIDGE_BASE + path, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _safe_int(val, default=None):
    if val is None:
        return default
    try:
        return int(float(str(val).strip()))
    except Exception:
        return default


def _safe_float(val, default=0.0):
    if val is None:
        return default
    try:
        return float(str(val).strip())
    except Exception:
        return default


def _read_dynamic_feedback(obj):
    if not isinstance(obj, dict) or "__ref" not in obj:
        return {"score": None, "label": "—", "description": ""}
    try:
        rec = _get(f"/record?ref={obj['__ref']}")
        emap = {e["name"]: e["value"] for e in rec.get("entries", [])}
        score = _safe_int(emap.get("CurrentDynamicSupportValue100") or emap.get("CurrentDynamicSupportValue"))
        label = clean_fm_text(str(emap.get("CurrentDynamicSupportStringShort") or "")) or "—"
        desc = clean_fm_text(str(emap.get("CurrentDynamicSupportStringLong") or emap.get("Description") or ""))
        return {"score": score, "label": label, "description": desc}
    except Exception:
        return {"score": None, "label": "—", "description": ""}


def _clean_string_list(obj):
    if not isinstance(obj, dict):
        return []
    out = []
    for it in obj.get("items", []):
        s = clean_fm_text(str(it)) if it is not None else ""
        if s and len(s) > 3:
            out.append(s)
    return out


# =====================================================================
# 1. PLANEJADOR DE JANELA DE TRANSFERÊNCIAS (WINDOW PLANNER)
# =====================================================================
def build_window_planner(snap):
    club = snap["club"]
    squad = snap["squad"]
    fin = club.get("finances") or {}
    game_date_iso = club.get("game_date_iso") or "2026-08-01"

    transfer_budget = int(fin.get("transfer_budget") or 0)
    wage_budget = int(fin.get("wage_budget") or 0)
    remaining_wage = int(fin.get("remaining_wage") or 0)

    # Buscar interesse de outros clubes e tempo de jogo esperado em 1 batch leve
    extra_batch = []
    for idx, p in enumerate(squad):
        rh = p.get("ref_handle")
        if not rh:
            continue
        extra_batch.append({"id": f"{idx}|int_cnt", "ref": rh, "path": "ActiveInterestedClubsCount"})
        extra_batch.append({"id": f"{idx}|pt_exp", "ref": rh, "path": "ExpectedPlayingTimeDescriptionText"})
    ex_res = _post("/batch", extra_batch, timeout=15).get("results", {}) if extra_batch else {}

    # Benchmarks relativos ao nível REAL do clube (funciona de Série D até Champions League!)
    starter_avgs = [
        sum((p.get("attributes") or {}).values()) / len(p.get("attributes") or {})
        for p in squad if p.get("is_starter") and p.get("attributes")
    ]
    all_avgs = [
        sum((p.get("attributes") or {}).values()) / len(p.get("attributes") or {})
        for p in squad if p.get("attributes")
    ]
    squad_avg_attr = round(sum(starter_avgs) / len(starter_avgs), 1) if starter_avgs else (round(sum(all_avgs) / len(all_avgs), 1) if all_avgs else 12.0)

    wages_sorted = sorted([int(p.get("wage_value") or 0) for p in squad if (p.get("wage_value") or 0) > 0])
    median_wage = wages_sorted[len(wages_sorted) // 2] if wages_sorted else 5_000
    vals_sorted = sorted([int(p.get("max_value") or 0) for p in squad if (p.get("max_value") or 0) > 0])
    median_value = vals_sorted[len(vals_sorted) // 2] if vals_sorted else 250_000

    # Profundidade por grupo posicional (usando chaves oficiais PT do classify_pos_groups!)
    ideal_depth = {"GR": 2, "ZAG": 4, "LAT": 4, "VOL": 2, "MEI": 4, "PON": 4, "ATA": 2}
    group_counts = {g: [] for g in ideal_depth}
    for p in squad:
        pos_str = p.get("natural_position") or p.get("position") or ""
        grps = classify_pos_groups(pos_str)
        primary = grps[0] if grps else "MEI"
        if primary in group_counts:
            group_counts[primary].append(p)

    position_balance = []
    deficit_groups = []
    surplus_groups = set()
    for g, ideal in ideal_depth.items():
        plist = group_counts[g]
        cnt = len(plist)
        avg_age = round(sum((x.get("age") or 25) for x in plist) / max(1, cnt), 1) if cnt else 0
        avg_attr = round(
            sum(sum((x.get("attributes") or {}).values()) / max(1, len(x.get("attributes") or {})) for x in plist) / max(1, cnt),
            1
        ) if cnt else 0
        status = "Carência" if cnt < ideal else ("Excesso" if cnt > ideal + 1 else "Equilibrado")
        if cnt < ideal or (cnt > 0 and avg_age >= 30.0):
            deficit_groups.append({"group": g, "label": POS_GROUP_LABELS.get(g, g), "count": cnt, "ideal": ideal, "avg_age": avg_age, "avg_attr": avg_attr, "reason": "Poucas opções no elenco" if cnt < ideal else f"Setor envelhecido ({avg_age} anos)"})
        if cnt > ideal + 1:
            surplus_groups.add(g)
        position_balance.append({
            "group": g,
            "label": POS_GROUP_LABELS.get(g, g),
            "count": cnt,
            "ideal": ideal,
            "avg_age": avg_age,
            "avg_attr": avg_attr,
            "status": status,
        })

    # Identificar candidatos inteligentes à venda / liberação para fazer caixa
    sell_candidates = []
    for idx, p in enumerate(squad):
        age = p.get("age") or 25
        is_starter = bool(p.get("is_starter"))
        max_val = int(p.get("max_value") or 0)
        wage_v = int(p.get("wage_value") or 0)
        months_left = _extract_contract_months_left(p.get("contract_end") or "", game_date_iso)
        interested = _safe_int(ex_res.get(f"{idx}|int_cnt"), 0) or 0
        pt_exp = clean_fm_text(ex_res.get(f"{idx}|pt_exp")) or ""
        pos_str = p.get("natural_position") or p.get("position") or ""
        grps = classify_pos_groups(pos_str)
        primary_g = grps[0] if grps else "MEI"
        attrs = p.get("attributes") or {}
        avg_a = round(sum(attrs.values()) / max(1, len(attrs)), 1) if attrs else squad_avg_attr

        reasons = []
        sell_score = 0
        high_reserve_wage = max(500, int(median_wage * 1.15))
        min_veteran_val = max(25_000, int(median_value * 0.35))
        min_fee_sell_now = max(50_000, int(median_value * 0.45))

        if not is_starter and age >= 28:
            reasons.append(f"Reserva experiente ({age}a)")
            sell_score += 32
        elif not is_starter and primary_g in surplus_groups and age >= 22:
            reasons.append(f"Excesso em {POS_GROUP_LABELS.get(primary_g, primary_g)}")
            sell_score += 26

        if age >= 32 and max_val >= min_veteran_val:
            reasons.append(f"Última janela para lucrar ({age}a)")
            sell_score += 24 if not is_starter else 14

        if months_left is not None and months_left <= 14 and not is_starter:
            reasons.append(f"Contrato curto ({months_left}m)")
            sell_score += 25

        if not is_starter and wage_v >= high_reserve_wage:
            reasons.append(f"Salário acima da mediana p/ reserva ({p.get('wage_text')})")
            sell_score += 22

        if interested > 0 and not is_starter:
            reasons.append(f"{interested} clube(s) interessado(s)")
            sell_score += 18

        if not is_starter and avg_a < (squad_avg_attr - 1.4) and age >= 23:
            reasons.append(f"Média técnica abaixo do elenco ({avg_a} vs {squad_avg_attr})")
            sell_score += 16

        if sell_score >= 28 and (max_val > 0 or wage_v >= max(400, int(median_wage * 0.7))):
            est_fee = int(max_val * 0.78) if max_val > 0 else 0
            sell_candidates.append({
                "name": p["name"],
                "age": age,
                "position": pos_str,
                "is_starter": is_starter,
                "value_text": p.get("value_text") or "—",
                "estimated_fee": est_fee,
                "wage_text": p.get("wage_text") or "—",
                "wage_value": wage_v,
                "contract_end": p.get("contract_end") or "—",
                "months_left": months_left,
                "interested_clubs": interested,
                "playing_time": pt_exp,
                "sell_score": sell_score,
                "reasons": reasons[:3],
                "action": "Vender Agora" if est_fee >= min_fee_sell_now else ("Negociar / Aliviar Folha" if wage_v >= high_reserve_wage else "Emprestar ou Vender"),
            })

    sell_candidates.sort(key=lambda x: (-x["sell_score"], -x["estimated_fee"]))
    top_sales = sell_candidates[:8]

    potential_sales = sum(c["estimated_fee"] for c in top_sales[:5])
    potential_wage_freed = sum(c["wage_value"] for c in top_sales[:5])
    projected_budget = transfer_budget + int(potential_sales * 0.8)  # 80% retenção conservadora de receita

    # Plano de reinvestimento nas posições carentes
    deficit_groups.sort(key=lambda x: (x["count"] - x["ideal"], -x["avg_age"]))
    reinvestment_plan = []
    targets = deficit_groups[:3] if deficit_groups else [{"group": "MEI", "label": "Meio-Campo / Profundidade", "reason": "Elevar o teto técnico dos titulares"}]
    weights = [0.45, 0.35, 0.20][:len(targets)]
    w_sum = sum(weights)
    for t, w in zip(targets, weights):
        alloc = int(projected_budget * (w / w_sum)) if projected_budget > 0 else 0
        tip = (
            "Priorize jogadores Livres (custo zero), fim de contrato ou empréstimos sem taxa para reforçar o setor sem comprometer o caixa."
            if alloc < 100_000 else
            "Priorize perfis Sub-24 com alta nota Moneyball ou contratos ≤ 12m para maximizar retorno esportivo e revenda."
        )
        reinvestment_plan.append({
            "group": t["group"],
            "label": t["label"],
            "reason": t["reason"],
            "allocated_budget": alloc,
            "tip": tip,
        })

    return {
        "ok": True,
        "finances": {
            "transfer_budget": transfer_budget,
            "wage_budget": wage_budget,
            "remaining_wage": remaining_wage,
            "potential_sales_revenue": potential_sales,
            "potential_wage_freed": potential_wage_freed,
            "projected_transfer_budget": projected_budget,
            "projected_remaining_wage": remaining_wage + potential_wage_freed,
        },
        "position_balance": position_balance,
        "sell_candidates": top_sales,
        "reinvestment_plan": reinvestment_plan,
    }


# =====================================================================
# 2. CENTRAL DA BASE & EMPRÉSTIMOS (WONDERKID & LOAN HUB)
# =====================================================================
def build_youth_and_loans(snap):
    club = snap["club"]
    refs = club.get("refs") or {}
    team_ref = refs.get("team")
    mgr_ref = refs.get("manager")
    if not team_ref:
        return {"ok": False, "error": "Referência do clube indisponível."}

    c_q = _get(f"/query?ref={team_ref}&path=Club&timeout=2500")
    club_ref = (c_q.get("value") or {}).get("__ref") if isinstance(c_q.get("value"), dict) else None
    if not club_ref:
        return {"ok": False, "error": "Referência FM.UI.ClubReference indisponível."}

    c_res = _post("/batch", [
        {"id": "loan_out", "ref": club_ref, "path": "PlayersOutOnLoan"},
        {"id": "loan_sug", "ref": club_ref, "path": "PlayersSuggestedForLoan"},
        {"id": "dev_watch", "ref": club_ref, "path": "DevelopmentPlayersOnesToWatch"},
        {"id": "dev_att", "ref": club_ref, "path": "DevelopmentPlayersThatNeedAttention"},
        {"id": "youth_days", "ref": club_ref, "path": "DaysUntilYouthIntake"},
    ], timeout=15).get("results", {})

    def _refs_from(obj, limit):
        if not isinstance(obj, dict):
            return []
        return [it["__ref"] for it in obj.get("items", [])[:limit] if isinstance(it, dict) and "__ref" in it]

    loan_refs = _refs_from(c_res.get("loan_out"), 20)
    sug_loan_refs = _refs_from(c_res.get("loan_sug"), 12)
    watch_refs = _refs_from(c_res.get("dev_watch"), 16)
    att_refs = _refs_from(c_res.get("dev_att"), 12)

    # 2A. Jogadores Emprestados
    loaned_players = []
    if loan_refs:
        lb = []
        for i, rh in enumerate(loan_refs):
            lb.extend([
                {"id": f"{i}|name", "ref": rh, "path": "Name"},
                {"id": f"{i}|age", "ref": rh, "path": "Age"},
                {"id": f"{i}|pos", "ref": rh, "path": "NaturalPositionShortString"},
                {"id": f"{i}|lclub", "ref": rh, "path": "LoanClub.Name"},
                {"id": f"{i}|apps", "ref": rh, "path": "LoanAppearances"},
                {"id": f"{i}|goals", "ref": rh, "path": "LoanGoals"},
                {"id": f"{i}|assists", "ref": rh, "path": "LoanAssists"},
                {"id": f"{i}|rating", "ref": rh, "path": "LoanAverageRating"},
                {"id": f"{i}|happy", "ref": rh, "path": "LoanHappiness"},
                {"id": f"{i}|comm", "ref": rh, "path": "LoanReportComments"},
            ])
            if mgr_ref:
                lb.append({"id": f"{i}|val", "ref": rh, "path": "TransferValueRange.TransferValueRangeString", "ctx": {"human": mgr_ref}})
        lr = _post("/batch", lb, timeout=18).get("results", {})
        for i in range(len(loan_refs)):
            nm = clean_fm_text(lr.get(f"{i}|name"))
            if not nm:
                continue
            apps = _safe_int(lr.get(f"{i}|apps"), 0) or 0
            goals = _safe_int(lr.get(f"{i}|goals"), 0) or 0
            assists = _safe_int(lr.get(f"{i}|assists"), 0) or 0
            rating = round(_safe_float(lr.get(f"{i}|rating"), 0.0), 2)
            lclub = clean_fm_text(lr.get(f"{i}|lclub")) or "Emprestado"
            comm = clean_fm_text(lr.get(f"{i}|comm")) if isinstance(lr.get(f"{i}|comm"), str) else ""

            if rating >= 7.05 and apps >= 3:
                verdict, tone = "Em destaque (Evoluindo bem)", "good"
            elif apps == 0:
                verdict, tone = "Sem jogos ainda — monitorar minutos", "warn"
            elif rating > 0 and rating < 6.5:
                verdict, tone = "Rendimento baixo — avaliar retorno", "alert"
            else:
                verdict, tone = "Ganhando rodagem", "neutral"

            loaned_players.append({
                "name": nm,
                "age": _safe_int(lr.get(f"{i}|age")),
                "position": clean_fm_text(lr.get(f"{i}|pos")) or "—",
                "loan_club": lclub,
                "appearances": apps,
                "goals": goals,
                "assists": assists,
                "avg_rating": rating if rating > 0 else None,
                "value_text": clean_fm_text(lr.get(f"{i}|val")) or "—",
                "comment": comm,
                "verdict": verdict,
                "tone": tone,
            })
        loaned_players.sort(key=lambda x: (-(x["avg_rating"] or 0), -x["appearances"]))

    # Referência real do time principal para detectar promessas prontas (funciona em qualquer divisão!)
    squad_main = snap.get("squad") or []
    st_avgs = [sum((p.get("attributes") or {}).values()) / len(p.get("attributes") or {}) for p in squad_main if p.get("is_starter") and p.get("attributes")]
    first_team_avg = round(sum(st_avgs) / len(st_avgs), 1) if st_avgs else 12.0
    main_vals = sorted([int(p.get("max_value") or 0) for p in squad_main if (p.get("max_value") or 0) > 0])
    median_main_val = main_vals[len(main_vals) // 2] if main_vals else 500_000

    # 2B. Promessas (Ones To Watch) + Base precisando de atenção + Sugeridos para Empréstimo
    def _fetch_youth_list(ref_list, default_tag):
        if not ref_list:
            return []
        yb = []
        for i, rh in enumerate(ref_list):
            yb.extend([
                {"id": f"{i}|name", "ref": rh, "path": "Name"},
                {"id": f"{i}|age", "ref": rh, "path": "Age"},
                {"id": f"{i}|pos", "ref": rh, "path": "NaturalPositionShortString"},
                {"id": f"{i}|morale", "ref": rh, "path": "MoraleString"},
                {"id": f"{i}|pace", "ref": rh, "path": "AttributePace"},
                {"id": f"{i}|tech", "ref": rh, "path": "AttributeTechnique"},
                {"id": f"{i}|dec", "ref": rh, "path": "AttributeDecisions"},
                {"id": f"{i}|pass", "ref": rh, "path": "AttributePassing"},
                {"id": f"{i}|fin", "ref": rh, "path": "AttributeFinishing"},
            ])
            if mgr_ref:
                yb.append({"id": f"{i}|val", "ref": rh, "path": "TransferValueRange.TransferValueRangeString", "ctx": {"human": mgr_ref}})
                yb.append({"id": f"{i}|val_max", "ref": rh, "path": "TransferValueRange.TransferValueRangeMaxValue", "ctx": {"human": mgr_ref}})
        yr = _post("/batch", yb, timeout=18).get("results", {})
        out = []
        for i in range(len(ref_list)):
            nm = clean_fm_text(yr.get(f"{i}|name"))
            if not nm:
                continue
            age = _safe_int(yr.get(f"{i}|age"), 18) or 18
            core_vals = [
                _safe_int(yr.get(f"{i}|{k}"))
                for k in ("pace", "tech", "dec", "pass", "fin")
                if _safe_int(yr.get(f"{i}|{k}")) is not None
            ]
            core_avg = round(sum(core_vals) / len(core_vals), 1) if core_vals else None
            val_max = _safe_int(yr.get(f"{i}|val_max"), 0) or 0
            ready = (core_avg is not None and core_avg >= (first_team_avg - 1.5)) or (median_main_val > 0 and val_max >= int(median_main_val * 0.45))
            out.append({
                "name": nm,
                "age": age,
                "position": clean_fm_text(yr.get(f"{i}|pos")) or "—",
                "morale": clean_fm_text(yr.get(f"{i}|morale")) or "—",
                "value_text": clean_fm_text(yr.get(f"{i}|val")) or "—",
                "value_max": val_max,
                "core_avg": core_avg,
                "ready_for_first_team": ready,
                "recommendation": (
                    "Pronto para treinar/subir ao principal" if ready else
                    ("Emprestar para ganhar minutos (≥18a)" if age >= 18 else "Manter na base com foco técnico/físico")
                ),
                "tag": default_tag,
            })
        out.sort(key=lambda x: (-x["value_max"], -(x["core_avg"] or 0)))
        return out

    wonderkids = _fetch_youth_list(watch_refs, "Promessa")
    needs_attention = _fetch_youth_list(att_refs, "Atenção")
    suggested_for_loan = _fetch_youth_list(sug_loan_refs, "Emprestar")

    return {
        "ok": True,
        "days_until_youth_intake": _safe_int(c_res.get("youth_days")),
        "summary": {
            "loaned_out_count": len(loaned_players),
            "wonderkids_count": len(wonderkids),
            "needs_attention_count": len(needs_attention),
            "suggested_for_loan_count": len(suggested_for_loan),
            "ready_to_promote_count": sum(1 for w in wonderkids if w["ready_for_first_team"]),
        },
        "loaned_players": loaned_players,
        "wonderkids": wonderkids,
        "needs_attention": needs_attention,
        "suggested_for_loan": suggested_for_loan,
    }


# =====================================================================
# 3. TERMÔMETRO DO VESTIÁRIO & HIERARQUIA (SQUAD DYNAMICS)
# =====================================================================
def build_dressing_room(snap):
    club = snap["club"]
    squad = snap["squad"]
    refs = club.get("refs") or {}
    team_ref = refs.get("team")
    if not team_ref:
        return {"ok": False, "error": "Referência da equipe indisponível."}

    t_res = _post("/batch", [
        {"id": "atm", "ref": team_ref, "path": "ClubAtmosphereFeedback"},
        {"id": "sup", "ref": team_ref, "path": "ManagerialSupportFeedback"},
        {"id": "coh", "ref": team_ref, "path": "MatchCohesionFeedback"},
        {"id": "sup_yes", "ref": team_ref, "path": "ManagerSupportPlayersSupportiveCount"},
        {"id": "sup_neu", "ref": team_ref, "path": "ManagerSupportPlayersNeutralCount"},
        {"id": "sup_opp", "ref": team_ref, "path": "ManagerSupportPlayersOpposingCount"},
        {"id": "h_pos", "ref": team_ref, "path": "HierarchyFeedbackStringsPositive"},
        {"id": "h_neg", "ref": team_ref, "path": "HierarchyFeedbackStringsNegative"},
        {"id": "h_lead", "ref": team_ref, "path": "HierarchyTeamLeaders"},
        {"id": "h_high", "ref": team_ref, "path": "HierarchyHighlyInfluential"},
        {"id": "h_inf", "ref": team_ref, "path": "HierarchyInfluential"},
        {"id": "cap", "ref": team_ref, "path": "Captain.Name"},
    ], timeout=15).get("results", {})

    atmosphere = _read_dynamic_feedback(t_res.get("atm"))
    support = _read_dynamic_feedback(t_res.get("sup"))
    cohesion = _read_dynamic_feedback(t_res.get("coh"))

    # Resolver nomes oficiais das 3 camadas de hierarquia do vestiário
    tier_by_name = {}
    tier_refs = []
    for tier_label, key in (("Líder de Equipa", "h_lead"), ("Muito Influente", "h_high"), ("Influente", "h_inf")):
        obj = t_res.get(key)
        if isinstance(obj, dict):
            for it in obj.get("items", []):
                if isinstance(it, dict) and "__ref" in it:
                    tier_refs.append((tier_label, it["__ref"]))
    if tier_refs:
        tb = [{"id": f"t_{i}", "ref": rh, "path": "Name"} for i, (_, rh) in enumerate(tier_refs)]
        tr = _post("/batch", tb, timeout=12).get("results", {})
        for i, (tier_label, _) in enumerate(tier_refs):
            nm = clean_fm_text(tr.get(f"t_{i}"))
            if nm and nm.lower() not in tier_by_name:
                tier_by_name[nm.lower()] = tier_label

    # Ler moral, hierarquia, promessas e satisfação de tempo de jogo de todo o elenco
    pb = []
    for i, p in enumerate(squad):
        rh = p.get("ref_handle")
        if not rh:
            continue
        pb.extend([
            {"id": f"{i}|morale_n", "ref": rh, "path": "Morale"},
            {"id": f"{i}|morale_s", "ref": rh, "path": "MoraleString"},
            {"id": f"{i}|hier_s", "ref": rh, "path": "HierarchyInfluenceCategoryStringShort"},
            {"id": f"{i}|pt_exp", "ref": rh, "path": "ExpectedPlayingTimeDescriptionText"},
            {"id": f"{i}|pt_vs", "ref": rh, "path": "ExpectedVsPromisedPlayingTimeText"},
            {"id": f"{i}|pt_hap", "ref": rh, "path": "HappinessPlayingTime"},
            {"id": f"{i}|prom", "ref": rh, "path": "ActivePromisesCount"},
            {"id": f"{i}|cap", "ref": rh, "path": "IsCaptain"},
            {"id": f"{i}|vcap", "ref": rh, "path": "IsViceCaptain"},
        ])
    pr = _post("/batch", pb, timeout=18).get("results", {}) if pb else {}

    players_dyn = []
    leaders = []
    alerts = []

    for i, p in enumerate(squad):
        m_num = _safe_int(pr.get(f"{i}|morale_n"))
        m_str = clean_fm_text(pr.get(f"{i}|morale_s")) or "—"
        hier_raw = clean_fm_text(pr.get(f"{i}|hier_s")) or ""
        hier = tier_by_name.get((p.get("name") or "").lower()) or hier_raw or "Outro Jogador"
        pt_exp = clean_fm_text(pr.get(f"{i}|pt_exp")) or "—"
        pt_vs = clean_fm_text(pr.get(f"{i}|pt_vs")) or ""
        pt_hap = clean_fm_text(str(pr.get(f"{i}|pt_hap") or ""))
        prom = _safe_int(pr.get(f"{i}|prom"), 0) or 0
        is_cap = bool(pr.get(f"{i}|cap"))
        is_vcap = bool(pr.get(f"{i}|vcap"))

        m_low = m_str.lower()
        is_low_morale = (m_num is not None and m_num <= 45) or any(w in m_low for w in ("baixa", "muito baixa", "péssima", "poor", "abysmal", "low", "terrível"))
        pt_low = (pt_vs + " " + pt_hap).lower()
        is_unhappy_pt = any(w in pt_low for w in ("insatisf", "preocup", "descontent", "unhappy", "concern", "menos", "fewer"))
        is_team_leader = (hier == "Líder de Equipa") or is_cap or is_vcap
        is_leader = is_team_leader or (hier == "Muito Influente") or any(w in hier.lower() for w in ("líder", "lider", "leader", "muito influente", "altamente", "highly influential"))

        entry = {
            "name": p["name"],
            "position": p.get("natural_position") or p.get("position") or "—",
            "is_starter": bool(p.get("is_starter")),
            "morale_score": m_num,
            "morale_label": m_str,
            "hierarchy": hier,
            "playing_time": pt_exp,
            "playing_time_status": pt_vs or pt_hap or "Estável",
            "active_promises": prom,
            "is_captain": is_cap,
            "is_vice_captain": is_vcap,
            "is_team_leader": is_team_leader,
            "is_leader": is_leader,
        }
        players_dyn.append(entry)

        if is_leader:
            leaders.append(entry)

        if is_low_morale or is_unhappy_pt or prom > 0:
            reasons = []
            if is_low_morale:
                reasons.append(f"Moral baixa ({m_str})")
            if is_unhappy_pt:
                reasons.append(f"Tempo de jogo: {pt_vs or pt_hap}")
            if prom > 0:
                reasons.append(f"{prom} promessa(s) ativa(s)")

            severity = "Crítico" if (is_leader and (is_low_morale or is_unhappy_pt)) else ("Alta" if is_low_morale else "Atenção")
            action = (
                "Prioridade máxima: converse individualmente ou dê minutos imediatos — líderes insatisfeitos contaminam o vestiário."
                if severity == "Crítico" else
                ("Elogie o desempenho nos treinos ou dê minutos na próxima partida para recuperar a moral." if is_low_morale else
                 "Acompanhe o cumprimento das promessas e gerencie a rotação para manter o jogador satisfeito.")
            )
            alerts.append({
                "player": p["name"],
                "hierarchy": hier,
                "morale_label": m_str,
                "severity": severity,
                "reasons": reasons,
                "action": action,
            })

    alerts.sort(key=lambda x: (0 if x["severity"] == "Crítico" else (1 if x["severity"] == "Alta" else 2)))
    leaders.sort(key=lambda x: (0 if x["is_captain"] else (1 if x["is_vice_captain"] else (2 if x["is_team_leader"] else 3)), x["name"]))

    return {
        "ok": True,
        "captain": clean_fm_text(t_res.get("cap")) or "—",
        "gauges": {
            "atmosphere": atmosphere,
            "support": support,
            "cohesion": cohesion,
        },
        "manager_support_split": {
            "supportive": _safe_int(t_res.get("sup_yes"), 0) or 0,
            "neutral": _safe_int(t_res.get("sup_neu"), 0) or 0,
            "opposing": _safe_int(t_res.get("sup_opp"), 0) or 0,
        },
        "feedback": {
            "positive": _clean_string_list(t_res.get("h_pos")),
            "negative": _clean_string_list(t_res.get("h_neg")),
        },
        "leaders": leaders[:14],
        "alerts": alerts,
        "squad_morale": players_dyn,
    }
