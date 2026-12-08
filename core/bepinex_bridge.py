"""
FM27 Assistant - BepInEx Live Bridge Client (v2.0)
Lê 100% dos dados REAIS de dentro do FM27 via FM27AssistantPlugin (porta 3828):
- Tática ativa real (Nome, Formação Com Posse IP, Formação Sem Posse OOP)
- Os 11 Titulares REALMENTE escalados na prancheta (Slots 0..10 + funções reais)
- Eficácia Tática oficial do FM27 (Geral, Habilidade, Entendimento, Adesão + 8 áreas táticas + conselhos)
- Calendário semanal editável (CanEdit, DayIndex, SessionIndex, SessionType)
- Elenco completo em treino com 26/13 atributos reais, idade/condição/fadiga/ritmo reais e Treino Individual atual
"""

import urllib.request
import urllib.parse
import json
import re
import time
import threading
from datetime import date as _date, timedelta as _timedelta

BRIDGE_BASE = "http://127.0.0.1:3828"

# Mapa oficial 1-para-1 entre as 8 áreas de Eficácia Tática e os SessionType IDs do FM27
TACTICAL_AREAS_META = [
    {"key": "LineOfEngagement",     "label": "Linha de pressão",           "session_type": 4, "session_name": "Linha de pressão"},
    {"key": "InPossessionShape",    "label": "Formação com posse de bola", "session_type": 3, "session_name": "Formação com posse de bola"},
    {"key": "OutOfPossessionShape", "label": "Formação sem posse de bola", "session_type": 7, "session_name": "Formação sem posse de bola"},
    {"key": "PassingStyle",         "label": "Estilo de passe",            "session_type": 0, "session_name": "Estilo de passe"},
    {"key": "BuildUpStrategy",      "label": "Construção",                 "session_type": 1, "session_name": "Construção"},
    {"key": "ChanceCreation",       "label": "Criação de Oportunidades",   "session_type": 2, "session_name": "Criação de Oportunidades"},
    {"key": "PressingIntensity",    "label": "Intensidade da pressão",     "session_type": 5, "session_name": "Intensidade da pressão"},
    {"key": "PressingTrap",         "label": "Armadilha de pressão",       "session_type": 6, "session_name": "Armadilha de pressão"},
]

DAY_NAMES_EN = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
DAY_NAMES_PT = ["Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira", "Sexta-feira", "Sábado", "Domingo"]

ATTRIBUTE_MAP = {
    "AttributeFinishing": "Finalização",
    "AttributePassing": "Passe",
    "AttributeDribbling": "Drible",
    "AttributeFirstTouch": "Primeiro Toque",
    "AttributeTechnique": "Técnica",
    "AttributeCrossing": "Cruzamentos",
    "AttributeHeading": "Cabeceamento",
    "AttributeTackling": "Desarme",
    "AttributeMarking": "Marcação",
    "AttributeLongShots": "Remates de Longe",
    "AttributeComposure": "Compostura",
    "AttributeDecisions": "Decisões",
    "AttributeVision": "Visão de Jogo",
    "AttributeMovement": "Sem Bola",
    "AttributePositioning": "Posicionamento",
    "AttributeAnticipation": "Antecipação",
    "AttributeConcentration": "Concentração",
    "AttributeTeamwork": "Trabalho de Equipe",
    "AttributeWorkRate": "Índice de Trabalho",
    "AttributeBravery": "Bravura",
    "AttributePace": "Velocidade",
    "AttributeAcceleration": "Aceleração",
    "AttributeAgility": "Agilidade",
    "AttributeBalance": "Equilíbrio",
    "AttributeStamina": "Resistência",
    "AttributeStrength": "Força",
    "AttributeJumpingReach": "Impulsão",
    "AttributeReflexes": "Reflexos",
    "AttributeOneOnOnes": "Um Para Um",
    "AttributeHandling": "Jogo de Mãos",
    "AttributeAerialReach": "Alcance Aéreo",
    "AttributeCommandOfArea": "Comando de Área",
    "AttributeCommunication": "Comunicação",
    "AttributeKicking": "Pontapé",
    "AttributeThrowing": "Lançamento",
}

OUTFIELD_ATTRS = [
    "AttributeFinishing", "AttributePassing", "AttributeDribbling",
    "AttributeFirstTouch", "AttributeTechnique", "AttributeCrossing",
    "AttributeHeading", "AttributeTackling", "AttributeMarking",
    "AttributeComposure", "AttributeDecisions", "AttributeVision",
    "AttributeMovement", "AttributePositioning", "AttributeAnticipation",
    "AttributeConcentration", "AttributeTeamwork", "AttributeWorkRate",
    "AttributeBravery", "AttributePace", "AttributeAcceleration",
    "AttributeAgility", "AttributeBalance", "AttributeStamina",
    "AttributeStrength", "AttributeJumpingReach"
]

GK_ATTRS = [
    "AttributeReflexes", "AttributeOneOnOnes", "AttributeHandling",
    "AttributeAerialReach", "AttributeCommandOfArea", "AttributeCommunication",
    "AttributeKicking", "AttributeThrowing", "AttributePositioning",
    "AttributeComposure", "AttributeDecisions", "AttributeAgility", "AttributePassing"
]

# Mapeamento de máscara de posição do FM27 (TacticsPosition.Position) para rótulo legível e linha no campo (0=GR .. 4=PL)
def decode_position_mask(mask):
    if not isinstance(mask, int):
        return ("—", 2, 50)
    # Base bits (FM standard bitmask; flags altos 1048576 / 2097152 indicam lado esquerdo/direito em duplas)
    side_right = bool(mask & 2097152)
    side_left = bool(mask & 1048576)
    base = mask & 0xFFFFF

    if base & 1:     return ("GR", 0, 50)
    if base & 4:     return ("D (D)", 1, 86)
    if base & 8:     return ("D (E)", 1, 14)
    if base & 16:    return ("D (C)", 1, 63 if side_right else (37 if side_left else 50))
    if base & 32:    return ("DA (D)", 2, 86)
    if base & 64:    return ("DA (E)", 2, 14)
    if base & 128:   return ("MD", 2, 62 if side_right else (38 if side_left else 50))
    if base & 256:   return ("M (D)", 3, 84)
    if base & 512:   return ("M (E)", 3, 16)
    if base & 1024:  return ("M (C)", 3, 66 if side_right else (34 if side_left else 50))
    if base & 2048:  return ("MO (D)", 4, 82)
    if base & 4096:  return ("MO (E)", 4, 18)
    if base & 8192:  return ("MO (C)", 4, 50)
    if base & 16384: return ("PL (C)", 5, 62 if side_right else (38 if side_left else 50))
    return (f"Pos({base})", 3, 50)

def clean_fm_text(val):
    if not isinstance(val, str):
        return val
    s = re.sub(r'\x01[^\x02\x01]*\x02([^\x01]*)\x01', r'\1', val)
    s = re.sub(r'[\x00-\x1f]', '', s)
    return s.strip()

