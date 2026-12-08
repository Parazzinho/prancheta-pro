"""
FM27 Assistant - In-Game Training Applier (v1.3.1+ BepInEx Bridge)
Envia comandos nativos 100% validados de alteração de Treino Individual e Treino Coletivo
diretamente para o motor do FM27 via GameInteropSubsystem.SendEvent + DynamicReference.

Operações validadas ao vivo no FM27:
  1. Treino Coletivo (transação de 4 etapas no Calendar):
     EventFmxBeginTrainingWeekEditFromCard -> EventFmxSelectTrainingSession ->
     EventFmxConfirmTrainingSessionFromCard -> EventFmxCommitTrainingWeekFromCard
  2. Intensidade Individual:
     EventFmxPlayerTrainingIntensityLevelChanged com RowData da IndividualTrainingIntensityList
  3. Foco Adicional Individual:
     EventFmxPlayerTrainingFocusChanged clonando AdditionalFocus + IndividualTrainingTypeRow = RowData
  4. Posição / Função (Com Posse) Individual:
     EventFmxPlayerTrainingPositionChanged clonando TrainingPosition + NewPositionAndRoleRow = ChildItem
  5. Função (Sem Posse / OOP) Individual:
     EventFmxPlayerOOPTrainingRoleChanged clonando OOPTraining + IndividualOOPTrainingRoleRow = ChildItem
"""

import urllib.request
import urllib.parse
import json
import time

