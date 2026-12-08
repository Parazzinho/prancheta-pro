"""
FM27 Assistant - Individual Training Engine (v2.0)
Analisa os atributos reais de cada jogador versus a função REAL escalada na prancheta
do FM27 (incluindo os novos nomes de funções do FM27 em Português).
"""

ROLE_BENCHMARKS = {
    "Guarda-redes de Construção": {
        "key": ["Reflexos", "Um Para Um", "Jogo de Mãos", "Posicionamento", "Passe", "Compostura"],
        "secondary": ["Alcance Aéreo", "Comando de Área", "Comunicação", "Decisões", "Agilidade", "Pontapé"]
    },
    "Guarda-Redes Líbero (Defender)": {
        "key": ["Reflexos", "Um Para Um", "Jogo de Mãos", "Posicionamento", "Agilidade"],
        "secondary": ["Alcance Aéreo", "Comando de Área", "Comunicação", "Compostura", "Decisões", "Pontapé", "Passe"]
    },
    "Central de Construção": {
        "key": ["Desarme", "Marcação", "Posicionamento", "Passe", "Compostura", "Cabeceamento"],
        "secondary": ["Primeiro Toque", "Decisões", "Concentração", "Força", "Impulsão", "Antecipação", "Velocidade"]
    },
    "Defesa Lateral": {
        "key": ["Desarme", "Marcação", "Posicionamento", "Resistência", "Trabalho de Equipe", "Antecipação"],
        "secondary": ["Passe", "Cruzamentos", "Aceleração", "Velocidade", "Decisões", "Concentração"]
    },
    "Ala": {
        "key": ["Cruzamentos", "Drible", "Desarme", "Resistência", "Aceleração", "Sem Bola"],
        "secondary": ["Passe", "Primeiro Toque", "Técnica", "Posicionamento", "Trabalho de Equipe", "Índice de Trabalho", "Velocidade"]
    },
    "Construtor de Jogo Recuado": {
        "key": ["Passe", "Primeiro Toque", "Técnica", "Visão de Jogo", "Compostura", "Decisões"],
        "secondary": ["Posicionamento", "Antecipação", "Trabalho de Equipe", "Desarme", "Equilíbrio"]
    },
    "Médio Ofensivo": {
        "key": ["Passe", "Primeiro Toque", "Técnica", "Visão de Jogo", "Decisões", "Sem Bola"],
        "secondary": ["Drible", "Finalização", "Compostura", "Antecipação", "Trabalho de Equipe", "Agilidade"]
    },
    "Extremo de Apoio Interior": {
        "key": ["Drible", "Primeiro Toque", "Passe", "Técnica", "Aceleração", "Agilidade"],
        "secondary": ["Finalização", "Compostura", "Decisões", "Visão de Jogo", "Sem Bola", "Velocidade"]
    },
    "Avançado de Área": {
        "key": ["Finalização", "Sem Bola", "Antecipação", "Compostura", "Primeiro Toque", "Aceleração"],
        "secondary": ["Drible", "Técnica", "Decisões", "Velocidade", "Agilidade", "Cabeceamento", "Força"]
    },
    # Fallbacks clássicos
    "Extremo Invertido (Atacar)": {
        "key": ["Drible", "Finalização", "Técnica", "Aceleração", "Velocidade", "Agilidade"],
        "secondary": ["Primeiro Toque", "Passe", "Visão de Jogo", "Compostura", "Sem Bola", "Decisões"]
    },
    "Defensor com Saída de Bola (Defender)": {
        "key": ["Desarme", "Marcação", "Posicionamento", "Compostura", "Cabeceamento", "Passe"],
        "secondary": ["Primeiro Toque", "Concentração", "Força", "Impulsão", "Velocidade", "Antecipação"]
    },
    "Médio Recuperador de Bolas (Defender)": {
        "key": ["Desarme", "Marcação", "Posicionamento", "Trabalho de Equipe", "Índice de Trabalho", "Resistência"],
        "secondary": ["Passe", "Bravura", "Força", "Antecipação", "Decisões", "Compostura"]
    },
}

FOCUS_MAPPING = {
    "Compostura": "Último Terço",
    "Decisões": "Último Terço",
    "Finalização": "Remate",
    "Passe": "Passe",
    "Visão de Jogo": "Passe",
    "Drible": "Controlo de Bola",
    "Primeiro Toque": "Controlo de Bola",
    "Técnica": "Controlo de Bola",
    "Sem Bola": "Movimento Ofensivo",
    "Desarme": "Desarme",
    "Marcação": "Posicionamento Defensivo",
    "Posicionamento": "Posicionamento Defensivo",
    "Concentração": "Posicionamento Defensivo",
    "Antecipação": "Posicionamento Defensivo",
    "Resistência": "Resistência",
    "Aceleração": "Rapidez",
    "Velocidade": "Rapidez",
    "Agilidade": "Agilidade e Equilíbrio",
    "Equilíbrio": "Agilidade e Equilíbrio",
    "Força": "Força",
    "Impulsão": "Jogo Aéreo",
    "Cabeceamento": "Jogo Aéreo",
    "Reflexos": "Defesa de Remates",
    "Um Para Um": "Defesa de Remates",
    "Jogo de Mãos": "Controlo de Bola (GR)",
    "Alcance Aéreo": "Jogo Aéreo (GR)",
    "Comando de Área": "Comando de Área",
    "Comunicação": "Comando de Área",
    "Pontapé": "Distribuição (GR)",
}

