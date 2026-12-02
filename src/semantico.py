# semantico.py - analisador semântico da linguagem TONTO
#
# Terceira fase do tradutor. Não olha mais para caracteres (léxico) nem para a
# ordem dos tokens (sintático), e sim para o contexto: quais classes existem,
# com que estereótipo foram declaradas e como se ligam umas às outras.
#
# O "tipo" de uma classe Tonto é o seu estereótipo, e cada construto (genset,
# relator { }, mode { }) é um operador sobrecarregado: o mesmo genset pode ser
# Subkind, Role, Phase ou RoleMixin, e quem desempata são os estereótipos dos
# nomes envolvidos. Ver contrato.py para as formas de dados trocadas com a
# coerção e com o relatório.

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
        # O pacote é o escopo: "só um identificador por escopo" vale dentro
        # dele, não entre pacotes diferentes.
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
# As quatro primeiras são o contrato com o resto da fase (contrato.CONSULTAS).
# Classe não declarada no arquivo é tratada como ausente.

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
    # O general do padrão precisa ser um kind ou descender de um: é o kind que
    # fornece o princípio de identidade da hierarquia sortal.
    return estereotipo(indice, nome) == 'kind' or bool(kinds_de(indice, nome))


def genset_com(indice, geral, especifico):
    for genset in indice['gensets']:
        if genset['geral'] == geral and especifico in genset['especificos']:
            return genset
    return None


def gensets_do_grupo(indice, geral, especificos):
    # Os gensets que agrupam (ao menos em parte) aquele general com aqueles
    # específicos. Normalmente é um só.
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
# Cada padrão vira uma lista de condições avaliadas por inteiro, e não só as que
# falharam: é daí que sai a pontuação k/n que o relatório mostra e que resolve o
# empate entre os candidatos quando a sobrecarga não se resolve.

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
# Subkind, Role, Phase e RoleMixin compartilham a forma "um general, vários
# específicos, um genset". Esta função é a assinatura de cada um deles, e é
# usada duas vezes: pelo verificador do estereótipo (seção 5) e pela resolução
# de sobrecarga (seção 7), que a aplica aos quatro padrões para pontuar os
# candidatos.

PADROES_DE_GENSET = ('Subkind', 'Role', 'Phase', 'RoleMixin')

# O estereótipo que cada padrão espera dos seus específicos. É esta a condição
# que normalmente resolve a sobrecarga: o genset é o mesmo, quem muda é o tipo
# dos operandos.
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

    # Todos os específicos precisam ter o estereótipo do padrão. Em
    # verificar_especializacao isso é verdade por construção (o grupo é formado
    # por estereótipo); quem depende mesmo desta condição é a resolução de
    # sobrecarga, que aplica os quatro padrões ao mesmo genset.
    fora_do_tipo = [e for e in especificos
                    if e not in casam_estereotipo(indice, padrao, especificos)]
    cond.append(condicao(
        not fora_do_tipo, 'ESTEREOTIPO_MISTURADO',
        f"{listar(fora_do_tipo)} nao e(sao) {ESTEREOTIPO_ESPERADO[padrao]}"))

    # O general de um padrão sortal precisa de um kind acima. O roleMixin é um
    # mixin: não fornece identidade e por isso não tem essa exigência.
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

    # Restrições do genset: é aqui que os quatro padrões se separam de verdade.
    # Vacuamente verdadeiras quando não há genset nenhum — a lacuna nesse caso
    # já é SEM_GENSET, e contar duas vezes distorceria a pontuação.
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
        # A partição do mixin é completa: todo cliente é individual ou empresarial.
        cond.append(condicao(
            not sem_complete, 'GENSET_SEM_COMPLETE',
            f"o genset {listar(sem_complete)} precisa ser complete",
            sem_complete))

        # Cada role precisa de um kind, e de kinds diferentes entre si: é isso
        # que faz o papel "atravessar" kinds e justifica o mixin.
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

        # Divergência PDF x arquivo de teste: no gabarito do enunciado a role
        # lista o roleMixin em specializes. Tratamos o PDF como fonte de verdade
        # e coagimos a árvore (ver coercao.py).
        sem_mixin = [r for r in especificos if geral not in pais(indice, r)]
        cond.append(condicao(
            not sem_mixin, 'ROLE_SEM_MIXIN_NO_PAI',
            f'{listar(sem_mixin)} nao lista(m) {geral} em specializes',
            sem_mixin))

    return cond


def construto_do_grupo(indice, geral, gensets, tipo_sem_genset='grupo'):
    # Quando existe genset, é ele que dá nome e linha à ocorrência: o padrão
    # está declarado ali. Sem genset, cai na classe geral.
    if gensets:
        return contrato.construto('genset', gensets[0]['nome'], gensets[0]['linha'])
    return contrato.construto(tipo_sem_genset, geral, linha(indice, geral))


# =============================================================================
# 5. SUBKIND, ROLE E PHASE
# =============================================================================
# Os três têm a mesma forma: uma classe geral com um kind acima, as específicas
# de mesmo estereótipo e um genset ligando tudo. Agrupar pelo pai faz cada
# padrão sair uma vez só.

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
        # Classes que a resolução de sobrecarga já reivindicou saem do grupo —
        # quem as reporta é a seção 7. Só elas: um segundo genset válido sob o
        # mesmo pai continua sendo verificado normalmente.
        especificas = [e for e in todas if e not in pulados['especificos']]
        if not especificas:
            continue

        gensets = gensets_do_grupo(indice, pai, especificas)

        # Condição de ESCOLHA (qual padrão o construto candidata) x condição de
        # FORMA (se ele está completo). Uma role sozinha sob um kind, sem
        # genset nenhum, é só uma declaração de role: não é uma tentativa do
        # padrão e não vira ocorrência. Sem isso, o Relator_Pattern.tonto
        # reportaria dois "Role Pattern" além do relator.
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
# Nestes três a escolha do padrão é o próprio estereótipo da classe: declarar
# "relator X" já é uma tentativa do Relator Pattern.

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