BRIDGE_BASE = "http://127.0.0.1:3828"
DAY_KEYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def _get(path, timeout=10):
    with urllib.request.urlopen(BRIDGE_BASE + path, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _post(path, payload, timeout=12):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(BRIDGE_BASE + path, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _check_v131():
    h = _get("/health", timeout=2)
    ver = h.get("version", "1.0.0")
    parts = [int(x) for x in ver.split(".") if x.isdigit()]
    return (parts >= [1, 3, 1]), ver


def _entry_val(entries, name):
    for e in entries:
        if e.get("name") == name:
            return e.get("value")
    return None


def _norm(s):
    return (s or "").strip().lower()


def apply_individual_change(player_training_ref, team_training_ref, mgr_ref, team_ref, action):
    """
    Aplica uma ação individual (intensity, focus, role ou oop_role) diretamente dentro do FM27
    e verifica imediatamente se o jogo aceitou e persistiu a alteração.
    """
    ok_ver, ver = _check_v131()
    if not ok_ver:
        return {
            "ok": False,
            "needs_restart": True,
            "error": f"Plugin ativo está na v{ver}. Reinicie o FM27 uma vez para carregar a v1.3.1+ com suporte completo a escrita."
        }

    if not player_training_ref:
        return {"ok": False, "error": "player_training_ref ausente"}

    kind = action.get("kind")

    # Verifica se o treinador humano controla o treino individual deste jogador
    hc_res = _get(f"/query?ref={player_training_ref}&path=AdditionalFocus.HumanControlled&ctx=Judge={mgr_ref}&timeout=1500")
    if hc_res.get("ok") and hc_res.get("value") is False:
        return {
            "ok": False,
            "applied": False,
            "needs_manual_control": True,
            "error": "O Treinador Adjunto controla os treinos individuais no FM27. Assuma o controlo em Equipa Técnica → Responsabilidades → Treinos (ou altere uma vez no ecrã de Treino Individual) para liberar alterações automáticas."
        }

    # ------------------------------------------------------------------
    # 1. INTENSIDADE INDIVIDUAL (Automático=-1, Meia=0, Normal=1, Dupla=2)
    # ------------------------------------------------------------------
    if kind == "intensity":
        target_id = action.get("recommended_id")
        if target_id is None:
            return {"ok": False, "error": "recommended_id ausente para intensity"}
        target_id = int(target_id)

        ilist_res = _get(f"/query?ref={player_training_ref}&path=IndividualTrainingIntensityList&ctx=Judge={mgr_ref},team={team_ref}&timeout=1500")
        items = (ilist_res.get("value") or {}).get("items", []) if isinstance(ilist_res.get("value"), dict) else []

        matched_row_ref = None
        for it in items:
            if not (isinstance(it, dict) and "__ref" in it):
                continue
            rec = _get(f"/record?ref={it['__ref']}")
            row_obj = _entry_val(rec.get("entries", []), "RowData")
            if isinstance(row_obj, dict) and "__ref" in row_obj:
                rrec = _get(f"/record?ref={row_obj['__ref']}")
                pv = _entry_val(rrec.get("entries", []), "PropertyValue")
                if pv == target_id:
                    matched_row_ref = row_obj["__ref"]
                    break
            # Verifica também ChildList (ex: 1 Dia=10, 2 Dias=11)
            ch_list = _entry_val(rec.get("entries", []), "ChildList")
            if isinstance(ch_list, dict):
                for ch in ch_list.get("items", []):
                    if not (isinstance(ch, dict) and "__ref" in ch):
                        continue
                    crec = _get(f"/record?ref={ch['__ref']}")
                    crow = _entry_val(crec.get("entries", []), "RowData")
                    if isinstance(crow, dict) and "__ref" in crow:
                        crrec = _get(f"/record?ref={crow['__ref']}")
                        pv = _entry_val(crrec.get("entries", []), "PropertyValue")
                        if pv == target_id:
                            matched_row_ref = crow["__ref"]
                            break
            if matched_row_ref:
                break

        if not matched_row_ref:
            return {"ok": False, "applied": False, "error": f"Intensidade ID {target_id} não encontrada na lista do jogador."}

        res = _post("/event", {
            "eventName": "EventFmxPlayerTrainingIntensityLevelChanged",
            "targetRef": player_training_ref,
            "dataType": "ref",
            "dataValue": matched_row_ref
        })
        time.sleep(0.3)
        verify_pv = _get(f"/query?ref={player_training_ref}&path=TrainingIntensityOrRest.IndividualTrainingIntensity&ctx=team={team_ref}&timeout=1200").get("value")
        verify_dv = _get(f"/query?ref={player_training_ref}&path=TrainingIntensityOrRest.IndividualTrainingIntensityRow.DisplayValue&ctx=team={team_ref}&timeout=1200").get("value")
        applied = (verify_pv == target_id)
        return {
            "ok": applied,
            "applied": applied,
            "verified_value": verify_dv,
            "verified_id": verify_pv,
            "expected_id": target_id,
            "event_result": res
        }

    # ------------------------------------------------------------------
    # 2. FOCO ADICIONAL INDIVIDUAL (IDs oficiais -1, 5..32)
    # ------------------------------------------------------------------
    if kind == "focus":
        target_id = action.get("recommended_id")
        target_name = _norm(action.get("recommended"))

        af_obj = _get(f"/query?ref={player_training_ref}&path=AdditionalFocus&ctx=Judge={mgr_ref}&timeout=1500").get("value")
        af_ref = af_obj.get("__ref") if isinstance(af_obj, dict) else None
        if not af_ref:
            return {"ok": False, "applied": False, "error": "AdditionalFocus não encontrado no jogador."}

        afl_res = _get(f"/query?ref={player_training_ref}&path=IndividualTrainingAdditionalFocusList&ctx=Judge={mgr_ref},team={team_ref}&timeout=1500")
        items = (afl_res.get("value") or {}).get("items", []) if isinstance(afl_res.get("value"), dict) else []

        matched_row_ref = None
        matched_pv = None
        fallback_row_ref = None
        fallback_pv = None

        for it in items:
            if not (isinstance(it, dict) and "__ref" in it):
                continue
            rec = _get(f"/record?ref={it['__ref']}")
            row_obj = _entry_val(rec.get("entries", []), "RowData")
            if not (isinstance(row_obj, dict) and "__ref" in row_obj):
                continue
            rrec = _get(f"/record?ref={row_obj['__ref']}")
            pv = _entry_val(rrec.get("entries", []), "PropertyValue")
            dv = _norm(_entry_val(rrec.get("entries", []), "DisplayValue"))

            if target_id is not None and pv == int(target_id):
                matched_row_ref = row_obj["__ref"]
                matched_pv = pv
                break
            if target_name and fallback_row_ref is None:
                if target_name in ("nenhum", "none", "---", "nenhum (---)") and pv == -1:
                    fallback_row_ref = row_obj["__ref"]
                    fallback_pv = pv
                elif dv and (target_name == dv or target_name in dv or dv in target_name):
                    fallback_row_ref = row_obj["__ref"]
                    fallback_pv = pv

        use_ref = matched_row_ref or fallback_row_ref
        use_pv = matched_pv if matched_row_ref else fallback_pv
        if not use_ref:
            return {"ok": False, "applied": False, "error": f"Foco '{action.get('recommended')}' (id={target_id}) não disponível para este jogador."}

        res = _post("/event", {
            "eventName": "EventFmxPlayerTrainingFocusChanged",
            "targetRef": player_training_ref,
            "baseRecordRef": af_ref,
            "recordFields": [
                {"propName": "IndividualTrainingTypeRow", "type": "ref", "value": use_ref}
            ]
        })
        time.sleep(0.3)
        verify_pv = _get(f"/query?ref={player_training_ref}&path=AdditionalFocus.IndividualTrainingTypeRow.PropertyValue&ctx=Judge={mgr_ref}&timeout=1200").get("value")
        verify_dv = _get(f"/query?ref={player_training_ref}&path=AdditionalFocus.IndividualTrainingTypeRow.DisplayValue&ctx=Judge={mgr_ref}&timeout=1200").get("value")
        applied = (verify_pv == use_pv)
        return {
            "ok": applied,
            "applied": applied,
            "verified_value": verify_dv,
            "verified_id": verify_pv,
            "expected_id": use_pv,
            "event_result": res
        }

    # ------------------------------------------------------------------
    # 3. POSIÇÃO / FUNÇÃO COM POSSE INDIVIDUAL
    # ------------------------------------------------------------------
    if kind == "role":
        target_role = _norm(action.get("recommended"))
        target_pos_mask = action.get("target_position_mask")

        tp_obj = _get(f"/query?ref={player_training_ref}&path=TrainingPosition&timeout=1500").get("value")
        tp_ref = tp_obj.get("__ref") if isinstance(tp_obj, dict) else None
        if not tp_ref:
            return {"ok": False, "applied": False, "error": "TrainingPosition não encontrado no jogador."}

        plist_res = _get(f"/query?ref={player_training_ref}&path=IndividualTrainingPositionList&timeout=1500")
        items = (plist_res.get("value") or {}).get("items", []) if isinstance(plist_res.get("value"), dict) else []

        exact_match = None   # (child_ref, pos, role_id, dv)
        name_match = None
        partial_match = None

        for pos_item in items:
            if not (isinstance(pos_item, dict) and "__ref" in pos_item):
                continue
            prec = _get(f"/record?ref={pos_item['__ref']}")
            ch_obj = _entry_val(prec.get("entries", []), "ChildList")
            children = ch_obj.get("items", []) if isinstance(ch_obj, dict) else []
            for ch in children:
                if not (isinstance(ch, dict) and "__ref" in ch):
                    continue
                crec = _get(f"/record?ref={ch['__ref']}")
                cdv = _norm(_entry_val(crec.get("entries", []), "DisplayValue"))
                cpv_obj = _entry_val(crec.get("entries", []), "PropertyValue")
                c_pos = None
                c_role = None
                if isinstance(cpv_obj, dict) and "__ref" in cpv_obj:
                    pvrec = _get(f"/record?ref={cpv_obj['__ref']}")
                    c_pos = _entry_val(pvrec.get("entries", []), "Position")
                    c_role = _entry_val(pvrec.get("entries", []), "PropertyValue")

                if cdv == target_role:
                    if target_pos_mask is not None and c_pos == int(target_pos_mask):
                        exact_match = (ch["__ref"], c_pos, c_role, cdv)
                        break
                    if name_match is None:
                        name_match = (ch["__ref"], c_pos, c_role, cdv)
                elif target_role and cdv and (target_role in cdv or cdv in target_role):
                    if partial_match is None:
                        partial_match = (ch["__ref"], c_pos, c_role, cdv)
            if exact_match:
                break

        chosen = exact_match or name_match or partial_match
        if not chosen:
            return {"ok": False, "applied": False, "error": f"Função '{action.get('recommended')}' não encontrada nas posições treináveis do jogador."}

        ch_ref, c_pos, c_role, cdv = chosen
        res = _post("/event", {
            "eventName": "EventFmxPlayerTrainingPositionChanged",
            "targetRef": player_training_ref,
            "baseRecordRef": tp_ref,
            "recordFields": [
                {"propName": "NewPositionAndRoleRow", "type": "ref", "value": ch_ref}
            ]
        })
        time.sleep(0.3)
        verify_role = _get(f"/query?ref={player_training_ref}&path=TrainingPosition.NewRole&timeout=1200").get("value")
        verify_dv = _get(f"/query?ref={player_training_ref}&path=TrainingPosition.NewPositionAndRole.DisplayValue&timeout=1200").get("value")
        applied = (verify_role == c_role) or (_norm(verify_dv) == cdv)
        return {
            "ok": applied,
            "applied": applied,
            "verified_value": verify_dv,
            "verified_role_id": verify_role,
            "expected_role_id": c_role,
            "event_result": res
        }

    # ------------------------------------------------------------------
    # 4. FUNÇÃO SEM POSSE (OOP) INDIVIDUAL
    # ------------------------------------------------------------------
    if kind == "oop_role":
        target_role = _norm(action.get("recommended"))
        oop_obj = _get(f"/query?ref={player_training_ref}&path=OOPTraining&ctx=Judge={mgr_ref}&timeout=1500").get("value")
        oop_ref = oop_obj.get("__ref") if isinstance(oop_obj, dict) else None
        if not oop_ref:
            return {"ok": False, "applied": False, "error": "OOPTraining não encontrado no jogador."}

        olist_res = _get(f"/query?ref={player_training_ref}&path=OOPTraining.PossibleIndividualOOPTrainingRoles&ctx=Judge={mgr_ref}&timeout=1500")
        items = (olist_res.get("value") or {}).get("items", []) if isinstance(olist_res.get("value"), dict) else []

        chosen = None
        for grp in items:
            if not (isinstance(grp, dict) and "__ref" in grp):
                continue
            grec = _get(f"/record?ref={grp['__ref']}")
            ch_obj = _entry_val(grec.get("entries", []), "ChildList")
            children = ch_obj.get("items", []) if isinstance(ch_obj, dict) else []
            for ch in children:
                if not (isinstance(ch, dict) and "__ref" in ch):
                    continue
                crec = _get(f"/record?ref={ch['__ref']}")
                cdv = _norm(_entry_val(crec.get("entries", []), "DisplayValue"))
                cpv = _entry_val(crec.get("entries", []), "PropertyValue")
                if cdv == target_role or (target_role and (target_role in cdv or cdv in target_role)):
                    chosen = (ch["__ref"], cpv, cdv)
                    break
            if chosen:
                break

        if not chosen:
            return {"ok": False, "applied": False, "error": f"Função OOP '{action.get('recommended')}' não encontrada."}

        ch_ref, cpv, cdv = chosen
        res = _post("/event", {
            "eventName": "EventFmxPlayerOOPTrainingRoleChanged",
            "targetRef": player_training_ref,
            "baseRecordRef": oop_ref,
            "recordFields": [
                {"propName": "IndividualOOPTrainingRoleRow", "type": "ref", "value": ch_ref}
            ]
        })
        time.sleep(0.3)
        verify_pv = _get(f"/query?ref={player_training_ref}&path=OOPTraining.IndividualOOPTrainingRoleRow.PropertyValue&ctx=Judge={mgr_ref}&timeout=1200").get("value")
        verify_dv = _get(f"/query?ref={player_training_ref}&path=OOPTraining.IndividualOOPTrainingRoleRow.DisplayValue&ctx=Judge={mgr_ref}&timeout=1200").get("value")
        applied = (verify_pv == cpv)
        return {
            "ok": applied,
            "applied": applied,
            "verified_value": verify_dv,
            "verified_id": verify_pv,
            "event_result": res
        }

    return {"ok": False, "error": f"Tipo de ação desconhecido: {kind}"}


def _resolve_day_and_slot(calendar_ref, change):
    """
    Obtém sempre o day_ref atualizado, o tvHandle da Data (FM.GamePlugin.GameDate)
    e o SessionType atual direto do calendário vivo do FM27 (suporta qualquer semana do mês via date:YYYY-MM-DD).
    """
    day_idx = int(change.get("day_index", 0))
    sess_idx = int(change.get("session_index", 0))
    day_key = change.get("day_key") or DAY_KEYS[day_idx % 7]
    is_next_week = bool(change.get("is_next_week", False))
    target_date_iso = (change.get("date_iso") or change.get("week_start_iso") or "")[:10]

    wk_res = None
    if target_date_iso and len(target_date_iso) == 10:
        # Usa ctx Date=date:YYYY-MM-DD (Plugin v1.3.2+) para abrir exatamente a semana alvo no mês!
        wk_q = _get(f"/query?ref={calendar_ref}&path=TrainingScheduleWeek&ctx=Date=date:{target_date_iso}&timeout=1800")
        if wk_q.get("ok") and isinstance(wk_q.get("value"), dict) and "__ref" in wk_q["value"]:
            wk_res = wk_q

    if wk_res is None:
        gd = _get("/query?path=game.CurrentGameDate&cacheTv=1")
        date_tv_today = gd.get("tvHandle")
        if is_next_week:
            m_idx = _get(f"/query?ref={calendar_ref}&path=TodayMonthIndex").get("value", 0)
            wk_res = _get(f"/query?ref={calendar_ref}&path=NextTrainingScheduleWeek&ctx=Date={date_tv_today},MonthIndex={m_idx}&timeout=1500")
        else:
            wk_res = _get(f"/query?ref={calendar_ref}&path=TrainingScheduleWeek&ctx=Date={date_tv_today}&timeout=1500")

    wk_ref = (wk_res.get("value") or {}).get("__ref") if isinstance(wk_res.get("value"), dict) else None
    if not wk_ref:
        return None, None, None, None, "Semana de treino não encontrada no calendário"

    day_res = _get(f"/query?ref={wk_ref}&path={day_key}&timeout=1500")
    day_ref = (day_res.get("value") or {}).get("__ref") if isinstance(day_res.get("value"), dict) else None
    if not day_ref:
        return None, None, None, None, f"Dia '{day_key}' não encontrado na semana"

    day_date_res = _get(f"/query?ref={day_ref}&path=Date&cacheTv=1&timeout=1500")
    day_date_tv = day_date_res.get("tvHandle")

    evs_res = _get(f"/query?ref={day_ref}&path=Events&timeout=1500")
    evs = (evs_res.get("value") or {}).get("items", []) if isinstance(evs_res.get("value"), dict) else []
    if sess_idx >= len(evs):
        return day_ref, day_date_tv, None, None, f"Slot {sess_idx} não encontrado nos eventos de {day_key}"

    ev_rec = _get(f"/record?ref={evs[sess_idx]['__ref']}")
    entries = ev_rec.get("entries", [])
    cur_st = _entry_val(entries, "SessionType")
    cur_sn = _entry_val(entries, "SessionName")
    can_edit = _entry_val(entries, "CanEdit")
    if can_edit is False:
        return day_ref, day_date_tv, cur_st, cur_sn, f"Sessão {day_key} slot {sess_idx} não é editável no jogo"

    return day_ref, day_date_tv, cur_st, cur_sn, None


def apply_collective_change(calendar_ref, team_training_ref, change):
    """
    Altera uma sessão específica (Day, SessionIndex -> Recommended SessionType)
    no calendário semanal de treino coletivo do FM27 usando a transação nativa de 4 etapas
    e verifica imediatamente se a alteração foi persistida no jogo.
    """
    ok_ver, ver = _check_v131()
    if not ok_ver:
        return {
            "ok": False,
            "needs_restart": True,
            "error": f"Plugin ativo está na v{ver}. Reinicie o FM27 uma vez para carregar a v1.3.1+."
        }

    if not calendar_ref:
        return {"ok": False, "applied": False, "error": "calendar_ref ausente"}

    sess_idx = int(change["session_index"])
    new_type = int(change["recommended_session_type"])

    day_ref, day_date_tv, cur_type, cur_name, err = _resolve_day_and_slot(calendar_ref, change)
    if err:
        return {"ok": False, "applied": False, "error": err}
    if not day_date_tv:
        return {"ok": False, "applied": False, "error": "Não foi possível obter GameDate (tvHandle) do dia."}

    if cur_type == new_type:
        return {
            "ok": True,
            "applied": True,
            "already_set": True,
            "day": change.get("day"),
            "session_index": sess_idx,
            "verified_session": cur_name,
            "verified_session_type": cur_type
        }

    # Transação nativa de 4 etapas do FM27 (com pacing para o motor C++ processar cada fase)
    _post("/event", {
        "eventName": "EventFmxBeginTrainingWeekEditFromCard",
        "targetRef": calendar_ref,
        "dataType": "record",
        "recordFields": [
            {"propName": "Date", "type": "tv", "value": day_date_tv},
            {"propName": "SessionIndex", "type": "int", "value": str(sess_idx)},
            {"propName": "SessionType", "type": "int", "value": str(cur_type)},
        ]
    })
    time.sleep(0.2)

    _post("/event", {
        "eventName": "EventFmxSelectTrainingSession",
        "targetRef": calendar_ref,
        "dataType": "record",
        "recordFields": [
            {"propName": "Date", "type": "tv", "value": day_date_tv},
            {"propName": "SessionIndex", "type": "int", "value": str(sess_idx)},
            {"propName": "SessionType", "type": "int", "value": str(cur_type)},
        ]
    })
    time.sleep(0.2)

    _post("/event", {
        "eventName": "EventFmxConfirmTrainingSessionFromCard",
        "targetRef": calendar_ref,
        "dataType": "record",
        "recordFields": [
            {"propName": "SessionType", "type": "int", "value": str(new_type)},
        ]
    })
    time.sleep(0.2)

    _post("/event", {
        "eventName": "EventFmxCommitTrainingWeekFromCard",
        "targetRef": calendar_ref,
        "dataType": "null"
    })
    time.sleep(0.35)

    # Re-lê direto do FM27 para confirmar 100% que a alteração foi gravada!
    _, _, after_type, after_name, _ = _resolve_day_and_slot(calendar_ref, change)
    applied = (after_type == new_type)

    return {
        "ok": applied,
        "applied": applied,
        "day": change.get("day"),
        "date_display": change.get("date_display"),
        "session_index": sess_idx,
        "previous_session": cur_name,
        "verified_session": after_name,
        "verified_session_type": after_type,
        "expected_session_type": new_type
    }