def _find_benchmark(role):
    if role in ROLE_BENCHMARKS:
        return ROLE_BENCHMARKS[role]
    rl = (role or "").lower()
    if "guarda" in rl or "goalkeep" in rl: return ROLE_BENCHMARKS["Guarda-redes de Construção"]
    if "central" in rl or "defensor" in rl: return ROLE_BENCHMARKS["Central de Construção"]
    if "ala" in rl: return ROLE_BENCHMARKS["Ala"]
    if "lateral" in rl: return ROLE_BENCHMARKS["Defesa Lateral"]
    if "recuado" in rl or "volante" in rl or "recuperador" in rl: return ROLE_BENCHMARKS["Construtor de Jogo Recuado"]
    if "extremo" in rl or "ponta" in rl: return ROLE_BENCHMARKS["Extremo de Apoio Interior"]
    if "avançado" in rl or "ponta de lança" in rl or "atacante" in rl: return ROLE_BENCHMARKS["Avançado de Área"]
    return ROLE_BENCHMARKS["Médio Ofensivo"]

def analyze_player(player):
    role = player.get("tactical_role", "")
    benchmark = _find_benchmark(role)
    attrs = player.get("attributes", {})

    candidates = []
    for attr in benchmark["key"]:
        if attr in attrs:
            candidates.append((attrs[attr] - 1.5, attr, "Chave", attrs[attr]))
    for attr in benchmark["secondary"]:
        if attr in attrs:
            candidates.append((attrs[attr], attr, "Secundário", attrs[attr]))
    if not candidates and attrs:
        for attr, val in attrs.items():
            candidates.append((val, attr, "Geral", val))

    if candidates:
        candidates.sort(key=lambda x: x[0])
        _, bottleneck_attr, attr_type, actual_value = candidates[0]
    else:
        bottleneck_attr, attr_type, actual_value = "Decisões", "Chave", 10

    recommended_focus = FOCUS_MAPPING.get(bottleneck_attr, bottleneck_attr)

    condition = player.get("condition", 90)
    fatigue_raw = player.get("fatigue_raw", 0)
    sharpness = player.get("sharpness", 80)
    injury_risk = player.get("injury_risk", "Baixo")
    injury_reason = player.get("injury_reason", "")
    cond_text = player.get("condition_text", "")

    if injury_risk == "Lesionado" or "lesion" in cond_text.lower():
        intensity_rec = "Reabilitação (Sem Treino)"
        intensity_reason = f"Jogador lesionado ({cond_text}). Aguardar liberação médica."
        intensity_color = "red"
        allow_additional_focus = False
    elif injury_risk == "Elevado" or condition < 82 or fatigue_raw > 300:
        intensity_rec = "Meia Intensidade (Proteção)"
        reason_extra = f" Motivo FM27: {injury_reason}." if injury_reason else ""
        intensity_reason = f"Risco de lesão Elevado (Condição: {condition}%, Ritmo: {sharpness}%).{reason_extra}"
        intensity_color = "red"
        allow_additional_focus = False
    elif condition >= 95 and fatigue_raw <= 0 and injury_risk == "Baixo":
        intensity_rec = "Intensidade Dobrada"
        intensity_reason = f"Condição {condition}% (Fadiga: {fatigue_raw}) e risco Baixo. Ideal para acelerar evolução."
        intensity_color = "emerald"
        allow_additional_focus = True
    else:
        intensity_rec = "Intensidade Normal"
        intensity_reason = f"Condição {condition}% • Ritmo {sharpness}% ({player.get('sharpness_text') or 'estável'})."
        intensity_color = "blue"
        allow_additional_focus = True

    te_und = player.get("te_understanding")
    if te_und is not None and te_und < 55:
        tactical_action = f"ENTENDIMENTO TÁTICO BAIXO ({te_und}%): Alinhar treino individual à função real '{role}'."
    elif sharpness < 70:
        tactical_action = f"RITMO BAIXO ({sharpness}%): Dar minutos em jogo para elevar preparação e reduzir risco de lesão."
    else:
        tactical_action = f"Boa adaptação na função '{role}'."

    return {
        "player_id": player.get("id"),
        "player_name": player.get("name"),
        "role": role,
        "bottleneck_attribute": bottleneck_attr,
        "bottleneck_current_value": actual_value,
        "bottleneck_type": attr_type,
        "recommended_focus": recommended_focus if allow_additional_focus else "Pausar Foco Adicional (Proteção)",
        "intensity_recommendation": intensity_rec,
        "intensity_reason": intensity_reason,
        "intensity_color": intensity_color,
        "tactical_efficiency": player.get("tactical_efficiency", 60),
        "tactical_action": tactical_action
    }

def analyze_squad(players):
    return [analyze_player(p) for p in players]