# A @mediation liga o relator a um papel. O roleMixin também vale: é
# anti-rígido e relacionalmente dependente, como a role.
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
# O genset é o construto sobrecarregado: aparece em quatro padrões com a mesma
# sintaxe e significados diferentes. Normalmente os estereótipos dos nomes
# resolvem a sobrecarga. Quando não resolvem — specifics com estereótipos
# misturados, ou general nunca declarado — nenhuma assinatura casa por inteiro:
# pontuamos os quatro padrões e reportamos o mais próximo, com os outros como
# candidatos. É a saída "por sobrecarregamento" que o enunciado pede.

def verificar_sobrecarga(indice):
    # 'reivindicados' diz o que a seção 7 assumiu para si: os específicos saem
    # dos grupos de especialização e o general sai da varredura de roleMixin,
    # para o mesmo construto não ser reportado duas vezes.
    resultados = []
    reivindicados = {'especificos': set(), 'gerais': set()}

    for g in indice['gensets']:
        declarados = [e for e in g['especificos'] if existe(indice, e)]
        estereotipos = sorted({estereotipo(indice, e) for e in declarados})
        misturado = len(estereotipos) > 1
        geral_oculto = not existe(indice, g['geral'])
        if not (misturado or geral_oculto):
            continue

        # A ambiguidade em si é uma lacuna, e vale para os quatro candidatos:
        # entra na conta de todos, para as pontuações serem comparáveis.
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

        # Desempate: proporção de condições atendidas e, se empatar, quantos
        # específicos têm mesmo o estereótipo do padrão. Sem o segundo critério,
        # um genset de role + phase empataria com Subkind, que não tem nenhum
        # subkind entre os específicos.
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
# Erro semântico puro, na linha das verificações estáticas da aula: "só um
# identificador por escopo" e "citar um nome exige que ele tenha sido
# declarado". Declarar cria a entrada; citar (specifics, specializes, destino
# de relação) exige que ela já exista.

# Sortais não-kind precisam de um pai sortal: é dele que vem a identidade.
SORTAIS_DEPENDENTES = ('subkind', 'phase', 'role', 'historicalRole')


def verificar_declaracoes(indice):
    erros = []

    for decl, primeira in indice['duplicadas']:
        erros.append(contrato.erro(
            decl['linha'],
            f"'{decl['nome']}' ja foi declarada na linha {primeira['linha']} deste pacote",
            'cada nome so pode ser declarado uma vez por pacote: renomeie ou remova'))

    # Nome citado e nunca declarado. Um dono por fato: este é o único lugar que
    # reporta ausência de declaração, para o mesmo nome não sair três vezes.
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

    # Um erro por nome, na primeira linha em que ele é citado: o mesmo
    # 'Documento' ausente não vira três erros só porque aparece em três lugares.
    vistos = set()
    for nome, onde, contexto in sorted(citacoes, key=lambda c: c[1]):
        if existe(indice, nome) or nome in vistos:
            continue
        vistos.add(nome)
        if indice['imports']:
            # O analisador trabalha um arquivo por vez: um nome declarado em
            # pacote importado é indistinguível de um nome inexistente. Os
            # modelos do professor têm versão monobloco justamente para isso.
            sugestao = (f"{nome} pode estar declarada em um dos pacotes importados "
                        f"({listar(sorted(set(indice['imports'])))}); a analise e feita "
                        f'arquivo a arquivo, entao use a versao monobloco do modelo')
        else:
            sugestao = f'declare a classe ou corrija a escrita de {nome}'
        erros.append(contrato.erro(
            onde,
            f"'{nome}' citado em {contexto} mas nunca declarado neste arquivo",
            sugestao))

    # Sortal dependente sem specializes: sem pai sortal não há de onde herdar o
    # princípio de identidade, e nenhum padrão pode se formar.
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
# Sobrecarga: a operação "verificar" muda de significado conforme o estereótipo,
# assim como o + muda conforme o tipo dos operandos.

def casar(indice):
    # A sobrecarga roda primeiro: ela reivindica os gensets que nenhum padrão
    # consegue reclamar sozinho, e os verificadores por estereótipo pulam esses
    # grupos para o mesmo genset não sair duas vezes.
    ambiguos, pulados = verificar_sobrecarga(indice)
    return (ambiguos
            + verificar_subkind(indice, pulados)
            + verificar_role(indice, pulados)
            + verificar_phase(indice, pulados)
            + verificar_rolemixin(indice, pulados)
            + verificar_relator(indice)
            + verificar_mode(indice))


def estereotipos_declarados(arvore):
    # nome da classe -> estereótipo, para o JSON da tabela de símbolos. O léxico
    # sozinho não sabe que 'Pessoa' é um kind: isso depende do construto.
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

    # A coerção vem DEPOIS da resolução de sobrecarga, indexada pelo padrão já
    # resolvido: a regra "genset de role com disjoint -> remover disjoint" não
    # pode valer para o RoleMixin, cujos specifics também são roles e que exige
    # disjoint. Ela corrige o nó da árvore e marca a lacuna como coagida; a
    # ocorrência continua incompleta, porque o relatório documenta o arquivo
    # como ele foi escrito.
    coercoes = coercao.aplicar(indice, ocorrencias)

    return contrato.resultado(
        completos=[o for o in ocorrencias if not o['faltando']],
        incompletos=[o for o in ocorrencias if o['faltando']],
        coercoes=coercoes,
        erros=erros,
    )
