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


def roles_do_rolemixin(indice, nome):
    # A role pode apontar para o roleMixin no specializes ou só pelo genset.
    roles = [f for f in filhos(indice, nome) if estereotipo(indice, f) == 'role']
    for genset in indice['gensets']:
        if genset['geral'] == nome:
            roles += [e for e in genset['especificos']
                      if estereotipo(indice, e) == 'role' and e not in roles]
    return roles


def relacoes_de(indice, nome):
    # Internas + externas que saem da classe.
    classe = indice['classes'].get(nome)
    internas = classe['relacoes'] if classe else []
    externas = [r for r in indice['relacoes_externas'] if r['origem'] == nome]
    return internas + externas


# =============================================================================
# 3. RESULTADO
# =============================================================================
# Formato combinado com a coerção e o relatório. 'faltando' vazio = completo.

def falta(codigo, mensagem):
    return {'codigo': codigo, 'mensagem': mensagem}


def resultado(indice, padrao, ancora, classes, faltando):
    decl = indice['classes'].get(ancora) or indice['classes'].get(classes[0])
    return {
        'padrao': padrao,
        'status': 'incompleto' if faltando else 'completo',
        'ancora': ancora,
        'linha': decl['linha'] if decl else None,
        'classes': classes,
        'faltando': faltando,
    }


# =============================================================================
# 4. SUBKIND, ROLE E PHASE
# =============================================================================
# Os três têm a mesma forma: classe geral com um kind acima, as específicas
# e um genset ligando tudo. Agrupar pelo pai faz cada padrão sair uma vez só.

def agrupar_por_pai(indice, est):
    # Roles ligadas a um roleMixin são vistas no padrão RoleMixin.
    de_rolemixin = [r for c in indice['classes'].values() if c['estereotipo'] == 'roleMixin'
                    for r in roles_do_rolemixin(indice, c['nome'])]
    grupos, soltas = {}, []
    for c in indice['classes'].values():
        if c['estereotipo'] != est or c['nome'] in de_rolemixin:
            continue
        if not c['pais']:
            soltas.append(c['nome'])
        for pai in c['pais']:
            grupos.setdefault(pai, []).append(c['nome'])
    return grupos, soltas


def verificar_especializacao(indice, est, padrao, exige_genset, exige_disjoint):
    grupos, soltas = agrupar_por_pai(indice, est)
    resultados = []

    for pai, especificas in grupos.items():
        faltando = []
        if estereotipo(indice, pai) != 'kind' and not kinds_de(indice, pai):
            if pai in indice['classes']:
                faltando.append(falta('SEM_KIND', f'{pai} nao e kind nem especializa um kind'))
            else:
                faltando.append(falta('SEM_KIND', f'{pai} nao foi declarada neste arquivo'))

        if est == 'phase' and len(especificas) < 2:
            faltando.append(falta('PHASE_SEM_IRMA', f'{especificas[0]} e a unica phase de {pai}'))

        gensets = []
        sem_genset = []
        for e in especificas:
            g = genset_com(indice, pai, e)
            if g is None:
                sem_genset.append(e)
            elif g not in gensets:
                gensets.append(g)
        if exige_genset and sem_genset:
            faltando.append(falta('SEM_GENSET', f"falta genset ligando {pai} a {', '.join(sem_genset)}"))
        if exige_disjoint:
            for g in gensets:
                if not g['disjoint']:
                    faltando.append(falta('GENSET_SEM_DISJOINT', f"o genset {g['nome']} precisa ser disjoint"))

        resultados.append(resultado(indice, padrao, pai, especificas, faltando))

    for nome in soltas:
        faltando = [falta('SEM_KIND', f'{nome} nao especializa nenhum kind')]
        if est == 'phase':
            faltando.append(falta('PHASE_SEM_IRMA', f'{nome} nao tem phases irmas'))
        resultados.append(resultado(indice, padrao, nome, [nome], faltando))

    return resultados


def verificar_subkind(indice):
    return verificar_especializacao(indice, 'subkind', 'Subkind', exige_genset=True, exige_disjoint=True)


def verificar_role(indice):
    # As regras só pedem kind para roles; genset é opcional e disjoint não se aplica.
    return verificar_especializacao(indice, 'role', 'Role', exige_genset=False, exige_disjoint=False)


def verificar_phase(indice):
    return verificar_especializacao(indice, 'phase', 'Phase', exige_genset=True, exige_disjoint=True)


# =============================================================================
# 5. RELATOR E MODE
# =============================================================================