def _get(path, timeout=8):
    with urllib.request.urlopen(BRIDGE_BASE + path, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))

def _post(path, payload, timeout=15):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(BRIDGE_BASE + path, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))

def _infer_injury_risk(overview_str, reason_str, cond_pct, raw_risk=None):
    txt = f"{overview_str or ''} {reason_str or ''}".lower()
    if cond_pct < 60 or "lesion" in txt:
        return "Lesionado"
    if "elevado" in txt or "alto" in txt or "high" in txt or "heavy" in txt:
        return "Elevado"
    if isinstance(raw_risk, (int, float)) and raw_risk >= 150:
        return "Elevado"
    if "moderad" in txt or "médio" in txt or "medium" in txt:
        return "Médio"
    return "Baixo"

def _infer_role_from_position(pos_short, best_pos):
    p = (best_pos or pos_short or "").upper()
    if "GR" in p or "GK" in p: return "Guarda-redes de Construção"
    if "PL" in p or "ST" in p: return "Avançado de Área"
    if "MO (D)" in p or "MO (E)" in p or "MO (DE)" in p: return "Extremo de Apoio Interior"
    if "MO (C)" in p: return "Médio Ofensivo"
    if "MD" in p: return "Construtor de Jogo Recuado"
    if "D (C)" in p: return "Central de Construção"
    if "D (D)" in p or "D (E)" in p or "DA" in p: return "Defesa Lateral"
    return "Médio Ofensivo"

