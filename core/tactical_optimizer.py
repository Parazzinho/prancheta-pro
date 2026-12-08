"""
FM27 Assistant - Tactical Effectiveness Optimizer
Lê os 8 scores oficiais de Eficácia Tática, os 11 titulares reais escalados e o
calendário editável da semana atual para gerar:
1) Plano cirúrgico de alterações no Treino Coletivo (sessão por sessão)
2) Plano cirúrgico de alterações nos Treinos Individuais (Função, Intensidade e Foco Adicional)
Usando os IDs numéricos oficiais (PropertyValue) do FM27 — funciona em qualquer idioma!
"""

from cadence_tracker import is_player_focus_locked

# Sessões de proteção física (IDs oficiais do FM27)
SESSION_RECOVERY = (301, "Recuperação")
SESSION_REST = (300, "Descanso")
SESSION_LIGHT_FITNESS = (302, "Treino físico ligeiro")
SESSION_FITNESS_ID = 303
SESSION_HEAVY_FITNESS_ID = 304
SESSION_INDIVIDUAL_DEV = (200, "Desenvolvimento individual")
SESSION_TEAM_BONDING = (400, "Coesão da equipa")

# Mapeamento de atributo gargalo -> (PropertyValue oficial FM27, Nome PT, Explicação)
# Validado 100% em tempo real contra IndividualTrainingAdditionalFocusList do FM27
BOTTLENECK_TO_FM_FOCUS_OUTFIELD = {
    "Finalização": (22, "Finalização", "Melhora Finalização, Remates de Longe e Técnica"),
    "Compostura": (21, "Último Terço", "Melhora Compostura, Decisões e Visão no terço final"),
    "Decisões": (21, "Último Terço", "Melhora Tomada de Decisão, Compostura e Visão de Jogo"),
    "Passe": (23, "Passe", "Melhora Passe e Técnica de distribuição"),
    "Visão de Jogo": (14, "Criação de oportunidades", "Melhora Visão de Jogo, Passe, Cruzamentos e Decisões"),
    "Cruzamentos": (24, "Cruzamentos", "Melhora Cruzamentos e Técnica"),
    "Drible": (25, "Controlo de Bola", "Melhora Drible/Finta, Primeiro Toque e Técnica"),
    "Primeiro Toque": (25, "Controlo de Bola", "Melhora Primeiro Toque, Finta e Técnica"),
    "Técnica": (25, "Controlo de Bola", "Melhora Técnica, Primeiro Toque e Finta"),
    "Desarme": (26, "Desarme", "Melhora Desarme e Agressividade"),
    "Marcação": (27, "Marcação", "Melhora Marcação e Concentração"),
    "Posicionamento": (19, "Posicionamento Defensivo", "Melhora Posicionamento, Concentração e Decisões"),
    "Concentração": (19, "Posicionamento Defensivo", "Melhora Concentração, Posicionamento e Decisões"),
    "Antecipação": (18, "Contenção", "Melhora Antecipação, Marcação e Posicionamento"),
    "Aceleração": (9, "Rapidez", "Melhora Aceleração e Velocidade"),
    "Velocidade": (9, "Rapidez", "Melhora Velocidade e Aceleração"),
    "Resistência": (12, "Cardio", "Melhora Resistência e Índice de Trabalho"),
    "Índice de Trabalho": (12, "Cardio", "Melhora Índice de Trabalho e Resistência"),
    "Força": (11, "Resistência", "Melhora Força e Impulsão"),
    "Equilíbrio": (10, "Agilidade e Equilíbrio", "Melhora Equilíbrio e Agilidade"),
    "Agilidade": (10, "Agilidade e Equilíbrio", "Melhora Agilidade e Equilíbrio"),
    "Impulsão": (11, "Resistência", "Melhora Impulsão e Força"),
    "Cabeceamento": (28, "Jogo Aéreo", "Melhora Cabeceamento e Bravura"),
    "Sem Bola": (20, "Movimento Atacante", "Melhora Sem Bola, Antecipação e Decisões ofensivas"),
    "Trabalho em Equipe": (15, "Retenção da bola", "Melhora Trabalho de Equipa, Compostura e Primeiro Toque"),
}

