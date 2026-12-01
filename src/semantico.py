# semantico.py - analisador semântico da linguagem TONTO


# =============================================================================
# 1. ÍNDICE DO MODELO
# =============================================================================
# Junta as declarações de todos os pacotes num lugar só.

def montar_indice(arvore):
    indice = {
        'classes': {},            # nome -> declaração da classe
        'gensets': [],
        'relacoes_externas': [],  # relações fora das classes
    }
    for pacote in arvore:
        for decl in pacote['declaracoes']:
            if decl['construto'] == 'classe':
                indice['classes'][decl['nome']] = decl
            elif decl['construto'] == 'genset':
                indice['gensets'].append(decl)
            elif decl['construto'] == 'relacao':
                indice['relacoes_externas'].append(decl)
    return indice


# =============================================================================
# 2. CONSULTAS
# =============================================================================
# Classe não declarada no arquivo é tratada como ausente.

def estereotipo(indice, nome):
    classe = indice['classes'].get(nome)
    return classe['estereotipo'] if classe else None


def pais(indice, nome):
    classe = indice['classes'].get(nome)
    return classe['pais'] if classe else []


def filhos(indice, nome):
    return [c['nome'] for c in indice['classes'].values() if nome in c['pais']]


def ancestrais(indice, nome):
    # Sobe pelos specializes (ex.: Pizzaiolo -> Funcionario -> Pessoa).
    # 'vistos' evita loop em herança circular.
    vistos = []
    pendentes = list(pais(indice, nome))
    while pendentes:
        atual = pendentes.pop()
        if atual in vistos or atual == nome:
            continue
        vistos.append(atual)
        pendentes.extend(pais(indice, atual))
    return vistos


def kinds_de(indice, nome):
    return [a for a in ancestrais(indice, nome) if estereotipo(indice, a) == 'kind']


def genset_com(indice, geral, especifico):
    for genset in indice['gensets']:
        if genset['geral'] == geral and especifico in genset['especificos']:
            return genset
    return None


def relacoes_de(indice, nome):
    # Internas + externas que saem da classe.
    classe = indice['classes'].get(nome)
    internas = classe['relacoes'] if classe else []
    externas = [r for r in indice['relacoes_externas'] if r['origem'] == nome]
    return internas + externas
