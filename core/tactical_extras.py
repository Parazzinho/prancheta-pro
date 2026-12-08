"""
Prancheta PRO - Tactical Extras Engine
1. Dossiê do Próximo Adversário (Pre-Match Scout)
2. Otimizador de Bolas Paradas (Set-Piece Studio)
3. Companheiro Ao Vivo de Partida (Live Matchday Companion)
100% alimentado por dados reais do FM27 via BepInExLiveClient.
"""

import json
import urllib.request
from bepinex_bridge import BRIDGE_BASE, clean_fm_text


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


def _attr_num(val, default=10.0):
    if isinstance(val, (int, float)):
        return float(val)
    return default


def _squad_baseline_attr(squad):
    """Calcula a média real de atributos dos titulares (adapta o app de Série D até Champions League!)."""
    starters = [p for p in (squad or []) if p.get("is_starter") and p.get("attributes")]
    pool = starters if len(starters) >= 5 else [p for p in (squad or []) if p.get("attributes")]
    vals = []
    for p in pool:
        a = p.get("attributes") or {}
        if a:
            vals.append(sum(a.values()) / len(a))
    return round(sum(vals) / len(vals), 1) if vals else 12.0


# =====================================================================
# 1. DOSSIÊ DO PRÓXIMO ADVERSÁRIO (PRE-MATCH SCOUT)
# =====================================================================
def build_opponent_dossier(snap):
    club = snap["club"]
    refs = club.get("refs") or {}
    mgr_ref = refs.get("manager")
    next_match = club.get("next_match") or {}

    opp_q = _get("/query?path=Human.Team.NextMatchOpponent&timeout=2500")
    opp_obj = opp_q.get("value") if opp_q.get("ok") else None
    if not isinstance(opp_obj, dict) or "__ref" not in opp_obj:
        return {"ok": False, "error": "Próximo adversário ainda não definido no calendário do FM27."}
    opp_ref = opp_obj["__ref"]

    base_batch = [
        {"id": "name", "ref": opp_ref, "path": "Name"},
        {"id": "pos", "ref": opp_ref, "path": "LeaguePositionString"},
        {"id": "div", "ref": opp_ref, "path": "Division.Name"},
        {"id": "mgr", "ref": opp_ref, "path": "Manager.Name"},
        {"id": "key_p", "ref": opp_ref, "path": "KeyPlayer"},
        {"id": "form", "ref": opp_ref, "path": "RecentFormValuesAllComps"},
        {"id": "exp_tac", "ref": opp_ref, "path": "ExpectedTactic"},
        {"id": "exp_style", "ref": opp_ref, "path": "ExpectedTacticalStyle"},
        {"id": "players", "ref": opp_ref, "path": "PlayersNoVirtuals"},
    ]
    res = _post("/batch", base_batch).get("results", {})

    opp_name = clean_fm_text(res.get("name")) or next_match.get("opponent") or "Adversário"
    opp_name_low = opp_name.lower()
    opp_pos = clean_fm_text(res.get("pos")) or "—"
    opp_div = clean_fm_text(res.get("div")) or next_match.get("competition") or "—"
    opp_mgr = clean_fm_text(res.get("mgr")) or "—"
    exp_tac = clean_fm_text(res.get("exp_tac")) if isinstance(res.get("exp_tac"), str) else ""
    exp_style = clean_fm_text(res.get("exp_style")) if isinstance(res.get("exp_style"), str) else ""

    form_raw = (res.get("form") or {}).get("items", []) if isinstance(res.get("form"), dict) else []
    form_letters = ["V" if v == 3 else ("E" if v == 1 else "D") for v in form_raw if isinstance(v, (int, float))]

    # Últimos 5 jogos do adversário via FixtureList
    recent_matches = []
    try:
        fl = _get(f"/query?ref={opp_ref}&path=FixtureList&ctx=PreviousAmount=5,FutureAmount=0,FixturePadding=0,YearIndex=0&timeout=2500")
        f_refs = [it["__ref"] for it in (fl.get("value") or {}).get("items", []) if isinstance(it, dict) and "__ref" in it]
        if f_refs:
            fb = []
            fields = [
                "FixtureDate", "Competition.Name", "HomeTeam.Name", "AwayTeam.Name",
                "HomeScore", "AwayScore", "HomeExpectedGoals", "AwayExpectedGoals",
                "HomePossession", "AwayPossession", "HomeShots", "AwayShots"
            ]
            for i, fh in enumerate(f_refs[:6]):
                for prop in fields:
                    fb.append({"id": f"{i}|{prop}", "ref": fh, "path": prop})
            fr = _post("/batch", fb, timeout=18).get("results", {})
            seen = set()
            for i in range(min(6, len(f_refs))):
                hn = clean_fm_text(fr.get(f"{i}|HomeTeam.Name")) or ""
                an = clean_fm_text(fr.get(f"{i}|AwayTeam.Name")) or ""
                if not hn and not an:
                    continue
                hs = _safe_int(fr.get(f"{i}|HomeScore"))
                as_ = _safe_int(fr.get(f"{i}|AwayScore"))
                if hs is None or as_ is None or hs < 0 or as_ < 0:
                    continue
                dt = fr.get(f"{i}|FixtureDate")
                dt_iso = dt.get("iso", "") if isinstance(dt, dict) else ""
                dt_disp = dt.get("display", "") if isinstance(dt, dict) else ""
                key = f"{dt_iso}|{hn}|{an}"
                if key in seen:
                    continue
                seen.add(key)
                is_home = opp_name_low in hn.lower()
                gf = hs if is_home else as_
                ga = as_ if is_home else hs
                hxg = _safe_float(fr.get(f"{i}|HomeExpectedGoals"))
                axg = _safe_float(fr.get(f"{i}|AwayExpectedGoals"))
                hpos = _safe_int(fr.get(f"{i}|HomePossession"), 50)
                apos = _safe_int(fr.get(f"{i}|AwayPossession"), 50)
                hsh = _safe_int(fr.get(f"{i}|HomeShots"), 0)
                ash = _safe_int(fr.get(f"{i}|AwayShots"), 0)
                recent_matches.append({
                    "date_iso": dt_iso,
                    "date_display": dt_disp,
                    "competition": clean_fm_text(fr.get(f"{i}|Competition.Name")) or "Partida",
                    "venue": "Casa" if is_home else "Fora",
                    "opponent": an if is_home else hn,
                    "goals_for": gf,
                    "goals_against": ga,
                    "score_text": f"{gf} - {ga}",
                    "outcome": "V" if gf > ga else ("E" if gf == ga else "D"),
                    "xg_for": round(hxg if is_home else axg, 2),
                    "xg_against": round(axg if is_home else hxg, 2),
                    "possession": hpos if is_home else apos,
                    "shots_for": hsh if is_home else ash,
                    "shots_against": ash if is_home else hsh,
                })
            recent_matches.sort(key=lambda m: m["date_iso"], reverse=True)
    except Exception:
        pass

    # Jogador-chave + Top 5 ameaças do elenco adversário (ordenados por valor de mercado real)
    squad_avg = _squad_baseline_attr(snap.get("squad"))
    elite_attr = min(15, max(11, int(round(squad_avg + 1.0))))
    key_ref = (res.get("key_p") or {}).get("__ref") if isinstance(res.get("key_p"), dict) else None
    p_items = (res.get("players") or {}).get("items", []) if isinstance(res.get("players"), dict) else []
    cand_refs = []
    if key_ref:
        cand_refs.append(key_ref)
    for it in p_items[:28]:
        if isinstance(it, dict) and "__ref" in it and it["__ref"] not in cand_refs:
            cand_refs.append(it["__ref"])

    threats = []
    if cand_refs:
        pb = []
        for idx, ph in enumerate(cand_refs[:24]):
            pb.extend([
                {"id": f"{idx}|name", "ref": ph, "path": "Name"},
                {"id": f"{idx}|age", "ref": ph, "path": "Age"},
                {"id": f"{idx}|pos", "ref": ph, "path": "NaturalPositionShortString"},
                {"id": f"{idx}|cond", "ref": ph, "path": "Condition"},
                {"id": f"{idx}|pace", "ref": ph, "path": "AttributePace"},
                {"id": f"{idx}|fin", "ref": ph, "path": "AttributeFinishing"},
                {"id": f"{idx}|vis", "ref": ph, "path": "AttributeVision"},
                {"id": f"{idx}|drib", "ref": ph, "path": "AttributeDribbling"},
                {"id": f"{idx}|jump", "ref": ph, "path": "AttributeJumpingReach"},
            ])
            if mgr_ref:
                pb.append({"id": f"{idx}|tv_s", "ref": ph, "path": "TransferValueRange.TransferValueRangeString", "ctx": {"human": mgr_ref}})
                pb.append({"id": f"{idx}|tv_max", "ref": ph, "path": "TransferValueRange.TransferValueRangeMaxValue", "ctx": {"human": mgr_ref}})
        pr = _post("/batch", pb, timeout=18).get("results", {})
        for idx, ph in enumerate(cand_refs[:24]):
            nm = clean_fm_text(pr.get(f"{idx}|name"))
            if not nm:
                continue
            pace = _safe_int(pr.get(f"{idx}|pace"), 0) or 0
            fin = _safe_int(pr.get(f"{idx}|fin"), 0) or 0
            vis = _safe_int(pr.get(f"{idx}|vis"), 0) or 0
            drib = _safe_int(pr.get(f"{idx}|drib"), 0) or 0
            jump = _safe_int(pr.get(f"{idx}|jump"), 0) or 0
            tv_max = _safe_int(pr.get(f"{idx}|tv_max"), 0) or 0
            tags = []
            if pace >= elite_attr:
                tags.append(f"Velocidade {pace}")
            if drib >= elite_attr:
                tags.append(f"Drible {drib}")
            if vis >= elite_attr:
                tags.append(f"Visão {vis}")
            if fin >= elite_attr:
                tags.append(f"Finalização {fin}")
            if jump >= elite_attr:
                tags.append(f"Jogo Aéreo {jump}")
            threats.append({
                "name": nm,
                "is_key_player": ph == key_ref,
                "age": _safe_int(pr.get(f"{idx}|age")),
                "position": clean_fm_text(pr.get(f"{idx}|pos")) or "—",
                "value_text": clean_fm_text(pr.get(f"{idx}|tv_s")) or "—",
                "value_max": tv_max,
                "tags": tags[:3],
                "pace": pace,
                "finishing": fin,
                "vision": vis,
            })
        threats.sort(key=lambda x: (0 if x["is_key_player"] else 1, -x["value_max"], -(x["pace"] + x["vision"] + x["finishing"])))
        threats = threats[:6]

    # Métricas do adversário nos últimos jogos
    n = len(recent_matches)
    metrics = None
    if n > 0:
        metrics = {
            "matches_count": n,
            "goals_for_avg": round(sum(m["goals_for"] for m in recent_matches) / n, 2),
            "goals_against_avg": round(sum(m["goals_against"] for m in recent_matches) / n, 2),
            "xg_for_avg": round(sum(m["xg_for"] for m in recent_matches) / n, 2),
            "xg_against_avg": round(sum(m["xg_against"] for m in recent_matches) / n, 2),
            "possession_avg": round(sum(m["possession"] for m in recent_matches) / n, 1),
            "shots_for_avg": round(sum(m["shots_for"] for m in recent_matches) / n, 1),
            "shots_against_avg": round(sum(m["shots_against"] for m in recent_matches) / n, 1),
        }

    # Plano de Jogo Pré-Partida (recomendações concretas)
    gameplan = []
    key_threats_fast = [t for t in threats if t["pace"] >= elite_attr]
    key_player = threats[0] if threats else None

    if key_player:
        kp_note = ", ".join(key_player["tags"]) if key_player["tags"] else key_player["position"]
        gameplan.append({
            "priority": "Alta",
            "area": "Marcação Individual",
            "title": f"Neutralizar o destaque: {key_player['name']} ({key_player['position']})",
            "action": f"Aplique Instruções sobre o Adversário em {key_player['name']} ({kp_note}): 'Pressionar sempre' e 'Forçar para o pé mais fraco' para cortar a criação rival."
        })

    if len(key_threats_fast) >= 2:
        names = ", ".join(t["name"] for t in key_threats_fast[:3])
        gameplan.append({
            "priority": "Alta",
            "area": "Linha Defensiva",
            "title": f"Alerta de contra-ataque em velocidade ({names})",
            "action": "Evite Linha Defensiva 'Muito Alta' sem cobertura — mantenha pelo menos 1 zagueiro em tarefa de Cobrir ou MD em Defender para proteger as costas."
        })

    if metrics:
        if metrics["possession_avg"] >= 55:
            gameplan.append({
                "priority": "Média",
                "area": "Pressão & Posse",
                "title": f"Adversário gosta de ficar com a bola ({metrics['possession_avg']}% de posse)",
                "action": "Aumente a intensidade da pressão na saída curta deles e use 'Contra-atacar' na transição para punir os espaços deixados pelos laterais."
            })
        elif metrics["possession_avg"] <= 46:
            gameplan.append({
                "priority": "Média",
                "area": "Quebra de Bloco Baixo",
                "title": f"Adversário reativo ({metrics['possession_avg']}% de posse média)",
                "action": "Espere um bloco compacto. Abra a amplitude ofensiva, peça cruzamentos rasteiros/ultrapassagens e ative 'Levar a bola até à área' para não desperdiçar chutes de longe."
            })

        if metrics["xg_against_avg"] >= 1.35:
            gameplan.append({
                "priority": "Alta",
                "area": "Exploração Ofensiva",
                "title": f"Defesa rival vulnerável ({metrics['xg_against_avg']} xG sofrido/jogo)",
                "action": "Comece com Mentalidade Positiva/Atacante nos primeiros 25 minutos para pressionar alto e abrir o placar cedo."
            })
        elif metrics["xg_against_avg"] <= 0.85:
            gameplan.append({
                "priority": "Média",
                "area": "Paciência Tática",
                "title": f"Defesa rival bem postada ({metrics['xg_against_avg']} xG sofrido/jogo)",
                "action": "Reduza 1 nível de ritmo para atrair a marcação e aposte forte em bolas paradas e inversões de corredor."
            })

    if not next_match.get("is_home"):
        gameplan.append({
            "priority": "Média",
            "area": "Fator Fora de Casa",
            "title": f"Partida fora de casa em {opp_name}",
            "action": "Segure o ímpeto inicial adversário nos primeiros 15 minutos evitando exposição excessiva nas laterais antes de assumir controle do jogo."
        })

    return {
        "ok": True,
        "opponent": {
            "name": opp_name,
            "league_position": opp_pos,
            "division": opp_div,
            "manager": opp_mgr,
            "expected_tactic": exp_tac or "—",
            "expected_style": exp_style or "—",
            "venue": "Casa" if next_match.get("is_home") else "Fora",
            "days_text": next_match.get("days_text") or "—",
            "match_date": next_match.get("date_display") or "—",
            "competition": next_match.get("competition") or opp_div,
        },
        "form": form_letters,
        "metrics": metrics,
        "threats": threats,
        "gameplan": gameplan,
        "recent_matches": recent_matches,
    }