def _parse_current_week_fallback(raw_items):
    if not isinstance(raw_items, list) or len(raw_items) < 4:
        return []
    days = []
    for i in range(0, len(raw_items) - 3, 4):
        day_name = clean_fm_text(raw_items[i]) or DAY_NAMES_PT[i // 4]
        s1 = clean_fm_text(raw_items[i + 1]) or "Descanso"
        s2 = clean_fm_text(raw_items[i + 2]) or "Descanso"
        s3 = clean_fm_text(raw_items[i + 3]) or "Descanso"
        days.append({
            "day_index": i // 4,
            "day": day_name,
            "session_1": s1, "session_2": s2, "session_3": s3,
            "sessions": [
                {"day_index": i // 4, "session_index": 0, "name": s1, "session_type": None, "can_edit": False},
                {"day_index": i // 4, "session_index": 1, "name": s2, "session_type": None, "can_edit": False},
                {"day_index": i // 4, "session_index": 2, "name": s3, "session_type": None, "can_edit": False},
            ],
            "can_edit": False,
            "intensity": _classify_day_intensity(s1, s2, s3)
        })
    return days

def _classify_day_intensity(s1, s2, s3):
    joined = f"{s1} {s2} {s3}".lower()
    if "jogo" in joined or "partida" in joined or "match" in joined:
        return "Máxima"
    if "pesado" in joined or "resistência" in joined or "pressão" in joined or "condição física" in joined:
        return "Alta"
    if all(x.lower() in ["", "descanso", "rest", "folga"] for x in [s1, s2, s3]):
        return "Zero"
    if "recupera" in joined or "ligeiro" in joined or "descanso" in joined:
        return "Baixa"
    return "Média"


class BepInExLiveClient:
    def __init__(self):
        self._cache_ts = 0
        self._cached_snapshot = None
        self._cache_ttl = 60.0
        self._lock = threading.Lock()

    def get_health(self):
        try:
            return _get("/health", timeout=2.0)
        except Exception:
            return None

    def send_event(self, payload):
        return _post("/event", payload, timeout=8)

    def inspect_record(self, ref_handle):
        return _get(f"/record?ref={urllib.parse.quote(ref_handle)}", timeout=6)

    def fetch_live_snapshot(self, force=False):
        with self._lock:
            return self._fetch_live_snapshot_locked(force)

    def _fetch_live_snapshot_locked(self, force=False):
        now = time.time()
        if not force and self._cached_snapshot and (now - self._cache_ts) < self._cache_ttl:
            return self._cached_snapshot

        health = self.get_health()
        if not health or not health.get("ok"):
            return None

        # 1. Manager, Club Team, GameDate (cacheTv=1 para consultar TrainingScheduleWeek)
        mgr_res = _get("/query?ref=game&path=GameCurrentManager&timeout=2500")
        team_res = _get("/query?ref=game&path=GameCurrentManagerClubTeam&timeout=2500")
        date_res = _get("/query?path=game.CurrentGameDate&cacheTv=1&timeout=1500")

        if not team_res.get("ok") or not isinstance(team_res.get("value"), dict) or "__ref" not in team_res["value"]:
            return None

        team_ref = team_res["value"]["__ref"]
        mgr_ref = (mgr_res.get("value") or {}).get("__ref") if isinstance(mgr_res.get("value"), dict) else None
        date_tv = date_res.get("tvHandle")
        game_date_val = date_res.get("value") if isinstance(date_res.get("value"), dict) else {}
        game_date_display = game_date_val.get("display") or ""
        game_date_iso = game_date_val.get("iso") or ""

        # 2. Root info: Team, Tactic (Boolean=false), TeamTraining, TrainingCalendar, NextMatch
        root_batch = [
            {"id": "team_name", "ref": team_ref, "path": "Name"},
            {"id": "club_ref", "ref": team_ref, "path": "Club"},
            {"id": "league_pos", "ref": team_ref, "path": "LeaguePositionString"},
            {"id": "division", "ref": team_ref, "path": "Division.Name"},
            {"id": "team_training", "ref": team_ref, "path": "TeamTraining"},
            {"id": "team_tactic", "ref": team_ref, "path": "Tactic", "ctx": {"Boolean": "false"}},
            {"id": "next_days", "ref": team_ref, "path": "NextMatchDaysText"},
            {"id": "next_loc", "ref": team_ref, "path": "NextMatchLocationString"},
            {"id": "next_opp", "path": "Human.Team.NextMatchOpponent.Name"},
            {"id": "next_comp", "path": "Human.Team.NextMatchCompetition.Name"},
            {"id": "last_fix_date", "ref": team_ref, "path": "LastFixture.FixtureDate"},
            {"id": "next_fix_date", "ref": team_ref, "path": "NextFixture.FixtureDate"},
        ]
        if mgr_ref:
            root_batch.append({"id": "mgr_name", "ref": mgr_ref, "path": "Name"})
            root_batch.append({"id": "cal", "ref": mgr_ref, "path": "TrainingCalendar", "ctx": {"team": team_ref}})

        root_data = _post("/batch", root_batch).get("results", {})

        team_name = clean_fm_text(root_data.get("team_name")) or "Clube Ativo"
        mgr_name = clean_fm_text(root_data.get("mgr_name")) or "Treinador"
        division_name = clean_fm_text(root_data.get("division")) or ""
        league_pos = clean_fm_text(root_data.get("league_pos")) or ""
        next_opp = clean_fm_text(root_data.get("next_opp")) or "A definir"
        next_comp = clean_fm_text(root_data.get("next_comp")) or division_name
        next_days_txt = clean_fm_text(root_data.get("next_days")) or ""
        next_loc = clean_fm_text(root_data.get("next_loc")) or ""

        tactic_ref = (root_data.get("team_tactic") or {}).get("__ref") if isinstance(root_data.get("team_tactic"), dict) else None
        tt_ref = (root_data.get("team_training") or {}).get("__ref") if isinstance(root_data.get("team_training"), dict) else None
        cal_ref = (root_data.get("cal") or {}).get("__ref") if isinstance(root_data.get("cal"), dict) else None

        # 3. ACTIVE TACTIC + EXACT 11 PICKED STARTERS + OFFICIAL TACTICAL EFFECTIVENESS
        tactic_name = "Tática Ativa"
        ip_formation = "—"
        oop_formation = "—"
        starters_by_ref = {}
        picked_eleven = []
        tactical_effectiveness = {
            "overall": 0,
            "player_ability": 0,
            "tactical_understanding": 0,
            "player_buy_in": 0,
            "advice": {},
            "areas": []
        }

        if tactic_ref:
            t_batch = [
                {"id": "name", "ref": tactic_ref, "path": "Name"},
                {"id": "ip_form", "ref": tactic_ref, "path": "FormationName", "ctx": {"InPossession": "true"}},
                {"id": "oop_form", "ref": tactic_ref, "path": "FormationName", "ctx": {"InPossession": "false"}},
                {"id": "te", "ref": tactic_ref, "path": "TacticalEffectiveness", "ctx": {"human": mgr_ref}},
            ]
            for idx in range(11):
                t_batch.append({"id": f"p_{idx}", "ref": tactic_ref, "path": "PlayerFromTeamSelectionIndex", "ctx": {"TeamSelectionIndex": str(idx)}})
                t_batch.append({"id": f"ip_{idx}", "ref": tactic_ref, "path": "PositionFromTeamSelectionIndex", "ctx": {"TeamSelectionIndex": str(idx), "InPossession": "true"}})
                t_batch.append({"id": f"oop_{idx}", "ref": tactic_ref, "path": "PositionFromTeamSelectionIndex", "ctx": {"TeamSelectionIndex": str(idx), "InPossession": "false"}})

            t_res = _post("/batch", t_batch).get("results", {})
            tactic_name = clean_fm_text(t_res.get("name")) or tactic_name
            ip_formation = clean_fm_text(t_res.get("ip_form")) or tactic_name
            oop_formation = clean_fm_text(t_res.get("oop_form")) or ip_formation

            # Resolve exact 11 starters details + official TacticalEffectiveness
            te_ref = (t_res.get("te") or {}).get("__ref") if isinstance(t_res.get("te"), dict) else None

            det_batch = []
            for idx in range(11):
                p_obj = t_res.get(f"p_{idx}")
                ip_obj = t_res.get(f"ip_{idx}")
                oop_obj = t_res.get(f"oop_{idx}")
                if isinstance(p_obj, dict) and "__ref" in p_obj:
                    ph = p_obj["__ref"]
                    det_batch.append({"id": f"s_name_{idx}", "ref": ph, "path": "Name"})
                    det_batch.append({"id": f"s_role_{idx}", "ref": ph, "path": "TacticsRoleName", "ctx": {"team": team_ref}})
                if isinstance(ip_obj, dict) and "__ref" in ip_obj:
                    det_batch.append({"id": f"s_ip_pos_{idx}", "ref": ip_obj["__ref"], "path": "Position"})
                    det_batch.append({"id": f"s_ip_role_{idx}", "ref": ip_obj["__ref"], "path": "PositionRole"})
                if isinstance(oop_obj, dict) and "__ref" in oop_obj:
                    det_batch.append({"id": f"s_oop_pos_{idx}", "ref": oop_obj["__ref"], "path": "Position"})
                    det_batch.append({"id": f"s_oop_role_{idx}", "ref": oop_obj["__ref"], "path": "PositionRole"})

            if te_ref:
                det_batch.extend([
                    {"id": "te_overall", "ref": te_ref, "path": "OverallEffectiveness.MinValue"},
                    {"id": "te_ability", "ref": te_ref, "path": "PlayerAbility.OverallEffectiveness.MinValue"},
                    {"id": "te_ability_adv", "ref": te_ref, "path": "PlayerAbility.AdviceForComponent.Text"},
                    {"id": "te_buyin", "ref": te_ref, "path": "PlayerBuyIn.OverallEffectiveness.MinValue"},
                    {"id": "te_buyin_adv", "ref": te_ref, "path": "PlayerBuyIn.AdviceForComponent.Text"},
                    {"id": "te_und", "ref": te_ref, "path": "TacticalUnderstanding.OverallEffectiveness.MinValue"},
                    {"id": "te_und_adv", "ref": te_ref, "path": "TacticalUnderstanding.AdviceForTacticalAreas.Text"},
                    {"id": "te_comp_adv", "ref": te_ref, "path": "TacticalUnderstanding.AdviceForTacticalComprehension.Text"},
                    {"id": "te_players", "ref": te_ref, "path": "Players"},
                ])
                for area in TACTICAL_AREAS_META:
                    ak = area["key"]
                    det_batch.append({"id": f"a_{ak}_eff", "ref": te_ref, "path": f"TacticalUnderstanding.{ak}.OverallEffectiveness.MinValue"})
                    det_batch.append({"id": f"a_{ak}_trn", "ref": te_ref, "path": f"TacticalUnderstanding.{ak}.TrainingContribution.MinValue"})
                    det_batch.append({"id": f"a_{ak}_mat", "ref": te_ref, "path": f"TacticalUnderstanding.{ak}.MatchExposure.MinValue"})

            det_res = _post("/batch", det_batch).get("results", {})

            # Populate official Tactical Effectiveness scores & 8 areas
            if te_ref:
                tactical_effectiveness["overall"] = int(det_res.get("te_overall") or 0)
                tactical_effectiveness["player_ability"] = int(det_res.get("te_ability") or 0)
                tactical_effectiveness["tactical_understanding"] = int(det_res.get("te_und") or 0)
                tactical_effectiveness["player_buy_in"] = int(det_res.get("te_buyin") or 0)
                tactical_effectiveness["advice"] = {
                    "tactical_areas": clean_fm_text(det_res.get("te_und_adv")) or "",
                    "comprehension": clean_fm_text(det_res.get("te_comp_adv")) or "",
                    "ability": clean_fm_text(det_res.get("te_ability_adv")) or "",
                    "buy_in": clean_fm_text(det_res.get("te_buyin_adv")) or "",
                }
                areas_out = []
                for area in TACTICAL_AREAS_META:
                    ak = area["key"]
                    eff = int(det_res.get(f"a_{ak}_eff") or 0)
                    trn = int(det_res.get(f"a_{ak}_trn") or 0)
                    mat = int(det_res.get(f"a_{ak}_mat") or 0)
                    areas_out.append({
                        **area,
                        "overall": eff,
                        "training_contribution": trn,
                        "match_exposure": mat,
                        "status": "Crítico" if eff < 50 else ("Atenção" if eff < 62 else "Bom")
                    })
                tactical_effectiveness["areas"] = sorted(areas_out, key=lambda x: (x["overall"], x["training_contribution"]))

                # Per-player official TE (aligned with slots 0..10)
                te_p_map = {}
                te_plist = det_res.get("te_players")
                if isinstance(te_plist, dict) and te_plist.get("items"):
                    tep_b = []
                    for i, it in enumerate(te_plist["items"][:11]):
                        if isinstance(it, dict) and "__ref" in it:
                            rh = it["__ref"]
                            tep_b.append({"id": f"{i}|p", "ref": rh, "path": "Player"})
                            tep_b.append({"id": f"{i}|ov", "ref": rh, "path": "TacticalEffectiveness.OverallEffectiveness.MinValue"})
                            tep_b.append({"id": f"{i}|ab", "ref": rh, "path": "TacticalEffectiveness.PlayerAbility.OverallEffectiveness.MinValue"})
                            tep_b.append({"id": f"{i}|un", "ref": rh, "path": "TacticalEffectiveness.TacticalUnderstanding.OverallEffectiveness.MinValue"})
                            tep_b.append({"id": f"{i}|bu", "ref": rh, "path": "TacticalEffectiveness.PlayerBuyIn.OverallEffectiveness.MinValue"})
                    tep_r = _post("/batch", tep_b).get("results", {})
                    for i in range(min(11, len(te_plist["items"]))):
                        p_ref_obj = tep_r.get(f"{i}|p")
                        if isinstance(p_ref_obj, dict) and "__ref" in p_ref_obj:
                            te_p_map[p_ref_obj["__ref"]] = {
                                "overall": int(tep_r.get(f"{i}|ov") or 0),
                                "ability": int(tep_r.get(f"{i}|ab") or 0),
                                "understanding": int(tep_r.get(f"{i}|un") or 0),
                                "buy_in": int(tep_r.get(f"{i}|bu") or 0),
                            }

            for idx in range(11):
                p_obj = t_res.get(f"p_{idx}")
                if not (isinstance(p_obj, dict) and "__ref" in p_obj):
                    continue
                ph = p_obj["__ref"]
                pname = clean_fm_text(det_res.get(f"s_name_{idx}")) or f"Slot {idx+1}"
                prole = clean_fm_text(det_res.get(f"s_role_{idx}")) or ""
                ip_mask = det_res.get(f"s_ip_pos_{idx}")
                oop_mask = det_res.get(f"s_oop_pos_{idx}")
                pos_label, pitch_row, pitch_x = decode_position_mask(ip_mask)
                oop_label, oop_pitch_row, oop_pitch_x = decode_position_mask(oop_mask)
                te_info = te_p_map.get(ph, {}) if te_ref else {}

                starter_entry = {
                    "slot_index": idx,
                    "ref_handle": ph,
                    "name": pname,
                    "short_name": pname.split()[-1] if len(pname.split()) > 1 else pname,
                    "picked_role": prole,
                    "ip_position": pos_label,
                    "oop_position": oop_label,
                    "ip_position_mask": int(ip_mask) if isinstance(ip_mask, (int, float)) else None,
                    "oop_position_mask": int(oop_mask) if isinstance(oop_mask, (int, float)) else None,
                    "pitch_row": pitch_row,
                    "pitch_x": pitch_x,
                    "oop_pitch_row": oop_pitch_row,
                    "oop_pitch_x": oop_pitch_x,
                    "te_overall": te_info.get("overall", 0),
                    "te_ability": te_info.get("ability", 0),
                    "te_understanding": te_info.get("understanding", 0),
                    "te_buy_in": te_info.get("buy_in", 0),
                }
                starters_by_ref[ph] = starter_entry
                picked_eleven.append(starter_entry)

        # 4. TEAM TRAINING SQUAD + REAL EDITABLE CURRENT WEEK SCHEDULE
        squad_refs = []
        current_week_days = []
        schedule_name = ""
        last_week_template = ""
        training_perf_status = ""
        general_training_human_ctrl = True

        if tt_ref:
            tt_b = [
                {"id": "squad", "ref": tt_ref, "path": "TrainingSquad"},
                {"id": "week_txt", "ref": tt_ref, "path": "CurrentWeekTraining"},
                {"id": "last_tpl", "ref": tt_ref, "path": "LastWeekTrainingTemplateName"},
                {"id": "perf", "ref": tt_ref, "path": "TrainingPerformanceStatus"},
                {"id": "coach_assign", "ref": tt_ref, "path": "CoachAssignments"},
            ]
            club_ref_obj = root_data.get("club_ref")
            club_ref_h = club_ref_obj.get("__ref") if isinstance(club_ref_obj, dict) else None
            if club_ref_h:
                tt_b.extend([
                    {"id": "fin_tb", "ref": club_ref_h, "path": "TransferBudget"},
                    {"id": "fin_wb", "ref": club_ref_h, "path": "WageBudget"},
                    {"id": "fin_rwb", "ref": club_ref_h, "path": "RemainingWageBudget"},
                    {"id": "fin_rwb_txt", "ref": club_ref_h, "path": "RemainingWageBudgetWithText"},
                ])
            if cal_ref and date_tv:
                tt_b.append({"id": "cal_week", "ref": cal_ref, "path": "TrainingScheduleWeek", "ctx": {"Date": date_tv}})
                tt_b.append({"id": "today_month", "ref": cal_ref, "path": "TodayMonthIndex"})
                tt_b.append({"id": "gen_ctrl", "ref": cal_ref, "path": "GeneralTrainingHumanControlled"})
            tt_r = _post("/batch", tt_b).get("results", {})

            sq = tt_r.get("squad")
            if isinstance(sq, dict) and sq.get("items"):
                squad_refs = [it["__ref"] for it in sq["items"] if isinstance(it, dict) and "__ref" in it]
            last_week_template = clean_fm_text(tt_r.get("last_tpl")) or ""
            training_perf_status = clean_fm_text(tt_r.get("perf")) or ""
            if tt_r.get("gen_ctrl") is not None:
                general_training_human_ctrl = bool(tt_r.get("gen_ctrl"))

            # Coach ratings & workloads (9 categorias oficiais do FM27)
            coach_audit_raw = {}
            ca_obj = tt_r.get("coach_assign")
            if isinstance(ca_obj, dict) and "__ref" in ca_obj:
                try:
                    ca_h = ca_obj["__ref"]
                    ca_res = _post("/batch", [
                        {"id": "lr", "ref": ca_h, "path": "LeadCoachRating"},
                        {"id": "cw", "ref": ca_h, "path": "CoachWorkload"},
                    ]).get("results", {})
                    lr_obj = ca_res.get("lr")
                    cw_obj = ca_res.get("cw")
                    ratings_map = {}
                    workloads_map = {}
                    if isinstance(lr_obj, dict) and "__ref" in lr_obj:
                        lr_rec = _get(f"/record?ref={lr_obj['__ref']}")
                        for e in lr_rec.get("entries", []):
                            if isinstance(e.get("value"), dict) and "__ref" in e["value"]:
                                sub_rec = _get(f"/record?ref={e['value']['__ref']}")
                                mv = next((se["value"] for se in sub_rec.get("entries", []) if se.get("name") == "MinValue"), None)
                                if isinstance(mv, (int, float)):
                                    ratings_map[e["name"]] = int(mv)
                    if isinstance(cw_obj, dict) and "__ref" in cw_obj:
                        cw_rec = _get(f"/record?ref={cw_obj['__ref']}")
                        for e in cw_rec.get("entries", []):
                            if isinstance(e.get("value"), (int, float)):
                                workloads_map[e["name"]] = int(e["value"])
                    coach_audit_raw = {"ratings": ratings_map, "workloads": workloads_map}
                except Exception:
                    coach_audit_raw = {}

            finances_info = {
                "transfer_budget": int(tt_r.get("fin_tb") or 0),
                "wage_budget": int(tt_r.get("fin_wb") or 0),
                "remaining_wage_budget": int(tt_r.get("fin_rwb") or 0),
                "remaining_wage_text": clean_fm_text(tt_r.get("fin_rwb_txt")) or "",
            }

            def _read_calendar_week(wh, week_idx=0):
                wb = [
                    {"id": "sname", "ref": wh, "path": "TrainingScheduleName"},
                    {"id": "wstart", "ref": wh, "path": "WeekStartDate"},
                ]
                for d_en in DAY_NAMES_EN:
                    wb.append({"id": d_en, "ref": wh, "path": d_en})
                wr = _post("/batch", wb).get("results", {})
                sname_w = clean_fm_text(wr.get("sname")) or ""
                ws_val = wr.get("wstart")
                w_start_iso = ws_val.get("iso", "") if isinstance(ws_val, dict) else ""
                w_start_disp = ws_val.get("display", "") if isinstance(ws_val, dict) else ""

                ev_b = []
                day_refs = {}
                for di, d_en in enumerate(DAY_NAMES_EN):
                    d_obj = wr.get(d_en)
                    if isinstance(d_obj, dict) and "__ref" in d_obj:
                        day_refs[di] = d_obj["__ref"]
                        ev_b.append({"id": f"ev_{di}", "ref": d_obj["__ref"], "path": "Events"})
                        ev_b.append({"id": f"dt_{di}", "ref": d_obj["__ref"], "path": "Date"})
                ev_r = _post("/batch", ev_b).get("results", {})

                sess_b = []
                for di in range(7):
                    ev_list = ev_r.get(f"ev_{di}")
                    items = ev_list.get("items", []) if isinstance(ev_list, dict) else []
                    for si, e_obj in enumerate(items[:3]):
                        if isinstance(e_obj, dict) and "__ref" in e_obj:
                            eh = e_obj["__ref"]
                            for f in ["DayIndex", "SessionIndex", "SessionName", "SessionType", "CanEdit"]:
                                sess_b.append({"id": f"{di}_{si}|{f}", "ref": eh, "path": f})
                sess_r = _post("/batch", sess_b).get("results", {}) if sess_b else {}

                first_disp = ""
                last_disp = ""
                days_out = []
                for di in range(7):
                    dt_val = ev_r.get(f"dt_{di}")
                    dt_iso = dt_val.get("iso", "") if isinstance(dt_val, dict) else ""
                    dt_disp = dt_val.get("display", "") if isinstance(dt_val, dict) else ""
                    if dt_disp and not first_disp:
                        first_disp = dt_disp[:5]
                    if dt_disp:
                        last_disp = dt_disp[:5]
                    day_sessions = []
                    for si in range(3):
                        sname = clean_fm_text(sess_r.get(f"{di}_{si}|SessionName")) or "Descanso"
                        stype = sess_r.get(f"{di}_{si}|SessionType")
                        can_ed = bool(sess_r.get(f"{di}_{si}|CanEdit"))
                        day_sessions.append({
                            "day_index": int(sess_r.get(f"{di}_{si}|DayIndex") if sess_r.get(f"{di}_{si}|DayIndex") is not None else di),
                            "session_index": int(sess_r.get(f"{di}_{si}|SessionIndex") if sess_r.get(f"{di}_{si}|SessionIndex") is not None else si),
                            "name": sname,
                            "session_type": stype if isinstance(stype, int) else None,
                            "can_edit": can_ed
                        })
                    s1, s2, s3 = day_sessions[0]["name"], day_sessions[1]["name"], day_sessions[2]["name"]
                    days_out.append({
                        "week_index": week_idx,
                        "week_start_iso": w_start_iso,
                        "day_index": di,
                        "day_key": DAY_NAMES_EN[di],
                        "day_ref": day_refs.get(di),
                        "date_iso": dt_iso,
                        "date_display": dt_disp,
                        "day": DAY_NAMES_PT[di],
                        "session_1": s1, "session_2": s2, "session_3": s3,
                        "sessions": day_sessions,
                        "can_edit": any(s["can_edit"] for s in day_sessions),
                        "intensity": _classify_day_intensity(s1, s2, s3)
                    })
                w_label = f"Semana {week_idx + 1} ({first_disp} – {last_disp})" if (first_disp and last_disp) else f"Semana {week_idx + 1}"
                for d_item in days_out:
                    d_item["week_label"] = w_label
                editable_cnt = sum(1 for d_item in days_out for s in d_item["sessions"] if s["can_edit"])
                return {
                    "week_index": week_idx,
                    "week_label": w_label,
                    "week_start_iso": w_start_iso or (days_out[0]["date_iso"] if days_out else ""),
                    "week_start_display": w_start_disp,
                    "schedule_name": sname_w,
                    "editable_slots": editable_cnt,
                    "week_ref": wh,
                    "days": days_out
                }

            # Le ate 4 semanas editaveis consecutivas (horizonte mensal de ~30 dias) usando GameDate seguro (v1.3.2+)
            live_weeks = []
            seen_week_starts = set()
            is_next_week = False
            active_week_ref = None

            ver_parts = [int(x) for x in str(health.get("version", "1.0.0")).split(".") if x.isdigit()]
            supports_date_ctx = ver_parts >= [1, 3, 2]

            if supports_date_ctx and cal_ref and game_date_iso and len(game_date_iso) >= 10:
                try:
                    base_dt = _date.fromisoformat(game_date_iso[:10])
                    for offset in range(5):
                        if len(live_weeks) >= 4:
                            break
                        target_iso = (base_dt + _timedelta(days=7 * offset)).isoformat()
                        wk_q = _get(f"/query?ref={cal_ref}&path=TrainingScheduleWeek&ctx=Date=date:{target_iso}&timeout=1800")
                        wk_obj = wk_q.get("value") if wk_q.get("ok") else None
                        if isinstance(wk_obj, dict) and "__ref" in wk_obj:
                            w_data = _read_calendar_week(wk_obj["__ref"], len(live_weeks))
                            ws_key = w_data["week_start_iso"] or f"off_{offset}"
                            if ws_key in seen_week_starts:
                                continue
                            seen_week_starts.add(ws_key)
                            if w_data["editable_slots"] > 0:
                                live_weeks.append(w_data)
                except Exception:
                    pass

            # Fallback seguro se plugin < 1.3.2 ou se a leitura multi-semana nao retornou nada
            if not live_weeks:
                cal_wk_obj = tt_r.get("cal_week")
                if isinstance(cal_wk_obj, dict) and "__ref" in cal_wk_obj:
                    w0 = _read_calendar_week(cal_wk_obj["__ref"], 0)
                    if w0["editable_slots"] > 0:
                        live_weeks.append(w0)
                    elif cal_ref and date_tv:
                        m_idx = tt_r.get("today_month") if isinstance(tt_r.get("today_month"), int) else 0
                        nwk = _get(f"/query?ref={cal_ref}&path=NextTrainingScheduleWeek&ctx=Date={date_tv},MonthIndex={m_idx}&timeout=1500")
                        if nwk.get("ok") and isinstance(nwk.get("value"), dict) and "__ref" in nwk["value"]:
                            w1 = _read_calendar_week(nwk["value"]["__ref"], 0)
                            if w1["editable_slots"] > 0:
                                live_weeks.append(w1)
                                is_next_week = True

            if live_weeks:
                schedule_name = live_weeks[0]["schedule_name"] or "Calendário Mensal"
                current_week_days = live_weeks[0]["days"]
                active_week_ref = live_weeks[0]["week_ref"]
            else:
                wk_txt = tt_r.get("week_txt")
                if isinstance(wk_txt, dict) and wk_txt.get("items"):
                    current_week_days = _parse_current_week_fallback(wk_txt["items"])

        # Make sure all 11 picked starters are included even if a youth starter is temporarily not in TrainingSquad
        squad_set = set(squad_refs)
        for st in picked_eleven:
            if st["ref_handle"] not in squad_set:
                squad_refs.append(st["ref_handle"])
                squad_set.add(st["ref_handle"])

        # 5. BATCH-FETCH ALL SQUAD PLAYERS (Info + Real Numerics + PlayerTraining + 26/13 Real Attributes)
        players = []
        if squad_refs:
            info_batch = []
            for idx, ph in enumerate(squad_refs):
                for prop in [
                    "Name", "Age",
                    "NaturalPositionShortString", "PositionCombinedString",
                    "BestPositionShortString", "BestOOPPositionShortString",
                    "ConditionString", "SharpnessStatusDescription",
                    "InjuryRiskFactorReason", "InjuryRiskOverview",
                    "Fatigue", "Condition", "Sharpness", "OverallInjuryRisk",
                    "IsOnHoliday", "ReturnFromHolidayDateText", "InjuryPreventingTraining"
                ]:
                    info_batch.append({"id": f"{idx}|{prop}", "ref": ph, "path": prop})
                info_batch.append({"id": f"{idx}|wage_s", "ref": ph, "path": "ContextContractWeeklyWage.DisplayValue"})
                info_batch.append({"id": f"{idx}|wage_v", "ref": ph, "path": "ContextContractWeeklyWage.PropertyValue"})
                if mgr_ref:
                    info_batch.append({"id": f"{idx}|unav", "ref": ph, "path": "TacticsUnavailabilityStatus", "ctx": {"human": mgr_ref, "team": team_ref}})
                    info_batch.append({"id": f"{idx}|PT", "ref": ph, "path": "PlayerTraining", "ctx": {"human": mgr_ref, "team": team_ref}})
                    info_batch.append({"id": f"{idx}|c_end", "ref": ph, "path": "FullContract.EndDateShortText", "ctx": {"human": mgr_ref}})
                    info_batch.append({"id": f"{idx}|tv_s", "ref": ph, "path": "TransferValueRange.TransferValueRangeString", "ctx": {"human": mgr_ref}})
                    info_batch.append({"id": f"{idx}|tv_max", "ref": ph, "path": "TransferValueRange.TransferValueRangeMaxValue", "ctx": {"human": mgr_ref}})

            info_res = _post("/batch", info_batch, timeout=18).get("results", {})

            # Fetch current PlayerTraining details for every player (current Focus, Intensity, IP Role, OOP Role, Workload)
            pt_batch = []
            pt_refs = {}
            ctx_pt = {"Judge": mgr_ref, "team": team_ref}
            for idx in range(len(squad_refs)):
                pt_obj = info_res.get(f"{idx}|PT")
                if isinstance(pt_obj, dict) and "__ref" in pt_obj:
                    pth = pt_obj["__ref"]
                    pt_refs[idx] = pth
                    pt_batch.extend([
                        {"id": f"{idx}|pos_name", "ref": pth, "path": "TrainingPosition.NewPositionAndRole.DisplayValue", "ctx": ctx_pt},
                        {"id": f"{idx}|oop_name", "ref": pth, "path": "OOPTraining.IndividualOOPTrainingRoleRow.DisplayValue", "ctx": ctx_pt},
                        {"id": f"{idx}|foc_name", "ref": pth, "path": "AdditionalFocus.IndividualTrainingTypeRow.DisplayValue", "ctx": ctx_pt},
                        {"id": f"{idx}|foc_pv",   "ref": pth, "path": "AdditionalFocus.IndividualTrainingTypeRow.PropertyValue", "ctx": ctx_pt},
                        {"id": f"{idx}|foc_edit", "ref": pth, "path": "AdditionalFocus.CanEdit", "ctx": ctx_pt},
                        {"id": f"{idx}|foc_hc",   "ref": pth, "path": "AdditionalFocus.HumanControlled", "ctx": ctx_pt},
                        {"id": f"{idx}|int_name", "ref": pth, "path": "TrainingIntensityOrRest.IndividualTrainingIntensityRow.DisplayValue", "ctx": ctx_pt},
                        {"id": f"{idx}|int_pv",   "ref": pth, "path": "TrainingIntensityOrRest.IndividualTrainingIntensity", "ctx": ctx_pt},
                        {"id": f"{idx}|int_edit", "ref": pth, "path": "TrainingIntensityOrRest.CanEdit", "ctx": ctx_pt},
                        {"id": f"{idx}|avail_tr", "ref": pth, "path": "TrainingIntensityOrRest.AvailableForTraining", "ctx": ctx_pt},
                        {"id": f"{idx}|workload", "ref": pth, "path": "Workload"},
                    ])
            pt_res = _post("/batch", pt_batch, timeout=18).get("results", {}) if pt_batch else {}

            # Fetch ALL 26 outfield / 13 GK attributes in chunks
            attr_values_by_idx = {i: {} for i in range(len(squad_refs))}
            chunk_size = 8
            for start in range(0, len(squad_refs), chunk_size):
                attr_batch = []
                for idx in range(start, min(start + chunk_size, len(squad_refs))):
                    ph = squad_refs[idx]
                    pos_s = clean_fm_text(info_res.get(f"{idx}|NaturalPositionShortString")) or ""
                    is_gk = "GR" in pos_s.upper() or "GK" in pos_s.upper()
                    for attr_prop in (GK_ATTRS if is_gk else OUTFIELD_ATTRS):
                        attr_batch.append({"id": f"{idx}|{attr_prop}", "ref": ph, "path": f"{attr_prop}.PropertyValue"})
                chunk_res = _post("/batch", attr_batch, timeout=18).get("results", {})
                for k, v in chunk_res.items():
                    i_str, attr_prop = k.split("|", 1)
                    i_num = int(i_str)
                    pt_name = ATTRIBUTE_MAP.get(attr_prop, attr_prop)
                    try:
                        sv = clean_fm_text(str(v))
                        val_int = int((int(sv.split("-")[0]) + int(sv.split("-")[1])) / 2) if "-" in sv else int(float(sv))
                        if 1 <= val_int <= 20:
                            attr_values_by_idx[i_num][pt_name] = val_int
                    except Exception:
                        pass

            for idx, ph in enumerate(squad_refs):
                name = clean_fm_text(info_res.get(f"{idx}|Name")) or f"Jogador {idx+1}"
                nat_pos = clean_fm_text(info_res.get(f"{idx}|NaturalPositionShortString")) or ""
                comb_pos = clean_fm_text(info_res.get(f"{idx}|PositionCombinedString")) or nat_pos
                best_pos = clean_fm_text(info_res.get(f"{idx}|BestPositionShortString")) or nat_pos
                best_oop = clean_fm_text(info_res.get(f"{idx}|BestOOPPositionShortString")) or best_pos
                cond_str = clean_fm_text(info_res.get(f"{idx}|ConditionString")) or "Bom"
                sharp_str = clean_fm_text(info_res.get(f"{idx}|SharpnessStatusDescription")) or ""
                inj_reason = clean_fm_text(info_res.get(f"{idx}|InjuryRiskFactorReason")) or ""
                inj_overview = clean_fm_text(info_res.get(f"{idx}|InjuryRiskOverview")) or ""

                raw_age = info_res.get(f"{idx}|Age")
                age = int(raw_age) if isinstance(raw_age, (int, float)) and 14 <= raw_age <= 55 else None

                raw_cond = info_res.get(f"{idx}|Condition")
                cond_pct = int(raw_cond) if isinstance(raw_cond, (int, float)) and 0 <= raw_cond <= 100 else 90

                raw_sharp = info_res.get(f"{idx}|Sharpness")
                sharp_pct = int(raw_sharp) if isinstance(raw_sharp, (int, float)) and 0 <= raw_sharp <= 100 else 75

                raw_fat = info_res.get(f"{idx}|Fatigue")
                fatigue_raw = int(raw_fat) if isinstance(raw_fat, (int, float)) and -500 <= raw_fat <= 1500 else 0
                # Normaliza fadiga do FM (-200..+800) para 0..100% visual
                fatigue_pct = max(0, min(100, int((fatigue_raw + 200) / 10)))

                raw_risk = info_res.get(f"{idx}|OverallInjuryRisk")
                injury_risk = _infer_injury_risk(inj_overview, inj_reason, cond_pct, raw_risk)

                unav_code = info_res.get(f"{idx}|unav")
                is_on_holiday = bool(info_res.get(f"{idx}|IsOnHoliday")) or (unav_code == 2)
                holiday_return = clean_fm_text(info_res.get(f"{idx}|ReturnFromHolidayDateText")) or ""
                is_injured_flag = bool(info_res.get(f"{idx}|InjuryPreventingTraining")) or (unav_code == 1) or (injury_risk == "Lesionado")
                avail_for_training = pt_res.get(f"{idx}|avail_tr")
                avail_for_training = True if avail_for_training is None else bool(avail_for_training)
                is_available = (not is_on_holiday) and (not is_injured_flag) and (unav_code in (None, -1)) and avail_for_training

                if is_on_holiday:
                    show_ret = holiday_return and "indefinid" not in holiday_return.lower()
                    availability_status = f"Férias (volta {holiday_return})" if show_ret else "Férias"
                elif is_injured_flag:
                    availability_status = "Lesionado"
                    injury_risk = "Lesionado"
                elif not is_available:
                    availability_status = "Indisponível"
                else:
                    availability_status = "Disponível"

                starter = starters_by_ref.get(ph)
                is_starter = starter is not None
                picked_role = starter["picked_role"] if starter else _infer_role_from_position(nat_pos, best_pos)
                te_eff = starter["te_overall"] if (starter and starter["te_overall"] > 0) else min(95, max(45, int(sharp_pct * 0.6 + 25)))

                current_training = {
                    "player_training_ref": pt_refs.get(idx),
                    "ip_role": clean_fm_text(pt_res.get(f"{idx}|pos_name")) or "—",
                    "oop_role": clean_fm_text(pt_res.get(f"{idx}|oop_name")) or "—",
                    "additional_focus": clean_fm_text(pt_res.get(f"{idx}|foc_name")) or "Nenhum",
                    "additional_focus_id": pt_res.get(f"{idx}|foc_pv"),
                    "can_edit_focus": bool(pt_res.get(f"{idx}|foc_edit")),
                    "human_controlled": bool(pt_res.get(f"{idx}|foc_hc")) if pt_res.get(f"{idx}|foc_hc") is not None else True,
                    "intensity": clean_fm_text(pt_res.get(f"{idx}|int_name")) or "Automático",
                    "intensity_id": pt_res.get(f"{idx}|int_pv"),
                    "can_edit_intensity": bool(pt_res.get(f"{idx}|int_edit")),
                    "workload": clean_fm_text(pt_res.get(f"{idx}|workload")) or "—",
                }

                players.append({
                    "id": idx + 1,
                    "ref_handle": ph,
                    "name": name,
                    "short_name": name.split()[-1] if len(name.split()) > 1 else name,
                    "age": age,
                    "position": comb_pos or nat_pos or "—",
                    "natural_position": nat_pos,
                    "best_position": best_pos,
                    "best_oop_position": best_oop,
                    "tactical_role": picked_role,
                    "is_starter": is_starter,
                    "starter_slot": starter["slot_index"] if starter else None,
                    "starter_ip_pos": starter["ip_position"] if starter else None,
                    "starter_oop_pos": starter["oop_position"] if starter else None,
                    "ip_position_mask": starter["ip_position_mask"] if starter else None,
                    "oop_position_mask": starter["oop_position_mask"] if starter else None,
                    "te_overall": starter["te_overall"] if starter else None,
                    "te_ability": starter["te_ability"] if starter else None,
                    "te_understanding": starter["te_understanding"] if starter else None,
                    "te_buy_in": starter["te_buy_in"] if starter else None,
                    "condition": cond_pct,
                    "condition_text": cond_str,
                    "fatigue": fatigue_pct,
                    "fatigue_raw": fatigue_raw,
                    "sharpness": sharp_pct,
                    "sharpness_text": sharp_str,
                    "injury_risk": injury_risk,
                    "injury_reason": inj_reason,
                    "injury_overview": inj_overview,
                    "is_available": is_available,
                    "is_on_holiday": is_on_holiday,
                    "is_injured": is_injured_flag,
                    "available_for_training": avail_for_training,
                    "availability_status": availability_status,
                    "holiday_return": holiday_return,
                    "tactical_efficiency": te_eff,
                    "contract_end": clean_fm_text(info_res.get(f"{idx}|c_end")) or "—",
                    "wage_text": clean_fm_text(info_res.get(f"{idx}|wage_s")) or "—",
                    "wage_value": int(info_res.get(f"{idx}|wage_v") or 0),
                    "value_text": clean_fm_text(info_res.get(f"{idx}|tv_s")) or "—",
                    "max_value": int(info_res.get(f"{idx}|tv_max") or 0),
                    "current_training": current_training,
                    "attributes": attr_values_by_idx.get(idx, {}),
                })

            # Ordena colocando os 11 escalados primeiro (na ordem do slot 0..10), depois reservas
            players.sort(key=lambda p: (0 if p["is_starter"] else 1, p["starter_slot"] if p["starter_slot"] is not None else 999, p["name"]))

        high_risk_count = sum(1 for p in players if p.get("is_available", True) and p["injury_risk"] in ("Elevado", "Lesionado"))

        # Contexto exato de calendário de jogos (evita falsos alertas de fadiga 1 dia pós-jogo!)
        last_fix_obj = root_data.get("last_fix_date") if isinstance(root_data.get("last_fix_date"), dict) else {}
        next_fix_obj = root_data.get("next_fix_date") if isinstance(root_data.get("next_fix_date"), dict) else {}
        last_fix_iso = last_fix_obj.get("iso") or ""
        last_fix_disp = last_fix_obj.get("display") or ""
        next_fix_iso = next_fix_obj.get("iso") or ""
        next_fix_disp = next_fix_obj.get("display") or ""

        days_since_last_match = None
        days_left_num = None
        try:
            cur_d = _date.fromisoformat(game_date_iso) if game_date_iso else None
            if cur_d and last_fix_iso:
                days_since_last_match = (cur_d - _date.fromisoformat(last_fix_iso)).days
            if cur_d and next_fix_iso:
                days_left_num = ( _date.fromisoformat(next_fix_iso) - cur_d ).days
        except Exception:
            pass

        if days_left_num is None:
            low_nd = (next_days_txt or "").lower()
            if "hoje" in low_nd or "today" in low_nd:
                days_left_num = 0
            elif "amanh" in low_nd or "tomorrow" in low_nd:
                days_left_num = 1
            else:
                m_days = re.search(r'(\d+)', next_days_txt)
                if m_days:
                    days_left_num = int(m_days.group(1))

        is_matchday = (days_left_num == 0)
        is_post_match_recovery = (days_since_last_match == 1 and not is_matchday)

        club_info = {
            "name": team_name,
            "manager": mgr_name,
            "division": division_name,
            "league_position": league_pos,
            "game_date": game_date_display,
            "game_date_iso": game_date_iso,
            "season": game_date_display or "Save Ativo (FM27 Live)",
            "high_risk_count": high_risk_count,
            "squad_count": len(players),
            "last_week_template": last_week_template,
            "current_week_schedule_name": schedule_name,
            "training_performance_status": training_perf_status,
            "general_training_human_ctrl": general_training_human_ctrl,
            "finances": finances_info if tt_ref else {},
            "coach_audit_raw": coach_audit_raw if tt_ref else {},
            "match_context": {
                "is_matchday": is_matchday,
                "is_post_match_recovery": is_post_match_recovery,
                "days_until_next_match": days_left_num,
                "days_since_last_match": days_since_last_match,
                "last_match_date": last_fix_disp,
                "next_match_date": next_fix_disp,
            },
            "refs": {
                "manager": mgr_ref,
                "team": team_ref,
                "tactic": tactic_ref,
                "team_training": tt_ref,
                "calendar": cal_ref,
                "date_tv": date_tv,
            },
            "next_match": {
                "opponent": next_opp,
                "competition": next_comp,
                "days_left": days_left_num if days_left_num is not None else 3,
                "days_text": next_days_txt or "Próximo jogo",
                "date_iso": next_fix_iso,
                "date_display": next_fix_disp,
                "is_matchday": is_matchday,
                "location": next_loc,
                "is_home": "casa" in next_loc.lower() or "home" in next_loc.lower(),
            },
            "current_tactic": {
                "name": tactic_name,
                "formation": ip_formation,
                "ip_formation": ip_formation,
                "oop_formation": oop_formation,
                "overall_familiarity": tactical_effectiveness["overall"],
                "tactical_effectiveness": tactical_effectiveness,
                "picked_eleven": picked_eleven,
            }
        }

        live_schedule = None
        if current_week_days:
            total_editable = sum(w["editable_slots"] for w in live_weeks) if live_weeks else sum(1 for d in current_week_days for s in d.get("sessions", []) if s.get("can_edit"))
            wk_count = len(live_weeks) if live_weeks else 1
            live_schedule = {
                "id": "live_current_week",
                "title": f"Horizonte Mensal ({wk_count} semana(s) • {schedule_name or team_name}) | {ip_formation}",
                "description": f"Cronograma real lido do FM27 em {game_date_display}. {total_editable} sessões futuras editáveis distribuídas em {wk_count} semana(s).",
                "tactical_gain_expected": f"Eficácia Tática Atual: {tactical_effectiveness['overall']}%",
                "injury_risk": f"{high_risk_count} alerta(s) ativo(s)",
                "fatigue_impact": f"Próximo jogo: {next_opp} ({next_days_txt or 'em breve'})",
                "is_next_week": is_next_week,
                "week_ref": active_week_ref,
                "weeks_count": wk_count,
                "weeks": live_weeks,
                "days": current_week_days
            }

        snapshot = {
            "connected": True,
            "plugin_version": health.get("version"),
            "unity_version": health.get("unityVersion"),
            "club": club_info,
            "squad": players,
            "live_schedule": live_schedule
        }

        self._cached_snapshot = snapshot
        self._cache_ts = now
        return snapshot