BOTTLENECK_TO_FM_FOCUS_GK = {
    "Reflexos": (29, "GR Defesa de remates", "Melhora Reflexos, Antecipação, Posicionamento e Agilidade"),
    "Antecipação": (29, "GR Defesa de remates", "Melhora Antecipação, Reflexos e Posicionamento"),
    "Posicionamento": (29, "GR Defesa de remates", "Melhora Posicionamento, Reflexos e Agilidade"),
    "Agilidade": (29, "GR Defesa de remates", "Melhora Agilidade e Reflexos"),
    "Alcance Aéreo": (30, "Jogo de mãos do GR", "Melhora Alcance Aéreo, Jogo de Mãos e Concentração"),
    "Jogo de Mãos": (30, "Jogo de mãos do GR", "Melhora Jogo de Mãos, Alcance Aéreo e Concentração"),
    "Concentração": (30, "Jogo de mãos do GR", "Melhora Concentração e Jogo de Mãos"),
    "Um Para Um": (31, "Defesa do GR", "Melhora Um Para Um, Comando de Área e Comunicação"),
    "Comando de Área": (31, "Defesa do GR", "Melhora Comando de Área, Comunicação e Um Para Um"),
    "Comunicação": (31, "Defesa do GR", "Melhora Comunicação e Comando de Área"),
    "Passe": (32, "Distribuição do GR", "Melhora Passe, Pontapé, Lançamentos e Compostura"),
    "Primeiro Toque": (32, "Distribuição do GR", "Melhora Primeiro Toque, Passe e Distribuição do GR"),
    "Compostura": (32, "Distribuição do GR", "Melhora Compostura, Visão de Jogo e Distribuição do GR"),
    "Visão de Jogo": (32, "Distribuição do GR", "Melhora Visão de Jogo e Distribuição do GR"),
    "Chute": (32, "Distribuição do GR", "Melhora Pontapé e Distribuição do GR"),
    "Arremesso": (32, "Distribuição do GR", "Melhora Lançamentos e Distribuição do GR"),
    "Velocidade": (9, "Rapidez", "Melhora Velocidade e Aceleração"),
    "Aceleração": (9, "Rapidez", "Melhora Aceleração e Velocidade"),
    "Força": (11, "Resistência", "Melhora Força, Impulsão e Alcance Aéreo"),
    "Equilíbrio": (10, "Agilidade e Equilíbrio", "Melhora Equilíbrio e Agilidade"),
}


PROFILE_CONFIG = {
    "conservative": {
        "label": "Anti-Lesões",
        "tactical_normal": 3,
        "tactical_caution": 2,
        "tactical_crisis": 1,
        "recovery_normal": 1,
        "recovery_caution": 2,
        "recovery_crisis": 2,
        "focus_bottleneck_max": 11,
        "allow_double_intensity": False,
        "double_max_age": 24,
        "focus_cooldown_days": 30,
    },
    "balanced": {
        "label": "Equilibrado",
        "tactical_normal": 4,
        "tactical_caution": 3,
        "tactical_crisis": 2,
        "recovery_normal": 0,
        "recovery_caution": 1,
        "recovery_crisis": 2,
        "focus_bottleneck_max": 12,
        "allow_double_intensity": True,
        "double_max_age": 26,
        "focus_cooldown_days": 28,
    },
    "aggressive": {
        "label": "Evolução Máxima",
        "tactical_normal": 4,
        "tactical_caution": 3,
        "tactical_crisis": 2,
        "recovery_normal": 0,
        "recovery_caution": 1,
        "recovery_crisis": 1,
        "focus_bottleneck_max": 13,
        "allow_double_intensity": True,
        "double_max_age": 29,
        "focus_cooldown_days": 21,
    },
}