# =====================================================================
# 2. OTIMIZADOR DE BOLAS PARADAS (SET-PIECE STUDIO)
# =====================================================================
def build_set_piece_plan(snap):
    squad = snap["squad"]
    available = [p for p in squad if p.get("is_available", True) and not p.get("is_on_holiday") and not p.get("is_injured")]
    if not available:
        available = squad

    # Buscar os 5 atributos especialistas de bola parada em 1 único batch rápido
    sp_batch = []
    for idx, p in enumerate(available):
        rh = p.get("ref_handle")
        if not rh:
            continue
        for attr in ("AttributeCorners", "AttributeFreeKicks", "AttributePenaltyTaking", "AttributeLongThrows", "AttributeLongShots"):
            sp_batch.append({"id": f"{idx}|{attr}", "ref": rh, "path": attr})

    sp_res = _post("/batch", sp_batch, timeout=18).get("results", {}) if sp_batch else {}

    scored = []
    for idx, p in enumerate(available):
        attrs = p.get("attributes") or {}
        nat_pos = (p.get("natural_position") or p.get("position") or "").upper()
        is_gk = "GR" in nat_pos or "GK" in nat_pos

        corners = _attr_num(sp_res.get(f"{idx}|AttributeCorners"), 8.0)
        fk = _attr_num(sp_res.get(f"{idx}|AttributeFreeKicks"), 8.0)
        pen = _attr_num(sp_res.get(f"{idx}|AttributePenaltyTaking"), 8.0)
        lthrow = _attr_num(sp_res.get(f"{idx}|AttributeLongThrows"), 6.0)
        lshots = _attr_num(sp_res.get(f"{idx}|AttributeLongShots"), 9.0)

        cross = _attr_num(attrs.get("Cruzamentos"), 9.0)
        tech = _attr_num(attrs.get("Técnica"), 11.0)
        vis = _attr_num(attrs.get("Visão de Jogo"), 10.0)
        comp = _attr_num(attrs.get("Compostura"), 11.0)
        fin = _attr_num(attrs.get("Finalização"), 9.0)
        jump = _attr_num(attrs.get("Impulsão"), 10.0)
        head = _attr_num(attrs.get("Cabeceamento"), 10.0)
        brav = _attr_num(attrs.get("Bravura"), 10.0)
        stren = _attr_num(attrs.get("Força"), 10.0)
        ant = _attr_num(attrs.get("Antecipação"), 11.0)
        pace = _attr_num(attrs.get("Velocidade"), 11.0)
        acc = _attr_num(attrs.get("Aceleração"), 11.0)
        pos_a = _attr_num(attrs.get("Posicionamento"), 10.0)
        tack = _attr_num(attrs.get("Desarme"), 10.0)
        bal = _attr_num(attrs.get("Equilíbrio"), 11.0)

        scored.append({
            "name": p["name"],
            "is_starter": bool(p.get("is_starter")),
            "is_gk": is_gk,
            "position": p.get("starter_ip_pos") or p.get("natural_position") or p.get("position") or "—",
            "role": p.get("tactical_role") or "—",
            "raw": {
                "corners": int(corners),
                "free_kicks": int(fk),
                "penalties": int(pen),
                "long_throws": int(lthrow),
                "long_shots": int(lshots),
                "jumping": int(jump),
                "heading": int(head),
                "bravery": int(brav),
                "composure": int(comp),
                "pace": int(pace),
            },
            "scores": {
                "corner": round(corners * 0.50 + cross * 0.25 + tech * 0.15 + vis * 0.10, 1),
                "free_kick": round(fk * 0.55 + lshots * 0.20 + tech * 0.15 + comp * 0.10, 1),
                "penalty": round(pen * 0.55 + comp * 0.25 + fin * 0.20, 1),
                "long_throw": round(lthrow * 0.65 + stren * 0.20 + bal * 0.15, 1),
                "aerial": round(jump * 0.38 + head * 0.32 + brav * 0.15 + stren * 0.15, 1),
                "edge_box": round(lshots * 0.40 + tech * 0.25 + ant * 0.20 + comp * 0.15, 1),
                "stay_back": round(pace * 0.35 + acc * 0.25 + pos_a * 0.25 + tack * 0.15, 1),
                "counter": round(pace * 0.45 + acc * 0.35 + ant * 0.20, 1),
            }
        })

    outfield = [s for s in scored if not s["is_gk"]]
    starters_out = [s for s in outfield if s["is_starter"]]
    pool = starters_out if len(starters_out) >= 6 else outfield

    def top_takers(key, attr_label, attr_key):
        # Prioriza titulares com leve bônus na listagem, mas mostra também reservas elite
        ranked = sorted(outfield, key=lambda x: (x["scores"][key] + (0.6 if x["is_starter"] else 0.0)), reverse=True)[:4]
        return [{
            "name": x["name"],
            "position": x["position"],
            "is_starter": x["is_starter"],
            "score": x["scores"][key],
            "key_stat_label": attr_label,
            "key_stat_value": x["raw"][attr_key],
            "secondary_stat": f"Compostura {x['raw']['composure']}" if key == "penalty" else f"Rem. Longe {x['raw']['long_shots']}"
        } for x in ranked]

    takers = {
        "corners": top_takers("corner", "Cantos", "corners"),
        "free_kicks": top_takers("free_kick", "Livres", "free_kicks"),
        "penalties": top_takers("penalty", "Penáltis", "penalties"),
        "long_throws": top_takers("long_throw", "Lanç. Longos", "long_throws"),
    }

    # Alocação automática dos 10 jogadores de linha titulares em Escanteio Ofensivo
    used = set()
    attacking_corner = []

    def pick_best(candidates, score_key, role_label, zone, detail_fn):
        avail_c = [c for c in candidates if c["name"] not in used]
        if not avail_c:
            return None
        best = max(avail_c, key=lambda x: x["scores"][score_key])
        used.add(best["name"])
        attacking_corner.append({
            "zone": zone,
            "instruction": role_label,
            "player": best["name"],
            "position": best["position"],
            "score": best["scores"][score_key],
            "detail": detail_fn(best),
        })
        return best

    pick_best(pool, "corner", "Cobrador Principal", "Bandeirinha", lambda x: f"Cantos {x['raw']['corners']} • Nota {x['scores']['corner']}")
    pick_best(pool, "aerial", "Atacar 1º Pau (Alvo Principal)", "1º Pau", lambda x: f"Impulsão {x['raw']['jumping']} • Cabeceio {x['raw']['heading']}")
    pick_best(pool, "aerial", "Atacar 2º Pau", "2º Pau", lambda x: f"Impulsão {x['raw']['jumping']} • Cabeceio {x['raw']['heading']}")
    pick_best(pool, "aerial", "Disputar / Atacar Bola na Área", "Centro da Área", lambda x: f"Impulsão {x['raw']['jumping']} • Bravura {x['raw']['bravery']}")
    pick_best(pool, "aerial", "Atrapalhar Guarda-Redes / Pequena Área", "Pequena Área", lambda x: f"Cabeceio {x['raw']['heading']} • Impulsão {x['raw']['jumping']}")
    pick_best(pool, "edge_box", "Sobras na Entrada da Área", "Entrada da Área", lambda x: f"Remates de Longe {x['raw']['long_shots']}")
    pick_best(pool, "stay_back", "Ficar Atrás (Cobertura 1)", "Defesa", lambda x: f"Velocidade {x['raw']['pace']} • Proteção contra-ataque")
    pick_best(pool, "stay_back", "Ficar Atrás (Cobertura 2)", "Defesa", lambda x: f"Velocidade {x['raw']['pace']} • Cobertura lateral")

    # Defensivo: 3 melhores cabeceadores (zona/marcação) + 2 mais rápidos (puxar contra-ataque)
    def_aerial = sorted(pool, key=lambda x: x["scores"]["aerial"], reverse=True)[:4]
    def_counter = sorted([p for p in pool if p["name"] not in {d["name"] for d in def_aerial[:3]}], key=lambda x: x["scores"]["counter"], reverse=True)[:2]

    squad_avg = _squad_baseline_attr(squad)
    aerial_strong_cut = min(13.5, max(9.8, round(squad_avg - 0.5, 1)))
    avg_aerial = round(sum(x["scores"]["aerial"] for x in def_aerial[:3]) / max(1, len(def_aerial[:3])), 1)
    routine_tip = (
        "Seu trio aéreo titular está acima da média do elenco — priorize cobranças fechadas (com efeito para dentro) no 1º Pau e centro da área."
        if avg_aerial >= aerial_strong_cut else
        "Seu time tem estatura aérea moderada para a divisão — combine cobranças curtas ou na entrada da área com finalizadores de média distância."
    )

    return {
        "ok": True,
        "starters_analyzed": len(starters_out),
        "avg_top3_aerial": avg_aerial,
        "routine_tip": routine_tip,
        "takers": takers,
        "attacking_corner": attacking_corner,
        "defensive_corner": {
            "aerial_markers": [{"name": x["name"], "position": x["position"], "score": x["scores"]["aerial"], "detail": f"Impulsão {x['raw']['jumping']} • Cabeceio {x['raw']['heading']}"} for x in def_aerial],
            "counter_outlets": [{"name": x["name"], "position": x["position"], "score": x["scores"]["counter"], "detail": f"Velocidade {x['raw']['pace']}"} for x in def_counter],
        }
    }


