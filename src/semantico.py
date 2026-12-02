# semantico.py - analisador semântico da linguagem TONTO
# Valida os padrões de projeto sobre a árvore do parser. O "tipo" de uma classe
# é o seu estereótipo, e o genset é um construto sobrecarregado: ele pode ser
# Subkind, Role, Phase ou RoleMixin. Formas de dados em contrato.py.

import contrato
import coercao


# =============================================================================
# 1. ÍNDICE DO MODELO
# =============================================================================
# Junta as declarações de todos os pacotes num lugar só.

def montar_indice(arvore):
    indice = {
        'classes': {},            # nome -> declaração da classe
        'gensets': [],
        'relacoes_externas': [],  # relações fora das classes
        'duplicadas': [],         # (declaração repetida, primeira declaração)
        'imports': [],            # pacotes importados por este arquivo
    }
    for pacote in arvore:
        # O pacote é o escopo: nome repetido só é erro dentro do mesmo pacote.
        indice['imports'] += [i['nome'] for i in pacote.get('imports', [])]
        vistos = {}
        for decl in pacote['declaracoes']:
            if decl['construto'] == 'classe':
                if decl['nome'] in vistos:
                    indice['duplicadas'].append((decl, vistos[decl['nome']]))
                    continue
                vistos[decl['nome']] = decl
                indice['classes'].setdefault(decl['nome'], decl)
            elif decl['construto'] == 'genset':
                indice['gensets'].append(decl)
            elif decl['construto'] == 'relacao':
                indice['relacoes_externas'].append(decl)
    return indice


# =============================================================================
# 2. CONSULTAS
# =============================================================================
# As quatro primeiras são o contrato (contrato.CONSULTAS). Classe não
# declarada no arquivo é tratada como ausente.

def existe(indice, nome):
    return nome in indice['classes']


def estereotipo(indice, nome):
    classe = indice['classes'].get(nome)
    return classe['estereotipo'] if classe else None


def pais(indice, nome):
    classe = indice['classes'].get(nome)
    return classe['pais'] if classe else []


def linha(indice, nome):
    classe = indice['classes'].get(nome)
    return classe['linha'] if classe else None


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


def tem_kind(indice, nome):
    # O kind fornece o princípio de identidade da hierarquia sortal.
    return estereotipo(indice, nome) == 'kind' or bool(kinds_de(indice, nome))


def genset_com(indice, geral, especifico):
    for genset in indice['gensets']:
        if genset['geral'] == geral and especifico in genset['especificos']:
            return genset
    return None


def gensets_do_grupo(indice, geral, especificos):
    # Os gensets que agrupam aquele general com aqueles específicos.
    return [g for g in indice['gensets']
            if g['geral'] == geral and any(e in g['especificos'] for e in especificos)]


def fora_do_genset(indice, geral, especificos):
    return [e for e in especificos if genset_com(indice, geral, e) is None]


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


def materiais(indice):
    # Pares (origem, destino) de todas as relações @material do modelo.
    pares = []
    for c in indice['classes'].values():
        pares += [(c['nome'], r['destino']) for r in c['relacoes']
                  if r['estereotipo'] == 'material']
    pares += [(r['origem'], r['destino']) for r in indice['relacoes_externas']
              if r['estereotipo'] == 'material']
    return pares


# =============================================================================
# 3. CONDIÇÕES
# =============================================================================
# Cada padrão vira uma lista de condições avaliadas por inteiro, e não só até a
# primeira falha: é daí que sai a pontuação k/n do relatório.

def condicao(ok, codigo, mensagem, alvos=None):
    return {'ok': bool(ok), 'codigo': codigo, 'mensagem': mensagem, 'alvos': alvos or []}


def avaliar(condicoes):
    # Devolve (faltando, total). 'faltando' vazio = padrão completo.
    faltando = [contrato.falta(c['codigo'], c['mensagem'], c['alvos'])
                for c in condicoes if not c['ok']]
    return faltando, len(condicoes)


def listar(nomes):
    return ', '.join(nomes)


# =============================================================================
# 4. AS CONDIÇÕES DE CADA PADRÃO DE GENSET
# =============================================================================
# Os quatro padrões de genset têm a mesma forma: um general, vários específicos
# e um genset. condicoes_de é a assinatura de cada um, usada pelos verificadores
# (seção 5) e pela resolução de sobrecarga (seção 7).

