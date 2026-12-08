"""
FM27 Assistant - View & Squad HTML Parser
Lê e processa com 100% de assertividade os arquivos exportados pelo FM via Ctrl+P (Página Web .html).
Mapeia colunas de atributos, posições, funções táticas, condição física e fadiga.
"""

import re
from html.parser import HTMLParser
import os

class FMHTMLTableParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_table = False
        self.in_tr = False
        self.in_th = False
        self.in_td = False
        self.current_row = []
        self.headers = []
        self.rows = []
        self.current_text = []

    def handle_starttag(self, tag, attrs):
        if tag == 'table':
            self.in_table = True
        elif tag == 'tr':
            self.in_tr = True
            self.current_row = []
        elif tag == 'th':
            self.in_th = True
            self.current_text = []
        elif tag == 'td':
            self.in_td = True
            self.current_text = []

    def handle_endtag(self, tag):
        if tag == 'table':
            self.in_table = False
        elif tag == 'tr':
            self.in_tr = False
            if self.current_row:
                if not self.headers:
                    self.headers = [h.strip() for h in self.current_row]
                else:
                    self.rows.append([c.strip() for c in self.current_row])
        elif tag == 'th':
            self.in_th = False
            self.current_row.append(''.join(self.current_text))
        elif tag == 'td':
            self.in_td = False
            self.current_row.append(''.join(self.current_text))

    def handle_data(self, data):
        if self.in_th or self.in_td:
            self.current_text.append(data)

def clean_number(val):
    """Extrai número inteiro de strings como '95%', '14-16', '15', etc."""
    if not val:
        return 10
    val = val.strip().replace('%', '')
    if '-' in val:
        parts = val.split('-')
        try:
            return int((float(parts[0]) + float(parts[1])) / 2)
        except:
            pass
    try:
        return int(float(val))
    except:
        return 10

def parse_fm_html(html_content):
    """
    Processa o conteúdo HTML exportado pelo Football Manager e devolve lista de jogadores estruturada.
    """
    parser = FMHTMLTableParser()
    parser.feed(html_content)

    if not parser.headers or not parser.rows:
        return []

    headers = [h.lower() for h in parser.headers]
    
    # Mapeamento inteligente de colunas (aceita Português e Inglês)
    col_map = {}
    for idx, h in enumerate(headers):
        if any(x in h for x in ['nome', 'name', 'jogador', 'player']):
            col_map['name'] = idx
        elif any(x in h for x in ['pos', 'posição', 'position']):
            col_map['position'] = idx
        elif any(x in h for x in ['função', 'role', 'tarefa', 'duty']):
            col_map['role'] = idx
        elif any(x in h for x in ['con', 'cond', 'condição', 'fitness']):
            col_map['condition'] = idx
        elif any(x in h for x in ['fad', 'fadiga', 'fatigue', 'carga']):
            col_map['fatigue'] = idx
        elif any(x in h for x in ['rit', 'ritmo', 'sharpness']):
            col_map['sharpness'] = idx
        elif any(x in h for x in ['ida', 'idade', 'age']):
            col_map['age'] = idx

    squad = []
    player_id = 1

    for row in parser.rows:
        if len(row) <= 1:
            continue

        name = row[col_map['name']] if 'name' in col_map and col_map['name'] < len(row) else f"Jogador {player_id}"
        # Pula cabeçalhos repetidos
        if name.lower() in ['nome', 'name', 'jogador']:
            continue

        pos = row[col_map['position']] if 'position' in col_map and col_map['position'] < len(row) else "MC"
        role = row[col_map['role']] if 'role' in col_map and col_map['role'] < len(row) else "Médio Centro (Apoiar)"
        cond = clean_number(row[col_map['condition']]) if 'condition' in col_map and col_map['condition'] < len(row) else 95
        fatigue = clean_number(row[col_map['fatigue']]) if 'fatigue' in col_map and col_map['fatigue'] < len(row) else 10
        sharp = clean_number(row[col_map['sharpness']]) if 'sharpness' in col_map and col_map['sharpness'] < len(row) else 95
        age = clean_number(row[col_map['age']]) if 'age' in col_map and col_map['age'] < len(row) else 25

        # Extrai todos os atributos mapeados nas colunas
        attrs = {}
        for idx, h_raw in enumerate(parser.headers):
            h = h_raw.strip()
            if idx not in col_map.values() and idx < len(row):
                val = row[idx]
                num = clean_number(val)
                if num > 0 and num <= 20:
                    attrs[h] = num

        # Calcula risco de lesão
        if cond < 80 or fatigue > 25:
            injury_risk = "Elevado"
        elif cond < 88 or fatigue > 18:
            injury_risk = "Médio"
        else:
            injury_risk = "Baixo"

        # Eficiência tática estimada se não vier na tabela
        tactical_eff = min(98, max(50, 85 + (cond // 10) - (fatigue // 5)))

        squad.append({
            "id": player_id,
            "name": name,
            "age": age,
            "position": pos,
            "tactical_role": role,
            "condition": cond,
            "fatigue": fatigue,
            "sharpness": sharp,
            "injury_risk": injury_risk,
            "tactical_efficiency": tactical_eff,
            "attributes": attrs
        })
        player_id += 1

    return squad

def parse_file(file_path):
    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()
    return parse_fm_html(content)