# =====================================================================
# 3. COMPANHEIRO AO VIVO DE PARTIDA (LIVE MATCHDAY COMPANION)
# =====================================================================
def get_live_match_companion(snap):
    club = snap["club"]
    next_match = club.get("next_match") or {}
    club_name = (club.get("name") or "").strip()

    # Descoberta 100% passiva na árvore do FM27 (/tree/find retorna {matches: [{path, value: {__ref, refType}}]})
    match_ref = None
    try:
        found = _get("/tree/find?refType=match&limit=15", timeout=10)
        nodes = found.get("matches", found.get("results", found.get("items", []))) if isinstance(found, dict) else []
        fallback_ref = None
        for it in nodes:
            if not isinstance(it, dict):
                continue
            v = it.get("value")
            if isinstance(v, dict) and "__ref" in v:
                rtype = (v.get("refType") or "").lower()
                if rtype == "match":
                    match_ref = v["__ref"]
                    break
                if not fallback_ref and "match" in rtype and "player" not in rtype and "highlight" not in rtype:
                    fallback_ref = v["__ref"]
            elif "__ref" in it:
                fallback_ref = fallback_ref or it["__ref"]
        if not match_ref:
            match_ref = fallback_ref
    except Exception:
        match_ref = None

    if not match_ref:
        return {
            "ok": True,
            "is_live": False,
            "next_match": next_match,
            "message": "Nenhuma partida ao vivo detectada no FM27 neste momento. Entre na tela do jogo (pré-jogo ou bola rolando) e clique em 'Atualizar' ou ative o monitoramento automático."
        }

    m_batch = [
        {"id": "is_live", "ref": match_ref, "path": "MatchIsLive"},
        {"id": "is_playing", "ref": match_ref, "path": "IsPlaying"},
        {"id": "home_name", "ref": match_ref, "path": "MatchHomeTeamName"},
        {"id": "away_name", "ref": match_ref, "path": "MatchAwayTeamName"},
        {"id": "home_score", "ref": match_ref, "path": "MatchHomeScore"},
        {"id": "away_score", "ref": match_ref, "path": "MatchAwayScore"},
        {"id": "time_slice", "ref": match_ref, "path": "MatchCurrentTimeSlice"},
        {"id": "playback", "ref": match_ref, "path": "MatchPlaybackTime"},
        {"id": "period", "ref": match_ref, "path": "MatchStatePeriod"},
        {"id": "is_home_human", "ref": match_ref, "path": "IsHomeTeamHuman"},
        {"id": "poss_5m", "ref": match_ref, "path": "MatchLastFiveMinutesPossession"},
        {"id": "red_cards", "ref": match_ref, "path": "MatchRedCardCount"},
        {"id": "feedback", "ref": match_ref, "path": "MatchAnalysisFeedback"},
        {"id": "on_pitch", "ref": match_ref, "path": "PlayerMatchStatsOnPitch"},
        {"id": "home_players", "ref": match_ref, "path": "MatchHomeTeamPlayers"},
        {"id": "away_players", "ref": match_ref, "path": "MatchAwayTeamPlayers"},
    ]
    mr = _post("/batch", m_batch, timeout=14).get("results", {})

    home_name = clean_fm_text(mr.get("home_name")) or ""
    away_name = clean_fm_text(mr.get("away_name")) or ""
    is_live = bool(mr.get("is_live") or mr.get("is_playing") or (home_name and away_name))

    if not is_live:
        return {
            "ok": True,
            "is_live": False,
            "next_match": next_match,
            "message": "A tela de partida ainda não iniciou. Assim que a bola rolar, clique em 'Atualizar' para acompanhar fadiga, notas e sugestões em tempo real."
        }

    home_score = _safe_int(mr.get("home_score"), 0) or 0
    away_score = _safe_int(mr.get("away_score"), 0) or 0
    is_home_human = bool(mr.get("is_home_human")) if mr.get("is_home_human") is not None else (club_name.lower() in home_name.lower())
    my_score = home_score if is_home_human else away_score
    opp_score = away_score if is_home_human else home_score

    # Extrair minuto real (MatchPlaybackTime pode vir como '62:14' ou segundos; MatchCurrentTimeSlice como segundos/minutos)
    minute = 0
    pb_val = mr.get("playback")
    if isinstance(pb_val, str) and ":" in pb_val:
        minute = _safe_int(pb_val.split(":")[0], 0) or 0
    elif isinstance(pb_val, (int, float)) and pb_val > 0:
        minute = min(125, round(pb_val / 60)) if pb_val > 130 else int(pb_val)
    if minute == 0:
        ts = _safe_int(mr.get("time_slice"), 0) or 0
        minute = min(125, round(ts / 60)) if ts > 130 else ts

    # Tenta inspecionar jogadores em campo (PlayerMatchStatsOnPitch com fallback para MatchHome/AwayTeamPlayers)
    pitch_players = []
    on_pitch = mr.get("on_pitch")
    human_list = mr.get("home_players") if is_home_human else mr.get("away_players")
    src_items = []
    if isinstance(on_pitch, dict) and on_pitch.get("items"):
        src_items = on_pitch["items"]
    elif isinstance(human_list, dict) and human_list.get("items"):
        src_items = human_list["items"]

    if src_items:
        p_refs = [it["__ref"] for it in src_items[:24] if isinstance(it, dict) and "__ref" in it]
        if p_refs:
            pb = []
            for idx, rh in enumerate(p_refs):
                for prop in ("Name", "Person.Name", "Condition", "MatchRating", "Rating", "YellowCards", "Goals", "Team.Name"):
                    pb.append({"id": f"{idx}|{prop}", "ref": rh, "path": prop})
            pr = _post("/batch", pb, timeout=14).get("results", {})
            seen_p = set()
            for idx in range(len(p_refs)):
                nm = clean_fm_text(pr.get(f"{idx}|Name") or pr.get(f"{idx}|Person.Name"))
                if not nm or nm in seen_p:
                    continue
                t_nm = clean_fm_text(pr.get(f"{idx}|Team.Name")) or ""
                if t_nm and club_name and club_name.lower() not in t_nm.lower():
                    continue
                seen_p.add(nm)
                raw_c = pr.get(f"{idx}|Condition")
                cond = _safe_float(raw_c, 100.0)
                if 0 < cond <= 1.0:
                    cond = round(cond * 100)
                elif cond > 100:
                    cond = round(cond / 100)
                rating = _safe_float(pr.get(f"{idx}|MatchRating") or pr.get(f"{idx}|Rating"), 0.0)
                yc = _safe_int(pr.get(f"{idx}|YellowCards"), 0) or 0
                pitch_players.append({
                    "name": nm,
                    "condition": max(0, min(100, int(cond))),
                    "rating": round(rating, 1) if rating > 0 else None,
                    "yellow_card": yc > 0,
                })
            pitch_players.sort(key=lambda x: x["condition"])

    # Recomendações de beira de campo em tempo real
    advice = []
    diff = my_score - opp_score
    if minute >= 72 and diff == 1:
        advice.append({
            "priority": "Alta",
            "title": f"Segurar vantagem mínima ({my_score}–{opp_score} aos {minute}')",
            "action": "Baixe 1 nível a Mentalidade (Equilibrada/Cautelosa), ative 'Perder Tempo' moderado e coloque um volante/lateral descansado."
        })
    elif minute >= 60 and diff < 0:
        advice.append({
            "priority": "Alta",
            "title": f"Buscar o resultado ({my_score}–{opp_score} aos {minute}')",
            "action": "Suba a Mentalidade para Atacante, aumente o Ritmo e renove os pontas/atacante com jogadores de maior velocidade do banco."
        })
    elif minute >= 65 and diff == 0:
        advice.append({
            "priority": "Média",
            "title": f"Jogo empatado na reta final ({minute}')",
            "action": "Momento ideal para 2–3 substituições de impacto (meio-campo e pontas) aproveitando o cansaço da defesa adversária."
        })

    tired = [p for p in pitch_players if p["condition"] < 68]
    if tired:
        names = ", ".join(f"{p['name']} ({p['condition']}%)" for p in tired[:3])
        advice.append({
            "priority": "Alta",
            "title": "Alerta de fadiga em campo — substituir",
            "action": f"Considere sacar {names} para evitar lesão muscular e queda na pressão defensiva."
        })

    yellowed = [p for p in pitch_players if p["yellow_card"]]
    if yellowed:
        names = ", ".join(p["name"] for p in yellowed[:3])
        advice.append({
            "priority": "Média",
            "title": "Jogadores amarelados em risco de expulsão",
            "action": f"Aplique 'Desarme mais suave' ou prepare substituição para: {names}."
        })

    low_rated = [p for p in pitch_players if p["rating"] is not None and p["rating"] <= 6.3 and minute >= 55]
    if low_rated:
        names = ", ".join(f"{p['name']} ({p['rating']})" for p in low_rated[:3])
        advice.append({
            "priority": "Média",
            "title": "Rendimento abaixo da média na partida",
            "action": f"Avalie substituição ou ajuste de função para: {names}."
        })

    if not advice:
        advice.append({
            "priority": "Normal",
            "title": "Partida sob controle",
            "action": "Mantenha a estrutura atual e reserve substituições de energia para a janela dos 60–70 minutos."
        })

    return {
        "ok": True,
        "is_live": True,
        "match": {
            "home_team": home_name,
            "away_team": away_name,
            "home_score": home_score,
            "away_score": away_score,
            "minute": minute,
            "is_home_human": is_home_human,
            "poss_last_5m": mr.get("poss_5m"),
            "red_cards": _safe_int(mr.get("red_cards"), 0) or 0,
        },
        "players_on_pitch": pitch_players,
        "advice": advice,
    }