def build_optimization_plan(club, squad, analyzed_squad, live_schedule, horizon="month", profile="balanced"):
    """
    Constrói o plano completo e assertivo de alterações coletivas e individuais
    baseado exclusivamente na Eficácia Tática oficial, estado físico e perfil do treinador.
    """
    cfg = PROFILE_CONFIG.get(profile, PROFILE_CONFIG["balanced"])
    te = (club.get("current_tactic") or {}).get("tactical_effectiveness") or {}
    areas = te.get("areas") or []  # Já ordenadas da menor nota para a maior!
    match_ctx = club.get("match_context") or {}
    is_matchday = bool(match_ctx.get("is_matchday") or (club.get("next_match") or {}).get("is_matchday"))
    is_post_match_recovery = bool(match_ctx.get("is_post_match_recovery"))

    high_risk_count = sum(1 for p in squad if p.get("is_available", True) and p.get("injury_risk") in ("Elevado", "Lesionado"))
    high_risk_starters = sum(1 for p in squad if p.get("is_starter") and p.get("is_available", True) and (p.get("injury_risk") == "Elevado" or p.get("condition", 95) < 85))
    # Escudo de fadiga aguda só dispara EM DIAS DE JOGO — evita falsos alertas 1 dia pós-jogo!
    injury_crisis = is_matchday and ((high_risk_starters >= 4) or (high_risk_count >= 6))
    injury_caution = is_matchday and (not injury_crisis) and ((high_risk_starters >= 2) or (high_risk_count >= 3))
    buy_in = te.get("player_buy_in", 60)

    # 1. PLANO COLETIVO (Horizonte Mensal de até 4 semanas ou Semana Única)
    collective_changes = []
    priority_areas = [a for a in areas if a["overall"] < 62 or a["training_contribution"] < 30]
    if not priority_areas:
        priority_areas = areas[:3]

    area_by_stype = {a["session_type"]: a for a in areas}
    raw_weeks = (live_schedule or {}).get("weeks") or []
    if raw_weeks:
        target_weeks = raw_weeks[:1] if horizon == "week" else raw_weeks[:4]
    else:
        fallback_days = (live_schedule or {}).get("days") or []
        target_weeks = [{
            "week_index": 0,
            "week_label": "Semana Atual",
            "week_start_iso": "",
            "schedule_name": (live_schedule or {}).get("title", ""),
            "days": fallback_days
        }] if fallback_days else []

    priority_stypes = {a["session_type"] for a in priority_areas}
    is_next_week = bool((live_schedule or {}).get("is_next_week", False))
    priority_cursor = 0
    team_bonding_added = False

    for wk in target_weeks:
        wk_idx = wk.get("week_index", 0)
        wk_label = wk.get("week_label", f"Semana {wk_idx + 1}")
        wk_start_iso = wk.get("week_start_iso", "")

        # Idempotência + Proteção contra Lesões:
        # Se o elenco está em alerta vermelho de lesões, reduzimos a meta de sessões táticas pesadas
        # para 2/semana e garantimos pelo menos 2 sessões de Recuperação (301) por semana!
        existing_priority_sessions = sum(
            1
            for d in wk.get("days", [])
            for s in d.get("sessions", [])
            if s.get("session_type") in priority_stypes
        )
        existing_recovery_sessions = sum(
            1
            for d in wk.get("days", [])
            for s in d.get("sessions", [])
            if s.get("session_type") in (300, 301)
        )
        tactical_target = cfg["tactical_crisis"] if injury_crisis else (cfg["tactical_caution"] if injury_caution else cfg["tactical_normal"])
        recovery_target = cfg["recovery_crisis"] if injury_crisis else (cfg["recovery_caution"] if injury_caution else cfg["recovery_normal"])

        tactical_slots_needed = max(0, tactical_target - existing_priority_sessions)
        recovery_slots_needed = max(0, recovery_target - existing_recovery_sessions)
        tactical_added_wk = 0
        recovery_added_wk = 0
        heavy_replaced_wk = 0

        for day in wk.get("days", []):
            day_key = day.get("day_key", "")
            day_ref = day.get("day_ref")
            date_display = day.get("date_display", "")
            date_iso = day.get("date_iso", "")

            for sess in day.get("sessions", []):
                if not sess.get("can_edit"):
                    continue

                cur_type = sess.get("session_type")
                cur_name = sess.get("name", "Descanso")
                day_name = day.get("day", "")
                day_idx = sess.get("day_index", day.get("day_index", 0))
                sess_idx = sess.get("session_index", 0)

                base_meta = {
                    "id": f"col_w{wk_idx}_{day_idx}_{sess_idx}",
                    "week_index": wk_idx,
                    "week_label": wk_label,
                    "week_start_iso": wk_start_iso,
                    "day": day_name,
                    "day_key": day_key,
                    "day_ref": day_ref,
                    "date_display": date_display,
                    "date_iso": date_iso,
                    "is_next_week": is_next_week,
                    "day_index": day_idx,
                    "session_index": sess_idx,
                    "current_session": cur_name,
                    "current_session_type": cur_type,
                }

                # Regra A (Proteção Física Prioritária): Em alerta vermelho/amarelo, substitui Físico Pesado (304) ou Condição Física (303)
                if cur_type == SESSION_HEAVY_FITNESS_ID and (injury_crisis or injury_caution):
                    collective_changes.append({
                        **base_meta,
                        "recommended_session": SESSION_RECOVERY[1],
                        "recommended_session_type": SESSION_RECOVERY[0],
                        "priority": "Crítica" if injury_crisis else "Alta",
                        "reason": f"Proteção contra lesões ({high_risk_starters} titulares / {high_risk_count} atletas em risco). Trocar '{cur_name}' por Recuperação previne estiramentos."
                    })
                    heavy_replaced_wk += 1
                    recovery_added_wk += 1
                    continue

                if cur_type == SESSION_FITNESS_ID and injury_crisis:
                    collective_changes.append({
                        **base_meta,
                        "recommended_session": SESSION_RECOVERY[1],
                        "recommended_session_type": SESSION_RECOVERY[0],
                        "priority": "Alta",
                        "reason": f"Alerta físico elevado ({high_risk_count} atletas sobrecarregados). Reduzir carga física por Recuperação."
                    })
                    recovery_added_wk += 1
                    continue

                # Regra A2: Se ainda falta Recuperação mínima na semana em crise de fadiga, converte 1 sessão genérica (200..203)
                if recovery_added_wk < recovery_slots_needed and cur_type in (200, 201, 202, 203):
                    collective_changes.append({
                        **base_meta,
                        "recommended_session": SESSION_RECOVERY[1],
                        "recommended_session_type": SESSION_RECOVERY[0],
                        "priority": "Alta",
                        "reason": f"Prevenção de lesões: semana sem sessões de Recuperação suficientes com {high_risk_count} atletas em risco elevado."
                    })
                    recovery_added_wk += 1
                    continue

                # Regra B: Só adiciona sessões táticas se a semana ainda precisa atingir a meta de 4 sessões prioritárias!
                if tactical_added_wk < tactical_slots_needed:
                    cur_area = area_by_stype.get(cur_type)
                    is_generic_dev = cur_type in (200, 201, 202, 203)
                    is_already_high = cur_area is not None and cur_area["overall"] >= 64

                    if (is_already_high or is_generic_dev) and priority_areas:
                        target = priority_areas[priority_cursor % len(priority_areas)]
                        if target["session_type"] != cur_type:
                            priority_cursor += 1
                            tactical_added_wk += 1
                            collective_changes.append({
                                **base_meta,
                                "recommended_session": target["session_name"],
                                "recommended_session_type": target["session_type"],
                                "priority": "Crítica" if target["overall"] < 50 else "Média",
                                "reason": f"Elevar Eficácia Tática: {target['label']} está em {target['overall']}% (treino: {target['training_contribution']}%)."
                            })
                            continue

                # Regra C: Se Adesão (PlayerBuyIn) < 55%, incluir 1 sessão de Coesão da equipa no mês (apenas se ainda não houver 400 na semana)
                has_bonding_already = any(
                    s.get("session_type") == 400
                    for d in wk.get("days", [])
                    for s in d.get("sessions", [])
                )
                if buy_in < 55 and cur_type == 200 and not team_bonding_added and not has_bonding_already:
                    collective_changes.append({
                        **base_meta,
                        "recommended_session": SESSION_TEAM_BONDING[1],
                        "recommended_session_type": SESSION_TEAM_BONDING[0],
                        "priority": "Média",
                        "reason": f"Adesão do elenco (Buy-In) está em {buy_in}%. Adicionar Coesão da equipa melhora entrosamento."
                    })
                    team_bonding_added = True

    # 2. PLANO INDIVIDUAL (Ignora jogadores em Férias/Lesionados; adapta limiar de gargalo ao nível REAL do clube!)
    starter_attr_avgs = [
        sum((x.get("attributes") or {}).values()) / len(x.get("attributes") or {})
        for x in squad if x.get("is_starter") and x.get("attributes")
    ]
    club_avg_attr = (sum(starter_attr_avgs) / len(starter_attr_avgs)) if starter_attr_avgs else 13.5
    # Em clubes grandes (avg ~14.5) mantém 11/12/13; em clubes pequenos (avg ~9.0) adapta p/ ~7/8/9!
    tier_shift = min(0.0, club_avg_attr - 13.5)
    adaptive_focus_max = max(6, int(round(cfg["focus_bottleneck_max"] + tier_shift)))
    adaptive_severe_max = max(5, int(round(10 + tier_shift)))

    individual_changes = []
    for p, a in zip(squad, analyzed_squad):
        if not p.get("is_available", True) or p.get("is_on_holiday") or p.get("is_injured"):
            continue
        ct = p.get("current_training") or {}
        pt_ref = ct.get("player_training_ref")
        cur_ip_role = ct.get("ip_role", "—")
        cur_focus = ct.get("additional_focus", "Nenhum")
        cur_focus_id = ct.get("additional_focus_id")
        cur_int = ct.get("intensity", "—")
        cur_int_id = ct.get("intensity_id")
        picked_role = p.get("tactical_role", "")
        nat_pos = (p.get("natural_position") or p.get("position") or "").upper()
        is_gk = "GR" in nat_pos or "GK" in nat_pos
        p_age = p.get("age") or 25

        actions = []

        # A) Desalinhamento entre a Função REAL na prancheta e a Função em Treino Individual
        if p.get("is_starter") and picked_role and cur_ip_role and cur_ip_role != "—":
            if picked_role.lower() != cur_ip_role.lower():
                actions.append({
                    "kind": "role",
                    "label": "Alinhar Função Tática",
                    "current": cur_ip_role,
                    "recommended": picked_role,
                    "target_position_mask": p.get("ip_position_mask"),
                    "priority": "Crítica" if (p.get("te_understanding") or 60) < 55 else "Alta",
                    "reason": f"Titular escalado como '{picked_role}' (Entendimento: {p.get('te_understanding') or '—'}%), mas treinando '{cur_ip_role}'."
                })

        # B) Escudo Inteligente de Intensidade / Descanso:
        # Reduções de carga por fadiga/risco SÓ são sugeridas em DIAS DE JOGO (evita falsos positivos no pós-jogo!).
        if is_matchday and p.get("injury_risk") == "Elevado" and (p.get("condition", 95) < 82 or p.get("fatigue", 0) >= 52):
            if cur_int_id not in (9, 10, 11):
                actions.append({
                    "kind": "intensity",
                    "label": "Descanso de 1 Dia (Dia de Jogo)",
                    "current": cur_int,
                    "recommended": "Sem campo/ginásio (1 Dia)",
                    "recommended_id": 10,
                    "priority": "Crítica",
                    "reason": f"Dia de jogo com risco Elevado + condição baixa ({p.get('condition')}%) / fadiga ({p.get('fatigue')}%). Dar 1 dia de folga evita lesão muscular."
                })
        elif is_matchday and p.get("injury_risk") == "Elevado" and cur_int_id in (-1, 1, 2, None) and "meia" not in cur_int.lower() and "sem" not in cur_int.lower():
            actions.append({
                "kind": "intensity",
                "label": "Reduzir Intensidade (Dia de Jogo)",
                "current": cur_int,
                "recommended": "Meia Intensidade",
                "recommended_id": 0,
                "priority": "Alta",
                "reason": f"Dia de jogo com risco de lesão Elevado ({p.get('injury_reason') or 'carga acumulada'}). Reduzir de '{cur_int}' para Meia Intensidade."
            })
        elif (not is_post_match_recovery) and cfg["allow_double_intensity"] and (not injury_crisis) and p_age <= cfg["double_max_age"] and p.get("injury_risk") == "Baixo" and p.get("condition", 0) >= 95 and (p.get("fatigue_raw") or 0) <= 0 and cur_int_id == 1:
            actions.append({
                "kind": "intensity",
                "label": "Acelerar Evolução (Dupla Intensidade)",
                "current": cur_int,
                "recommended": "Dupla Intensidade",
                "recommended_id": 2,
                "priority": "Média",
                "reason": f"Condição {p.get('condition')}%, risco Baixo e idade ({p_age}a) favorável. Pode treinar em Dupla Intensidade com segurança."
            })

        # C) Ajuste CIRÚRGICO de Foco Adicional (Anti-Churn: só sugere quando gargalo é real e respeita cooldown mensal!)
        bn_attr = a.get("bottleneck_attribute")
        bn_val = a.get("bottleneck_current_value")
        focus_table = BOTTLENECK_TO_FM_FOCUS_GK if is_gk else BOTTLENECK_TO_FM_FOCUS_OUTFIELD
        default_focus = (29, "GR Defesa de remates", "Melhora Reflexos e Posicionamento do guarda-redes") if is_gk else (23, "Passe", "Melhora Passe e Técnica")
        fm_focus_id, fm_focus_name, focus_desc = focus_table.get(bn_attr, default_focus)

        has_active_focus = (cur_focus_id is not None and cur_focus_id != -1) or (
            cur_focus_id is None and cur_focus and cur_focus.lower() not in ("nenhum", "none", "---", "—", "")
        )
        focus_locked = is_player_focus_locked(club, p["name"], cooldown_days=cfg["focus_cooldown_days"])

        if is_matchday and p.get("injury_risk") in ("Elevado", "Lesionado"):
            if has_active_focus:
                actions.append({
                    "kind": "focus",
                    "label": "Pausar Foco Adicional (Dia de Jogo)",
                    "current": cur_focus,
                    "recommended": "Nenhum (---)",
                    "recommended_id": -1,
                    "priority": "Alta",
                    "reason": f"Dia de jogo com risco de lesão {p.get('injury_risk')}: pausar foco '{cur_focus}' temporariamente para proteger o atleta."
                })
        elif (not focus_locked) and (cur_focus_id != fm_focus_id and cur_focus.lower() != fm_focus_name.lower()):
            # Só mexe no foco se o gargalo for realmente relevante:
            # - Sem foco ativo: sugere se gargalo <= limite do perfil (ex: <= 12)
            # - Já tem foco ativo: SÓ troca se o gargalo for severo (<= 10), evitando trocar foco toda semana!
            bn_num = bn_val if isinstance(bn_val, (int, float)) else (adaptive_focus_max + 1)
            should_suggest_focus = (not has_active_focus and bn_num <= adaptive_focus_max) or (has_active_focus and bn_num <= adaptive_severe_max)
            if should_suggest_focus:
                actions.append({
                    "kind": "focus",
                    "label": "Otimizar Foco Adicional",
                    "current": "Nenhum" if cur_focus in ("---", "") else cur_focus,
                    "recommended": fm_focus_name,
                    "recommended_id": fm_focus_id,
                    "priority": "Alta" if (p.get("is_starter") and bn_num <= (adaptive_focus_max - 1)) else "Média",
                    "reason": f"Gargalo real para '{picked_role}': {bn_attr} ({bn_num}/20). {focus_desc}."
                })

        if actions:
            individual_changes.append({
                "player_id": p["id"],
                "player_name": p["name"],
                "player_ref": p["ref_handle"],
                "player_training_ref": pt_ref,
                "human_controlled": ct.get("human_controlled", True),
                "is_starter": p["is_starter"],
                "starter_slot": p["starter_slot"],
                "picked_role": picked_role,
                "te_overall": p.get("te_overall"),
                "te_understanding": p.get("te_understanding"),
                "injury_risk": p.get("injury_risk"),
                "actions": actions
            })

    return {
        "horizon": horizon,
        "profile": profile,
        "profile_label": cfg["label"],
        "weeks_covered": len(target_weeks),
        "match_context": match_ctx,
        "fatigue_shield_active": is_matchday,
        "summary": {
            "tactical_effectiveness_overall": te.get("overall", 0),
            "weakest_area": areas[0] if areas else None,
            "collective_changes_count": len(collective_changes),
            "individual_players_to_adjust": len(individual_changes),
            "starters_role_mismatches": sum(1 for ic in individual_changes if any(ac["kind"] == "role" for ac in ic["actions"])),
        },
        "collective_changes": collective_changes,
        "individual_changes": individual_changes
    }