PADROES_DE_GENSET = ('Subkind', 'Role', 'Phase', 'RoleMixin')

# O estereótipo que cada padrão espera dos específicos: é esta a condição que
# normalmente resolve a sobrecarga.
ESTEREOTIPO_ESPERADO = {
    'Subkind': 'subkind',
    'Role': 'role',
    'Phase': 'phase',
    'RoleMixin': 'role',
}


def casam_estereotipo(indice, padrao, especificos):
    esperado = ESTEREOTIPO_ESPERADO[padrao]
    return [e for e in especificos if estereotipo(indice, e) == esperado]


def condicoes_de(indice, padrao, geral, especificos, gensets):
    sem_genset = fora_do_genset(indice, geral, especificos)
    cond = []

    # Verdade por construção nos verificadores (o grupo é formado por
    # estereótipo); quem depende desta condição é a resolução de sobrecarga.
    fora_do_tipo = [e for e in especificos
                    if e not in casam_estereotipo(indice, padrao, especificos)]
    cond.append(condicao(
        not fora_do_tipo, 'ESTEREOTIPO_MISTURADO',
        f"{listar(fora_do_tipo)} nao e(sao) {ESTEREOTIPO_ESPERADO[padrao]}"))

    # O roleMixin é um mixin: não fornece identidade, logo não exige kind acima.
    if padrao != 'RoleMixin':
        cond.append(condicao(
            tem_kind(indice, geral), 'SEM_KIND',
            f'{geral} nao e kind nem especializa um kind'))

    cond.append(condicao(
        len(especificos) >= 2, 'POUCOS_ESPECIFICOS',
        f'{geral} tem {len(especificos)} especifico(s); o padrao pede ao menos 2'))

    cond.append(condicao(
        not sem_genset, 'SEM_GENSET',
        f'falta genset ligando {geral} a {listar(sem_genset)}'))

    # Restrições do genset: é aqui que os quatro padrões se separam. Sem genset
    # nenhum valem por vacuidade, porque a lacuna já é SEM_GENSET.
    nao_disjuntos = [g['nome'] for g in gensets if not g['disjoint']]
    disjuntos = [g['nome'] for g in gensets if g['disjoint']]
    sem_complete = [g['nome'] for g in gensets if not g['complete']]

    if padrao in ('Subkind', 'Phase', 'RoleMixin'):
        cond.append(condicao(
            not nao_disjuntos, 'GENSET_SEM_DISJOINT',
            f"o genset {listar(nao_disjuntos)} precisa ser disjoint",
            nao_disjuntos))

    if padrao == 'Role':
        # Papéis podem ser exercidos ao mesmo tempo pelo mesmo indivíduo.
        cond.append(condicao(
            not disjuntos, 'ROLE_COM_DISJOINT',
            f"o genset {listar(disjuntos)} nao deveria ser disjoint: roles coexistem",
            disjuntos))

    if padrao == 'RoleMixin':
        # A partição do mixin é completa.
        cond.append(condicao(
            not sem_complete, 'GENSET_SEM_COMPLETE',
            f"o genset {listar(sem_complete)} precisa ser complete",
            sem_complete))

        # Roles de kinds diferentes: é isso que faz o papel atravessar kinds.
        sem_kind = [r for r in especificos if not kinds_de(indice, r)]
        cond.append(condicao(
            not sem_kind, 'SEM_KIND',
            f'{listar(sem_kind)} nao especializa(m) nenhum kind'))

        kind_da_role = {r: kinds_de(indice, r)[0] for r in especificos if kinds_de(indice, r)}
        repetidos = sorted({k for k in kind_da_role.values()
                            if list(kind_da_role.values()).count(k) > 1})
        mesmas = [r for r, k in kind_da_role.items() if k in repetidos]
        cond.append(condicao(
            not repetidos, 'ROLEMIXIN_MESMO_KIND',
            f'{listar(mesmas)} herdam do mesmo kind ({listar(repetidos)}): '
            f'isso e Role Pattern, nao RoleMixin'))

        # No gabarito do PDF a role lista o roleMixin em specializes; no arquivo
        # de teste, não. O PDF é a fonte de verdade e a árvore é coagida.
        sem_mixin = [r for r in especificos if geral not in pais(indice, r)]
        cond.append(condicao(
            not sem_mixin, 'ROLE_SEM_MIXIN_NO_PAI',
            f'{listar(sem_mixin)} nao lista(m) {geral} em specializes',
            sem_mixin))

    return cond


