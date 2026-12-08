"""
FM27 Assistant - Match & Tactical Performance Analyst Engine
Lê dados reais das partidas recentes (placar, xG pró/contra, posse, chutes, chutes no alvo,
escanteios), instruções e críticas oficiais da tática ativa, coesão de jogo e padrões de
assistências/gols para gerar diagnósticos táticos acionáveis de melhoria de desempenho.
"""

import json
import urllib.request
from bepinex_bridge import BRIDGE_BASE, clean_fm_text


def _get(path, timeout=15):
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


def _extract_list_strings(obj):
    if not isinstance(obj, dict):
        return []
    out = []
    for it in obj.get("items", []):
        s = clean_fm_text(str(it)) if it is not None else ""
        low = s.lower()
        if s and "sem dados" not in low and "não há nenhum conselho" not in low and "no advice" not in low and "no data" not in low:
            out.append(s)
    return out


def analyze_team_performance(snap):
    """
    Executa análise completa de desempenho em partidas + auditoria da tática atual.
    """
    club = snap["club"]
    squad = snap["squad"]
    refs = club.get("refs") or {}
    mgr_ref = refs.get("manager")
    team_ref = refs.get("team")
    tactic_ref = refs.get("tactic")
    club_name = (club.get("name") or "").strip()
    club_name_low = club_name.lower()

    if not team_ref or not tactic_ref:
        return {"ok": False, "error": "Referências de equipe ou tática indisponíveis no FM27."}

    # 1. Ler dados táticos + críticas oficiais + coesão + análise de gols/assistências + lista de jogos
    main_batch = [
        {"id": "mentality", "ref": tactic_ref, "path": "MentalityString"},
        {"id": "intensity", "ref": tactic_ref, "path": "TacticalIntensity"},
        {"id": "crit_ip", "ref": tactic_ref, "path": "EvaluationCritiques", "ctx": {"InPossession": "true"}},
        {"id": "crit_oop", "ref": tactic_ref, "path": "EvaluationCritiques", "ctx": {"InPossession": "false"}},
        {"id": "form_all", "ref": team_ref, "path": "RecentFormValuesAllComps"},
        {"id": "cohesion", "ref": team_ref, "path": "MatchCohesionFeedback"},
        {"id": "as_sc", "ref": team_ref, "path": "AssistAnalysisScoring.SummaryStrings", "ctx": {"human": mgr_ref}},
        {"id": "as_co", "ref": team_ref, "path": "AssistAnalysisConceding.SummaryStrings", "ctx": {"human": mgr_ref}},
        {"id": "go_sc", "ref": team_ref, "path": "GoalAnalysisScoring.SummaryStrings", "ctx": {"human": mgr_ref}},
        {"id": "go_co", "ref": team_ref, "path": "GoalAnalysisConceding.SummaryStrings", "ctx": {"human": mgr_ref}},
        {"id": "last_fix", "ref": team_ref, "path": "LastFixture"},
    ]
    res = _post("/batch", main_batch).get("results", {})

    mentality = clean_fm_text(res.get("mentality")) or "Equilibrada"
    tactical_intensity = _safe_int(res.get("intensity"), 3)
    critiques_ip = _extract_list_strings(res.get("crit_ip"))
    critiques_oop = _extract_list_strings(res.get("crit_oop"))
    all_critiques = [{"phase": "Com Posse", "text": c} for c in critiques_ip] + [{"phase": "Sem Posse", "text": c} for c in critiques_oop]

    # Coesão de jogo
    cohesion_score = None
    cohesion_label = "—"
    cohesion_desc = ""
    coh_obj = res.get("cohesion")
    if isinstance(coh_obj, dict) and "__ref" in coh_obj:
        try:
            coh_rec = _get(f"/record?ref={coh_obj['__ref']}")
            emap = {e["name"]: e["value"] for e in coh_rec.get("entries", [])}
            cohesion_score = _safe_int(emap.get("CurrentDynamicSupportValue100") or emap.get("CurrentDynamicSupportValue"))
            cohesion_label = clean_fm_text(str(emap.get("CurrentDynamicSupportStringShort") or "")) or "—"
            cohesion_desc = clean_fm_text(str(emap.get("CurrentDynamicSupportStringLong") or emap.get("Description") or ""))
        except Exception:
            pass

    # Padrões oficiais de gols e assistências
    patterns_scoring = _extract_list_strings(res.get("as_sc")) + _extract_list_strings(res.get("go_sc"))
    patterns_conceding = _extract_list_strings(res.get("as_co")) + _extract_list_strings(res.get("go_co"))

    # Forma recente (3=V, 1=E, 0=D)
    form_raw = (res.get("form_all") or {}).get("items", []) if isinstance(res.get("form_all"), dict) else []
    form_letters = ["V" if v == 3 else ("E" if v == 1 else "D") for v in form_raw if isinstance(v, (int, float))]

    # 2. Ler últimos 8 jogos + próximos 5 jogos via FixtureList (com fallback para LastFixture)
    fixture_refs = []
    try:
        fl = _get(f"/query?ref={team_ref}&path=FixtureList&ctx=PreviousAmount=8,FutureAmount=5,FixturePadding=0,YearIndex=0&timeout=2500")
        if fl.get("ok") and isinstance(fl.get("value"), dict):
            fixture_refs = [it["__ref"] for it in fl["value"].get("items", []) if isinstance(it, dict) and "__ref" in it]
    except Exception:
        pass

    lf_obj = res.get("last_fix")
    if not fixture_refs and isinstance(lf_obj, dict) and "__ref" in lf_obj:
        fixture_refs = [lf_obj["__ref"]]

    played_matches = []
    upcoming_matches = []

    if fixture_refs:
        f_batch = []
        f_fields = [
            "FixtureDate", "Competition.Name", "HomeTeam.Name", "AwayTeam.Name",
            "HomeScore", "AwayScore", "HomeExpectedGoals", "AwayExpectedGoals",
            "HomePossession", "AwayPossession", "HomeShots", "AwayShots",
            "HomeShotsOnTarget", "AwayShotsOnTarget", "HomeCorners", "AwayCorners",
            "HomeFouls", "AwayFouls"
        ]
        for idx, fh in enumerate(fixture_refs[:14]):
            for prop in f_fields:
                f_batch.append({"id": f"{idx}|{prop}", "ref": fh, "path": prop})
        f_res = _post("/batch", f_batch, timeout=20).get("results", {})

        seen_keys = set()
        for idx in range(min(14, len(fixture_refs))):
            h_name = clean_fm_text(f_res.get(f"{idx}|HomeTeam.Name")) or ""
            a_name = clean_fm_text(f_res.get(f"{idx}|AwayTeam.Name")) or ""
            if not h_name and not a_name:
                continue
            dt_obj = f_res.get(f"{idx}|FixtureDate")
            dt_iso = dt_obj.get("iso", "") if isinstance(dt_obj, dict) else ""
            dt_disp = dt_obj.get("display", "") if isinstance(dt_obj, dict) else ""
            comp = clean_fm_text(f_res.get(f"{idx}|Competition.Name")) or "Partida"

            dedup = f"{dt_iso}|{h_name}|{a_name}"
            if dedup in seen_keys:
                continue
            seen_keys.add(dedup)

            is_home = (club_name_low in h_name.lower()) if club_name_low else True
            opponent = a_name if is_home else h_name

            hs = _safe_int(f_res.get(f"{idx}|HomeScore"))
            as_ = _safe_int(f_res.get(f"{idx}|AwayScore"))

            if hs is not None and as_ is not None and hs >= 0 and as_ >= 0:
                gf = hs if is_home else as_
                ga = as_ if is_home else hs
                hxg = _safe_float(f_res.get(f"{idx}|HomeExpectedGoals"))
                axg = _safe_float(f_res.get(f"{idx}|AwayExpectedGoals"))
                xg_for = round(hxg if is_home else axg, 2)
                xg_against = round(axg if is_home else hxg, 2)

                hpos = _safe_int(f_res.get(f"{idx}|HomePossession"), 50)
                apos = _safe_int(f_res.get(f"{idx}|AwayPossession"), 50)
                poss = hpos if is_home else apos

                hsh = _safe_int(f_res.get(f"{idx}|HomeShots"), 0)
                ash = _safe_int(f_res.get(f"{idx}|AwayShots"), 0)
                shots_for = hsh if is_home else ash
                shots_against = ash if is_home else hsh

                hsot = _safe_int(f_res.get(f"{idx}|HomeShotsOnTarget"), 0)
                asot = _safe_int(f_res.get(f"{idx}|AwayShotsOnTarget"), 0)
                sot_for = hsot if is_home else asot
                sot_against = asot if is_home else hsot

                hcor = _safe_int(f_res.get(f"{idx}|HomeCorners"), 0)
                acor = _safe_int(f_res.get(f"{idx}|AwayCorners"), 0)
                corners_for = hcor if is_home else acor

                outcome = "V" if gf > ga else ("E" if gf == ga else "D")
                played_matches.append({
                    "date_iso": dt_iso,
                    "date_display": dt_disp,
                    "competition": comp,
                    "is_home": is_home,
                    "venue": "Casa" if is_home else "Fora",
                    "opponent": opponent,
                    "goals_for": gf,
                    "goals_against": ga,
                    "score_text": f"{gf} - {ga}",
                    "outcome": outcome,
                    "xg_for": xg_for,
                    "xg_against": xg_against,
                    "possession": poss,
                    "shots_for": shots_for,
                    "shots_against": shots_against,
                    "sot_for": sot_for,
                    "sot_against": sot_against,
                    "corners_for": corners_for,
                })
            else:
                upcoming_matches.append({
                    "date_iso": dt_iso,
                    "date_display": dt_disp,
                    "competition": comp,
                    "venue": "Casa" if is_home else "Fora",
                    "opponent": opponent,
                })

    played_matches.sort(key=lambda m: m["date_iso"], reverse=True)
    upcoming_matches.sort(key=lambda m: m["date_iso"])

    # 3. Métricas agregadas reais
    n = len(played_matches)
    if n > 0:
        wins = sum(1 for m in played_matches if m["outcome"] == "V")
        draws = sum(1 for m in played_matches if m["outcome"] == "E")
        losses = sum(1 for m in played_matches if m["outcome"] == "D")
        tot_gf = sum(m["goals_for"] for m in played_matches)
        tot_ga = sum(m["goals_against"] for m in played_matches)
        tot_xgf = round(sum(m["xg_for"] for m in played_matches), 2)
        tot_xga = round(sum(m["xg_against"] for m in played_matches), 2)
        tot_shots = sum(m["shots_for"] for m in played_matches)
        tot_sot = sum(m["sot_for"] for m in played_matches)
        tot_shots_ag = sum(m["shots_against"] for m in played_matches)
        avg_poss = round(sum(m["possession"] for m in played_matches) / n, 1)

        metrics = {
            "matches_count": n,
            "wins": wins,
            "draws": draws,
            "losses": losses,
            "win_rate": round((wins / n) * 100, 1),
            "points_pct": round(((wins * 3 + draws) / (n * 3)) * 100, 1),
            "goals_for_avg": round(tot_gf / n, 2),
            "goals_against_avg": round(tot_ga / n, 2),
            "xg_for_avg": round(tot_xgf / n, 2),
            "xg_against_avg": round(tot_xga / n, 2),
            "finishing_delta": round(tot_gf - tot_xgf, 2),
            "defensive_delta": round(tot_xga - tot_ga, 2),  # positivo = sofre menos que o xG (GR/defesa segura)
            "possession_avg": avg_poss,
            "shots_for_avg": round(tot_shots / n, 1),
            "shots_against_avg": round(tot_shots_ag / n, 1),
            "shot_accuracy_pct": round((tot_sot / max(1, tot_shots)) * 100, 1),
            "xg_per_shot": round(tot_xgf / max(1, tot_shots), 3),
        }
    else:
        metrics = None

    # 4. MOTOR DE DIAGNÓSTICO E RECOMENDAÇÕES TÁTICAS ACIONÁVEIS
    recommendations = []
    strengths = []
    te = (club.get("current_tactic") or {}).get("tactical_effectiveness") or {}
    areas = te.get("areas") or []
    high_risk_cnt = club.get("high_risk_count", 0)

    # 4A. Conflitos estruturais oficiais do FM27 (EvaluationCritiques)
    for crit in all_critiques:
        txt = crit["text"]
        pos_tag = txt.split(" - ", 1)[0].strip() if " - " in txt and len(txt.split(" - ", 1)[0].strip()) <= 12 else ""
        title_str = f"Conflito de funções — {pos_tag} ({crit['phase']})" if pos_tag else f"Conflito de funções ({crit['phase']})"
        recommendations.append({
            "category": "Estrutura Tática",
            "priority": "Alta",
            "title": title_str,
            "diagnosis": txt,
            "action": "Ajuste uma das funções citadas (ex: troque um médio ofensivo por função de apoio/construção ou mude o ponta invertido para aberto) para evitar sobreposição no mesmo corredor."
        })

    # 4B. Análise de Eficácia Tática (áreas críticas < 55%)
    weak_areas = [a for a in areas if a["overall"] < 55]
    if weak_areas:
        labels = ", ".join(f"{a['label']} ({a['overall']}%)" for a in weak_areas[:3])
        recommendations.append({
            "category": "Familiaridade Tática",
            "priority": "Alta" if weak_areas[0]["overall"] < 50 else "Média",
            "title": "Áreas táticas ainda abaixo do ideal",
            "diagnosis": f"Pilares com menor entendimento: {labels}.",
            "action": "Mantenha o plano mensal de treinos focado nessas sessões e evite trocar radicalmente a formação antes de consolidar acima de 65%."
        })

    # 4C. Intensidade Tática vs Carga Física (ignora dia pós-jogo para não gerar falso alerta)
    match_ctx = club.get("match_context") or {}
    if tactical_intensity is not None and tactical_intensity >= 5 and match_ctx.get("is_matchday") and high_risk_cnt >= 3:
        recommendations.append({
            "category": "Gestão Física",
            "priority": "Alta",
            "title": f"Intensidade tática máxima (5/5) com {high_risk_cnt} atleta(s) em risco no dia de jogo",
            "diagnosis": f"Sua tática ({mentality}) exige esforço físico extremo e o elenco chega ao dia da partida sobrecarregado.",
            "action": "Crie um slot secundário de controle (Mentalidade Positiva/Equilibrada + Pressão Média) para segurar vantagens após os 60 minutos."
        })

    # 4D. Coesão de Jogo
    if cohesion_score is not None and cohesion_score < 58:
        recommendations.append({
            "category": "Entrosamento",
            "priority": "Média",
            "title": f"Coesão de jogo moderada ({cohesion_score}/100)",
            "diagnosis": cohesion_desc or "Os jogadores ainda estão construindo conexões automáticas em campo.",
            "action": "Inclua 1 sessão de 'Coesão da equipa' por quinzena e evite rodar mais de 3–4 titulares de uma só vez."
        })
    elif cohesion_score is not None and cohesion_score >= 62:
        strengths.append(f"Boa coesão coletiva ({cohesion_score}/100 — {cohesion_label}).")

    # 4E. Análise estatística real das partidas (xG, Posse, Finalização, Defesa)
    if metrics:
        # Qualidade média das chances (xG/chute)
        if metrics["shots_for_avg"] >= 15 and metrics["xg_per_shot"] < 0.095:
            recommendations.append({
                "category": "Criação de Chances",
                "priority": "Média",
                "title": f"Volume alto de chutes com baixo xG/chute ({metrics['xg_per_shot']})",
                "diagnosis": f"O time finaliza {metrics['shots_for_avg']}x por jogo, mas com média baixa de perigo por chute (muitos remates precipitados ou de fora da área).",
                "action": "Ative 'Levar a bola até à área' (Work Ball Into Box) ou reduza a liberdade de remate de longe nos médios."
            })

        # Desperdício ou conversão clínica
        if metrics["finishing_delta"] <= -1.2:
            recommendations.append({
                "category": "Finalização",
                "priority": "Alta",
                "title": f"Desperdício de chances (Gols vs xG: {metrics['finishing_delta']})",
                "diagnosis": f"O time cria {metrics['xg_for_avg']} xG/jogo, mas marca apenas {metrics['goals_for_avg']} gols/jogo.",
                "action": "Verifique a Compostura/Finalização do atacante titular e adicione sessões de 'Criação de Oportunidades' / foco individual em Finalização."
            })
        elif metrics["xg_for_avg"] >= 1.8:
            strengths.append(f"Ataque altamente produtivo: média de {metrics['goals_for_avg']} gols/jogo ({metrics['xg_for_avg']} xG/jogo).")

        # Posse estéril vs Domínio efetivo
        if metrics["possession_avg"] >= 58 and metrics["xg_for_avg"] < 1.35:
            recommendations.append({
                "category": "Progressão Ofensiva",
                "priority": "Alta",
                "title": f"Posse alta ({metrics['possession_avg']}%) com pouca penetração ({metrics['xg_for_avg']} xG)",
                "diagnosis": "A equipe controla a bola, mas circula demais sem romper a última linha adversária.",
                "action": "Aumente o Ritmo em 1 nível, ative 'Passar para o espaço' ou adicione um jogador com tarefa de Ataque infiltrando na área."
            })
        elif metrics["possession_avg"] >= 56 and metrics["xg_for_avg"] >= 1.7:
            strengths.append(f"Domínio territorial eficiente: {metrics['possession_avg']}% de posse convertida em alto volume ofensivo.")

        # Solidez defensiva vs exposição
        if metrics["xg_against_avg"] >= 1.35 or metrics["shots_against_avg"] >= 12.0:
            recommendations.append({
                "category": "Solidez Defensiva",
                "priority": "Alta",
                "title": f"Defesa concedendo muitas chances ({metrics['xg_against_avg']} xG contra/jogo)",
                "diagnosis": f"Adversários finalizam {metrics['shots_against_avg']}x por jogo ({metrics['goals_against_avg']} gols sofridos/jogo).",
                "action": "Baixe 1 nível a Linha Defensiva contra adversários rápidos, use um Médio Defensivo com tarefa de Defender e cheque se os laterais não estão subindo ambos ao mesmo tempo."
            })
        elif metrics["xg_against_avg"] <= 0.85:
            strengths.append(f"Sistema defensivo sólido: apenas {metrics['xg_against_avg']} xG cedido e {metrics['shots_against_avg']} chutes sofridos por jogo.")

        # Pontaria
        if metrics["shot_accuracy_pct"] < 35 and metrics["shots_for_avg"] >= 10:
            recommendations.append({
                "category": "Eficiência Ofensiva",
                "priority": "Média",
                "title": f"Pontaria abaixo do ideal ({metrics['shot_accuracy_pct']}% no alvo)",
                "diagnosis": "Menos de 35% das finalizações acertam o gol, reduzindo pressão sobre o goleiro rival.",
                "action": "Reduza ligeiramente o Ritmo no terço final para melhorar tomada de decisão na hora do chute."
            })
        elif metrics["shot_accuracy_pct"] >= 45:
            strengths.append(f"Boa pontaria nas finalizações ({metrics['shot_accuracy_pct']}% no alvo).")

    # Score geral do Analista (0..100)
    perf_score = te.get("overall", 60)
    if metrics:
        xg_diff_avg = metrics["xg_for_avg"] - metrics["xg_against_avg"]
        match_score = min(98, max(35, 62 + xg_diff_avg * 14 + (metrics["points_pct"] - 50) * 0.35))
        perf_score = round(match_score * 0.65 + (te.get("overall", 60)) * 0.35)

    return {
        "ok": True,
        "performance_score": perf_score,
        "tactic_summary": {
            "name": (club.get("current_tactic") or {}).get("name") or "—",
            "ip_formation": (club.get("current_tactic") or {}).get("ip_formation") or "—",
            "oop_formation": (club.get("current_tactic") or {}).get("oop_formation") or "—",
            "mentality": mentality,
            "intensity": tactical_intensity,
            "te_overall": te.get("overall", 0),
        },
        "cohesion": {
            "score": cohesion_score,
            "label": cohesion_label,
            "description": cohesion_desc,
        },
        "form": form_letters,
        "metrics": metrics,
        "critiques": all_critiques,
        "patterns": {
            "scoring": patterns_scoring,
            "conceding": patterns_conceding,
        },
        "recommendations": recommendations,
        "strengths": strengths,
        "recent_matches": played_matches,
        "upcoming_matches": upcoming_matches[:5],
    }
