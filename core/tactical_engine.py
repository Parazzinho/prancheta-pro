"""
FM27 Assistant - Tactical Training Engine
Gerador de Cronogramas de Treinos Coletivos voltados para Eficiência Tática.
Gera grades semanais completas (3 sessões diárias) balanceando Táticas de Jogo,
Trabalho de Equipe, Carga Física e Prevenção de Lesões.
"""

SCHEDULE_TEMPLATES = {
    "one_match_gegenpress": {
        "title": "Semana Padrão (1 Jogo - Sábado) | Gegenpress & Alta Eficiência",
        "description": "Foco em maximizar a familiaridade tática com pressão alta sem estourar os jogadores antes do fim de semana.",
        "tactical_gain_expected": "+3.8% Familiaridade",
        "injury_risk": "Controlado / Baixo",
        "fatigue_impact": "Moderado (-12% regeneração na quarta, 100% no jogo)",
        "days": [
            {
                "day": "Segunda-feira",
                "session_1": "Recuperação Física (Pós-Folga)",
                "session_2": "Revisão da Partida Anterior",
                "session_3": "Descanso",
                "intensity": "Muito Baixa"
            },
            {
                "day": "Terça-feira",
                "session_1": "Transição Ofensiva (Contra-Pressão)",
                "session_2": "Criação de Oportunidades",
                "session_3": "Descanso",
                "intensity": "Alta"
            },
            {
                "day": "Quarta-feira",
                "session_1": "Táticas de Jogo (Familiaridade Central)",
                "session_2": "Organização Defensiva (Bloco Médio/Alto)",
                "session_3": "Descanso",
                "intensity": "Alta"
            },
            {
                "day": "Quinta-feira",
                "session_1": "Trabalho de Equipe (Coesão Tática)",
                "session_2": "Bolas Paradas Ofensivas (Escanteios)",
                "session_3": "Descanso",
                "intensity": "Média"
            },
            {
                "day": "Sexta-feira (Véspera)",
                "session_1": "Movimentação Ofensiva (Match Prep)",
                "session_2": "Bolas Paradas Defensivas",
                "session_3": "Palestra Pré-Jogo & Descanso",
                "intensity": "Baixa"
            },
            {
                "day": "Sábado (DIA DO JOGO)",
                "session_1": "Ativação Matinal",
                "session_2": "PARTIDA OFICIAL",
                "session_3": "Recuperação Pós-Jogo",
                "intensity": "Máxima"
            },
            {
                "day": "Domingo",
                "session_1": "FOLGA GERAL (Regeneração Completa)",
                "session_2": "Descanso",
                "session_3": "Descanso",
                "intensity": "Zero"
            }
        ]
    },
    "two_matches_congested": {
        "title": "Semana Congestionada (2 Jogos - Quarta e Sábado)",
        "description": "Proteção total do elenco. O foco tático é exclusivo em Táticas de Jogo e Match Prep para não desgastar fisicamente.",
        "tactical_gain_expected": "+2.4% Familiaridade",
        "injury_risk": "Médio (Mitigado por sessões de alívio)",
        "fatigue_impact": "Alto (Prioridade é descanso e rotação)",
        "days": [
            {
                "day": "Segunda-feira",
                "session_1": "Recuperação Ativa",
                "session_2": "Revisão de Vídeo",
                "session_3": "Descanso",
                "intensity": "Baixa"
            },
            {
                "day": "Terça-feira",
                "session_1": "Táticas de Jogo (Ajuste para o Adversário)",
                "session_2": "Bolas Paradas Ofensivas",
                "session_3": "Descanso",
                "intensity": "Média"
            },
            {
                "day": "Quarta-feira (JOGO 1)",
                "session_1": "Ativação Leve",
                "session_2": "PARTIDA OFICIAL",
                "session_3": "Recuperação Imediata",
                "intensity": "Máxima"
            },
            {
                "day": "Quinta-feira",
                "session_1": "Tratamento & Hidroginástica",
                "session_2": "Revisão Tática",
                "session_3": "Descanso",
                "intensity": "Mínima"
            },
            {
                "day": "Sexta-feira",
                "session_1": "Trabalho de Equipe (Match Prep)",
                "session_2": "Movimentação Ofensiva Leve",
                "session_3": "Descanso",
                "intensity": "Baixa"
            },
            {
                "day": "Sábado (JOGO 2)",
                "session_1": "Ativação Matinal",
                "session_2": "PARTIDA OFICIAL",
                "session_3": "Recuperação Pós-Jogo",
                "intensity": "Máxima"
            },
            {
                "day": "Domingo",
                "session_1": "FOLGA COMPLETA",
                "session_2": "Descanso",
                "session_3": "Descanso",
                "intensity": "Zero"
            }
        ]
    },
    "pre_season_intensive": {
        "title": "Pré-Temporada | Construção de Familiaridade Acelerada",
        "description": "Fase sem jogos oficiais. Combinação de condicionamento aeróbico com blocos duplos de Táticas e Trabalho de Equipe.",
        "tactical_gain_expected": "+6.5% Familiaridade",
        "injury_risk": "Controlado por rotação",
        "fatigue_impact": "Alto programado (construção de resistência)",
        "days": [
            {
                "day": "Segunda-feira",
                "session_1": "Físico Geral (Resistência)",
                "session_2": "Táticas de Jogo (Posicionamento)",
                "session_3": "Descanso",
                "intensity": "Alta"
            },
            {
                "day": "Terça-feira",
                "session_1": "Posse de Bola & Circulação",
                "session_2": "Trabalho de Equipe",
                "session_3": "Descanso",
                "intensity": "Alta"
            },
            {
                "day": "Quarta-feira",
                "session_1": "Pressão Alta & Desarme",
                "session_2": "Finalizações Rápidas",
                "session_3": "Descanso",
                "intensity": "Média"
            },
            {
                "day": "Quinta-feira",
                "session_1": "Táticas de Jogo",
                "session_2": "Transições Rápidas",
                "session_3": "Descanso",
                "intensity": "Alta"
            },
            {
                "day": "Sexta-feira",
                "session_1": "Bolas Paradas",
                "session_2": "Movimentação de Ataque",
                "session_3": "Descanso",
                "intensity": "Média"
            },
            {
                "day": "Sábado",
                "session_1": "Amistoso Preparatório",
                "session_2": "Descanso",
                "session_3": "Descanso",
                "intensity": "Alta"
            },
            {
                "day": "Domingo",
                "session_1": "Recuperação Ativa & Folga",
                "session_2": "Descanso",
                "session_3": "Descanso",
                "intensity": "Zero"
            }
        ]
    }
}

def get_schedule(schedule_type="one_match_gegenpress"):
    return SCHEDULE_TEMPLATES.get(schedule_type, SCHEDULE_TEMPLATES["one_match_gegenpress"])

def list_available_schedules():
    return [
        {
            "id": k,
            "title": v["title"],
            "description": v["description"],
            "tactical_gain": v["tactical_gain_expected"],
            "injury_risk": v["injury_risk"]
        }
        for k, v in SCHEDULE_TEMPLATES.items()
    ]