def construto_do_grupo(indice, geral, gensets, tipo_sem_genset='grupo'):
    # Havendo genset, é ele que dá nome e linha à ocorrência; senão, a classe.
    if gensets:
        return contrato.construto('genset', gensets[0]['nome'], gensets[0]['linha'])
    return contrato.construto(tipo_sem_genset, geral, linha(indice, geral))


# =============================================================================
# 5. SUBKIND, ROLE E PHASE
# =============================================================================
# Agrupar pelo pai faz cada padrão sair uma vez só.

def agrupar_por_pai(indice, est):
    # Roles ligadas a um roleMixin são vistas no padrão RoleMixin.
    de_rolemixin = [r for c in indice['classes'].values() if c['estereotipo'] == 'roleMixin'
                    for r in roles_do_rolemixin(indice, c['nome'])]
    grupos = {}
    for c in indice['classes'].values():
        if c['estereotipo'] != est or c['nome'] in de_rolemixin:
            continue
        for pai in c['pais']:
            grupos.setdefault(pai, []).append(c['nome'])
    return grupos


def verificar_especializacao(indice, est, padrao, pulados):
    resultados = []
    for pai, todas in agrupar_por_pai(indice, est).items():
        # Só saem do grupo as classes que a seção 7 reivindicou: um segundo
        # genset válido sob o mesmo pai continua sendo verificado.
        especificas = [e for e in todas if e not in pulados['especificos']]
        if not especificas:
            continue

        gensets = gensets_do_grupo(indice, pai, especificas)

        # Condição de escolha: uma role sozinha sob um kind, sem genset, é só
        # uma declaração de role, não uma tentativa do padrão.
        if not gensets and len(especificas) < 2:
            continue

        faltando, total = avaliar(condicoes_de(indice, padrao, pai, especificas, gensets))
        resultados.append(contrato.ocorrencia(
            padrao, construto_do_grupo(indice, pai, gensets), pai,
            especificas, faltando, total))
    return resultados


def verificar_subkind(indice, pulados):
    return verificar_especializacao(indice, 'subkind', 'Subkind', pulados)


def verificar_role(indice, pulados):
    return verificar_especializacao(indice, 'role', 'Role', pulados)


def verificar_phase(indice, pulados):
    return verificar_especializacao(indice, 'phase', 'Phase', pulados)


# =============================================================================
# 6. ROLEMIXIN, RELATOR E MODE
# =============================================================================
# Aqui a escolha do padrão é o estereótipo da classe: declarar "relator X" já é
# uma tentativa do Relator Pattern.

def verificar_rolemixin(indice, pulados):
    resultados = []
    for c in indice['classes'].values():
        if c['estereotipo'] != 'roleMixin' or c['nome'] in pulados['gerais']:
            continue
        nome = c['nome']
        roles = roles_do_rolemixin(indice, nome)
        gensets = gensets_do_grupo(indice, nome, roles)
        faltando, total = avaliar(condicoes_de(indice, 'RoleMixin', nome, roles, gensets))
        resultados.append(contrato.ocorrencia(
            'RoleMixin', construto_do_grupo(indice, nome, gensets, 'grupo'), nome,
            roles, faltando, total))
    return resultados


# Alvos válidos de @mediation: papéis, e o roleMixin, que também é anti-rígido.
MEDIAVEIS = ('role', 'roleMixin', 'historicalRole', 'historicalRoleMixin')