def materiais(indice):
    # Pares (origem, destino) de todas as relações @material do modelo.
    pares = []
    for c in indice['classes'].values():
        pares += [(c['nome'], r['destino']) for r in c['relacoes'] if r['estereotipo'] == 'material']
    pares += [(r['origem'], r['destino']) for r in indice['relacoes_externas']
              if r['estereotipo'] == 'material']
    return pares


def verificar_relator(indice):
    resultados = []
    pares = materiais(indice)
    for c in indice['classes'].values():
        if c['estereotipo'] != 'relator':
            continue
        nome = c['nome']
        mediados = [r['destino'] for r in relacoes_de(indice, nome) if r['estereotipo'] == 'mediation']
        faltando = []
        if len(mediados) < 2:
            faltando.append(falta('RELATOR_POUCAS_MEDIACOES',
                                  f'{nome} tem {len(mediados)} mediation, precisa de pelo menos 2'))
        # A material pode estar em qualquer direção entre duas classes mediadas.
        if not any(a in mediados and b in mediados and a != b for a, b in pares):
            faltando.append(falta('RELATOR_SEM_MATERIAL',
                                  f'falta uma relacao @material entre as classes mediadas por {nome}'))
        resultados.append(resultado(indice, 'Relator', nome, mediados, faltando))
    return resultados


def verificar_mode(indice):
    resultados = []
    for c in indice['classes'].values():
        if c['estereotipo'] != 'mode':
            continue
        nome = c['nome']
        # Também vale a forma externa: @characterization relation Pessoa -- Mode
        relacoes = relacoes_de(indice, nome) + [r for r in indice['relacoes_externas']
                                               if r['destino'] == nome]
        tipos = {r['estereotipo'] for r in relacoes}
        faltando = []
        if 'characterization' not in tipos:
            faltando.append(falta('MODE_SEM_CHARACTERIZATION', f'{nome} precisa de uma @characterization'))
        if 'externalDependence' not in tipos:
            faltando.append(falta('MODE_SEM_EXTERNAL', f'{nome} precisa de uma @externalDependence'))
        relacionadas = [r['origem'] if r['destino'] == nome else r['destino'] for r in relacoes]
        resultados.append(resultado(indice, 'Mode', nome, relacionadas, faltando))
    return resultados


# =============================================================================
# 6. ROLEMIXIN
# =============================================================================

def verificar_rolemixin(indice):
    resultados = []
    for c in indice['classes'].values():
        if c['estereotipo'] != 'roleMixin':
            continue
        nome = c['nome']
        roles = roles_do_rolemixin(indice, nome)
        faltando = []
        if len(roles) < 2:
            faltando.append(falta('ROLEMIXIN_POUCAS_ROLES', f'{nome} precisa de pelo menos 2 roles'))

        kind_da_role = {}
        for role in roles:
            kinds = kinds_de(indice, role)
            if kinds:
                kind_da_role[role] = kinds[0]
            else:
                faltando.append(falta('SEM_KIND', f'{role} nao especializa nenhum kind'))

        kinds = list(kind_da_role.values())
        for kind in sorted({k for k in kinds if kinds.count(k) > 1}):
            mesmas = [r for r, k in kind_da_role.items() if k == kind]
            faltando.append(falta('ROLEMIXIN_MESMO_KIND',
                                  f"{', '.join(mesmas)} herdam do mesmo kind {kind}"))

        sem_genset = [r for r in roles if genset_com(indice, nome, r) is None]
        if sem_genset:
            faltando.append(falta('SEM_GENSET', f"falta genset ligando {nome} a {', '.join(sem_genset)}"))

        resultados.append(resultado(indice, 'RoleMixin', nome, roles or [nome], faltando))
    return resultados


# =============================================================================
# 7. SOBRECARGA E ENTRADA
# =============================================================================
# Sobrecarga: a operação "verificar" muda de significado conforme o
# estereótipo, assim como o + muda conforme o tipo dos operandos.

VERIFICADORES = {
    'subkind': verificar_subkind,
    'role': verificar_role,
    'phase': verificar_phase,
    'relator': verificar_relator,
    'mode': verificar_mode,
    'roleMixin': verificar_rolemixin,
}


def analisar(arvore):
    # Devolve a lista de padrões encontrados, completos e incompletos.
    # Sem árvore (erro que impediu o parse), não há o que verificar.
    if not arvore:
        return []
    indice = montar_indice(arvore)
    resultados = []
    for verificar in VERIFICADORES.values():
        resultados += verificar(indice)
    return resultados
