"""
FM27 Assistant - Mock Data
Elenco modelo com atributos completos, posições, métricas de fadiga e familiaridade tática.
"""

SAMPLE_CLUB = {
    "name": "Arsenal FC",
    "manager": "Você (Treinador)",
    "season": "2026/2027",
    "next_match": {
        "opponent": "Chelsea",
        "competition": "Premier League",
        "days_left": 4,
        "is_home": True,
        "difficulty": "Difícil"
    },
    "current_tactic": {
        "formation": "4-3-3 Gegenpress",
        "overall_familiarity": 76.5,
        "sub_metrics": {
            "formation_familiarity": 88,
            "tempo_and_passing": 74,
            "pressing_intensity": 68,
            "marking_shape": 76
        }
    }
}

SAMPLE_PLAYERS = [
    {
        "id": 1,
        "name": "Bukayo Saka",
        "age": 25,
        "position": "MAD / ED",
        "tactical_role": "Extremo Invertido (Apoiar)",
        "condition": 93,       # % física
        "fatigue": 14,         # % fadiga acumulada (menor = melhor)
        "sharpness": 96,       # ritmo de jogo
        "injury_risk": "Baixo",
        "tactical_efficiency": 89,
        "attributes": {
            "Drible": 17,
            "Finalização": 15,
            "Primeiro Toque": 16,
            "Passe": 15,
            "Técnica": 17,
            "Aceleração": 16,
            "Velocidade": 15,
            "Agilidade": 16,
            "Equilíbrio": 15,
            "Visão de Jogo": 15,
            "Decisões": 15,
            "Compostura": 16,
            "Trabalho de Equipe": 16,
            "Sem Bola": 16
        }
    },
    {
        "id": 2,
        "name": "Martin Ødegaard",
        "age": 27,
        "position": "MC / MAC",
        "tactical_role": "Meia Atacante (Apoiar)",
        "condition": 88,
        "fatigue": 22,
        "sharpness": 95,
        "injury_risk": "Médio",
        "tactical_efficiency": 92,
        "attributes": {
            "Drible": 16,
            "Finalização": 14,
            "Primeiro Toque": 18,
            "Passe": 18,
            "Técnica": 18,
            "Aceleração": 14,
            "Velocidade": 13,
            "Agilidade": 15,
            "Equilíbrio": 14,
            "Visão de Jogo": 19,
            "Decisões": 17,
            "Compostura": 16,
            "Trabalho de Equipe": 18,
            "Sem Bola": 16
        }
    },
    {
        "id": 3,
        "name": "William Saliba",
        "age": 25,
        "position": "DC",
        "tactical_role": "Defensor com Saída de Bola (Defender)",
        "condition": 95,
        "fatigue": 10,
        "sharpness": 98,
        "injury_risk": "Baixo",
        "tactical_efficiency": 91,
        "attributes": {
            "Desarme": 17,
            "Marcação": 16,
            "Cabeceamento": 15,
            "Passe": 14,
            "Posicionamento": 17,
            "Antecipação": 16,
            "Compostura": 17,
            "Concentração": 16,
            "Bravura": 15,
            "Força": 16,
            "Impulsão": 16,
            "Velocidade": 15,
            "Aceleração": 14
        }
    },
    {
        "id": 4,
        "name": "Gabriel Martinelli",
        "age": 25,
        "position": "MAE / EE",
        "tactical_role": "Avançado Interior (Atacar)",
        "condition": 84,
        "fatigue": 29,
        "sharpness": 94,
        "injury_risk": "Elevado",
        "tactical_efficiency": 82,
        "attributes": {
            "Drible": 16,
            "Finalização": 14,
            "Primeiro Toque": 14,
            "Passe": 12,
            "Técnica": 15,
            "Aceleração": 17,
            "Velocidade": 17,
            "Agilidade": 16,
            "Equilíbrio": 14,
            "Visão de Jogo": 12,
            "Decisões": 13,
            "Compostura": 12,      # GARGALO PARA AVANÇADO INTERIOR
            "Trabalho de Equipe": 15,
            "Sem Bola": 16
        }
    },
    {
        "id": 5,
        "name": "Declan Rice",
        "age": 27,
        "position": "MDC / MC",
        "tactical_role": "Médio Recuperador de Bolas (Defender)",
        "condition": 91,
        "fatigue": 19,
        "sharpness": 97,
        "injury_risk": "Baixo",
        "tactical_efficiency": 94,
        "attributes": {
            "Desarme": 18,
            "Marcação": 16,
            "Passe": 15,
            "Posicionamento": 17,
            "Antecipação": 16,
            "Trabalho de Equipe": 18,
            "Índice de Trabalho": 18,
            "Bravura": 17,
            "Força": 16,
            "Resistência": 18,
            "Velocidade": 14
        }
    },
    {
        "id": 6,
        "name": "Myles Lewis-Skelly",
        "age": 20,
        "position": "DE / MDC",
        "tactical_role": "Ala Invertido (Apoiar)",
        "condition": 96,
        "fatigue": 8,
        "sharpness": 88,
        "injury_risk": "Baixo",
        "tactical_efficiency": 64,  # JOVEM PROMESSA - FAMILIARIDADE BAIXA
        "attributes": {
            "Desarme": 12,
            "Marcação": 11,
            "Passe": 14,
            "Primeiro Toque": 14,
            "Visão de Jogo": 13,
            "Posicionamento": 11,   # GARGALO
            "Compostura": 13,
            "Aceleração": 14,
            "Velocidade": 14,
            "Resistência": 13
        }
    },
    {
        "id": 7,
        "name": "Ethan Nwaneri",
        "age": 19,
        "position": "MAC / MC",
        "tactical_role": "Meia Atacante (Atacar)",
        "condition": 98,
        "fatigue": 5,
        "sharpness": 85,
        "injury_risk": "Baixo",
        "tactical_efficiency": 59,  # JOVEM PROMESSA
        "attributes": {
            "Drible": 15,
            "Finalização": 13,
            "Primeiro Toque": 15,
            "Passe": 14,
            "Técnica": 15,
            "Visão de Jogo": 13,
            "Decisões": 11,         # GARGALO
            "Compostura": 12,
            "Aceleração": 15,
            "Velocidade": 14
        }
    },
    {
        "id": 8,
        "name": "Kai Havertz",
        "age": 27,
        "position": "PL / MAC",
        "tactical_role": "Avançado Completo (Apoiar)",
        "condition": 82,
        "fatigue": 31,
        "sharpness": 93,
        "injury_risk": "Elevado",
        "tactical_efficiency": 87,
        "attributes": {
            "Finalização": 14,
            "Cabeceamento": 16,
            "Primeiro Toque": 16,
            "Passe": 15,
            "Técnica": 16,
            "Visão de Jogo": 14,
            "Decisões": 15,
            "Compostura": 15,
            "Sem Bola": 16,
            "Trabalho de Equipe": 16,
            "Impulsão": 15,
            "Força": 14
        }
    }
]