def verificar_relator(indice):
    resultados = []
    pares = materiais(indice)
    for c in indice['classes'].values():
        if c['estereotipo'] != 'relator':
            continue
        nome = c['nome']
        mediados = [r['destino'] for r in relacoes_de(indice, nome)
                    if r['estereotipo'] == 'mediation']
        nao_papeis = [m for m in mediados if estereotipo(indice, m) not in MEDIAVEIS]

        cond = [
            condicao(len(mediados) >= 2, 'RELATOR_POUCAS_MEDIACOES',
                     f'{nome} tem {len(mediados)} @mediation; o padrao pede ao menos 2'),
            condicao(not nao_papeis, 'RELATOR_MEDIA_NAO_ROLE',
                     f'{nome} medeia {listar(nao_papeis)}, que nao e(sao) role'),
            # A @material pode estar em qualquer direção entre duas classes mediadas.
            condicao(any(a in mediados and b in mediados and a != b for a, b in pares),
                     'RELATOR_SEM_MATERIAL',
                     f'falta a relacao @material entre as classes mediadas por {nome}'),
        ]
        faltando, total = avaliar(cond)
        resultados.append(contrato.ocorrencia(
            'Relator', contrato.construto('relator', nome, c['linha']), nome,
            mediados, faltando, total))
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
        cond = [
            condicao('characterization' in tipos, 'MODE_SEM_CHARACTERIZATION',
                     f'{nome} precisa de uma @characterization: o modo inere em um portador'),
            condicao('externalDependence' in tipos, 'MODE_SEM_EXTERNAL',
                     f'{nome} precisa de uma @externalDependence; sem ela e um modo intrinseco'),
        ]
        faltando, total = avaliar(cond)
        relacionadas = [r['origem'] if r.get('destino') == nome else r['destino']
                        for r in relacoes]
        resultados.append(contrato.ocorrencia(
            'Mode', contrato.construto('mode', nome, c['linha']), nome,
            relacionadas, faltando, total))
    return resultados


# =============================================================================
# 7. SOBRECARGA NÃO RESOLVIDA
# =============================================================================
# Quando os estereótipos não resolvem a sobrecarga (specifics misturados ou
# general nunca declarado), pontuamos os quatro padrões de genset e reportamos o
# mais próximo, com os outros como candidatos. É a saída por sobrecarregamento.

def verificar_sobrecarga(indice):
    # 'reivindicados' é o que esta seção assumiu para si, para o mesmo construto
    # não ser reportado duas vezes.
    resultados = []
    reivindicados = {'especificos': set(), 'gerais': set()}

    for g in indice['gensets']:
        declarados = [e for e in g['especificos'] if existe(indice, e)]
        estereotipos = sorted({estereotipo(indice, e) for e in declarados})
        misturado = len(estereotipos) > 1
        geral_oculto = not existe(indice, g['geral'])
        if not (misturado or geral_oculto):
            continue

        # A ambiguidade é uma lacuna dos quatro candidatos, para as pontuações
        # ficarem comparáveis.
        ambiguidade = []
        if misturado:
            ambiguidade.append(contrato.falta(
                'ESTEREOTIPO_MISTURADO',
                f"os specifics de {g['nome']} misturam {listar(estereotipos)}: "
                f'nenhum padrao resolve a sobrecarga'))
        if geral_oculto:
            ambiguidade.append(contrato.falta(
                'SEM_KIND',
                f"o general {g['geral']} nao foi declarado: sem o estereotipo dele, "
                f'mais de um padrao continua possivel'))

        candidatos = []
        for padrao in PADROES_DE_GENSET:
            faltando, total = avaliar(
                condicoes_de(indice, padrao, g['geral'], g['especificos'], [g]))
            faltando += ambiguidade
            total += len(ambiguidade)
            candidatos.append(contrato.candidato(padrao, (total - len(faltando), total), faltando))

        # Desempate: proporção de condições atendidas e, depois, quantos
        # específicos têm mesmo o estereótipo do padrão.
        candidatos.sort(
            key=lambda c: (c['pontuacao'][0] / c['pontuacao'][1],
                           len(casam_estereotipo(indice, c['padrao'], g['especificos']))),
            reverse=True)

        melhor = candidatos[0]
        resultados.append(contrato.ocorrencia(
            melhor['padrao'],
            contrato.construto('genset', g['nome'], g['linha']),
            g['geral'], g['especificos'],
            melhor['faltando'], melhor['pontuacao'][1],
            candidatos[1:]))
        reivindicados['especificos'].update(g['especificos'])
        reivindicados['gerais'].add(g['geral'])

    return resultados, reivindicados


# =============================================================================
# 8. VERIFICAÇÃO ESTÁTICA DAS DECLARAÇÕES
# =============================================================================
# As duas verificações estáticas da aula: um identificador por escopo, e citar
# um nome (specifics, specializes, destino de relação) exige tê-lo declarado.

# Sortais não-kind precisam de um pai sortal, de onde vem a identidade.
SORTAIS_DEPENDENTES = ('subkind', 'phase', 'role', 'historicalRole')


def verificar_declaracoes(indice):
    erros = []

    for decl, primeira in indice['duplicadas']:
        erros.append(contrato.erro(
            decl['linha'],
            f"'{decl['nome']}' ja foi declarada na linha {primeira['linha']} deste pacote",
            'cada nome so pode ser declarado uma vez por pacote: renomeie ou remova'))

    # Único lugar que reporta ausência de declaração, para o mesmo nome não
    # aparecer uma vez por citação.
    citacoes = []
    for g in indice['gensets']:
        citacoes.append((g['geral'], g['linha'], f"general do genset {g['nome']}"))
        citacoes += [(e, g['linha'], f"specifics do genset {g['nome']}") for e in g['especificos']]
    for c in indice['classes'].values():
        citacoes += [(p, c['linha'], f"specializes de {c['nome']}") for p in c['pais']]
        citacoes += [(r['destino'], r.get('linha', c['linha']),
                      f"relacao de {c['nome']}") for r in c['relacoes']]
    for r in indice['relacoes_externas']:
        citacoes.append((r['origem'], r['linha'], 'origem de relation'))
        citacoes.append((r['destino'], r['linha'], 'destino de relation'))

    # Um erro por nome, na primeira linha em que ele é citado.
    vistos = set()
    for nome, onde, contexto in sorted(citacoes, key=lambda c: c[1]):
        if existe(indice, nome) or nome in vistos:
            continue
        vistos.add(nome)
        if indice['imports']:
            # Um arquivo por vez: nome vindo de pacote importado é
            # indistinguível de nome inexistente.
            sugestao = (f"{nome} pode estar declarada em um dos pacotes importados "
                        f"({listar(sorted(set(indice['imports'])))}); a analise e feita "
                        f'arquivo a arquivo, entao use a versao monobloco do modelo')
        else:
            sugestao = f'declare a classe ou corrija a escrita de {nome}'
        erros.append(contrato.erro(
            onde,
            f"'{nome}' citado em {contexto} mas nunca declarado neste arquivo",
            sugestao))

    # Sem pai sortal não há de onde herdar identidade, e nenhum padrão se forma.
    for c in sorted(indice['classes'].values(), key=lambda d: d['linha']):
        if c['estereotipo'] in SORTAIS_DEPENDENTES and not c['pais']:
            erros.append(contrato.erro(
                c['linha'],
                f"{c['estereotipo']} {c['nome']} nao especializa nenhuma classe",
                f"acrescente 'specializes <kind>' em {c['nome']}"))

    return erros


# =============================================================================
# 9. ENTRADA
# =============================================================================
# A operação "verificar" muda de significado conforme o estereótipo, como o +
# muda conforme o tipo dos operandos.

def casar(indice):
    # A sobrecarga roda primeiro e reivindica o que nenhum padrão reclama sozinho.
    ambiguos, pulados = verificar_sobrecarga(indice)
    return (ambiguos
            + verificar_subkind(indice, pulados)
            + verificar_role(indice, pulados)
            + verificar_phase(indice, pulados)
            + verificar_rolemixin(indice, pulados)
            + verificar_relator(indice)
            + verificar_mode(indice))


def estereotipos_declarados(arvore):
    # nome -> estereótipo, para o JSON: o léxico sozinho não sabe que 'Pessoa'
    # foi declarada como kind.
    if not arvore:
        return {}
    indice = montar_indice(arvore)
    return {nome: c['estereotipo'] for nome, c in indice['classes'].items()}


def analisar(arvore):
    # Devolve contrato.resultado(): completos, incompletos, coerções e erros.
    # Sem árvore (erro que impediu o parse), não há o que verificar.
    if not arvore:
        return contrato.resultado()

    indice = montar_indice(arvore)
    erros = verificar_declaracoes(indice)
    ocorrencias = casar(indice)

    # A coerção vem depois da sobrecarga, indexada pelo padrão já resolvido. Ela
    # corrige o nó e marca a lacuna como coagida; a ocorrência continua
    # incompleta, porque o relatório documenta o arquivo como foi escrito.
    coercoes = coercao.aplicar(indice, ocorrencias)

    return contrato.resultado(
        completos=[o for o in ocorrencias if not o['faltando']],
        incompletos=[o for o in ocorrencias if o['faltando']],
        coercoes=coercoes,
        erros=erros,
    )
