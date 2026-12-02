# contrato.py - formas de dados compartilhadas pela fase semântica
#
# Este módulo é o acordo entre os três lados da fase semântica: o motor
# (semantico.py), a coerção (coercao.py) e a saída (relatorio.py). Ele não
# analisa nada: só guarda os construtores das formas trocadas entre eles e os
# códigos de lacuna, para que um erro de digitação não passe calado de um módulo
# para o outro.
#
# -----------------------------------------------------------------------------
# 1. CONDIÇÃO DE ESCOLHA x CONDIÇÃO DE FORMA
# -----------------------------------------------------------------------------
# Cada padrão é, na prática, a assinatura de um operador sobrecarregado:
#
#   - a condição de ESCOLHA decide se o construto é uma tentativa daquele padrão
#     (semantico.verificar_especializacao: existe genset ligando o grupo, ou há
#     ao menos dois irmãos do mesmo estereótipo; para relator, mode e roleMixin,
#     a escolha é o próprio estereótipo da classe);
#   - as condições de FORMA decidem se ele está completo
#     (semantico.condicoes_de e os verificadores da seção 6).
#
# A lacuna de uma condição de forma é identificada por um código de CODIGOS, e é
# por (padrão resolvido, código) que coercao.REGRAS indexa a correção — nunca
# pela forma bruta do construto. Sem isso a regra "genset de role com disjoint ->
# remover disjoint" também casaria com o RoleMixin Pattern, que exige disjoint.
#
# -----------------------------------------------------------------------------
# 2. ÍNDICE (semantico.py)
# -----------------------------------------------------------------------------
# As quatro consultas que qualquer condição pode chamar. Qualquer outra
# informação sai do próprio nó da árvore.
#
#   existe(indice, nome)      -> bool
#   estereotipo(indice, nome) -> str | None
#   pais(indice, nome)        -> list[str]
#   linha(indice, nome)       -> int | None
#
# -----------------------------------------------------------------------------
# 3. RESULTADO de semantico.analisar(arvore)
# -----------------------------------------------------------------------------
#   {
#     'completos':   [ocorrencia, ...],
#     'incompletos': [ocorrencia, ...],
#     'coercoes':    [coercao, ...],
#     'erros':       [erro, ...],
#   }
#
# Árvore vazia (erro que impediu o parse) devolve as quatro listas vazias.
#
# -----------------------------------------------------------------------------
# 4. OCORRÊNCIA
# -----------------------------------------------------------------------------
# Um padrão encontrado num construto. Completo = 'faltando' vazio.
# Ver ocorrencia() abaixo para os campos.

# =============================================================================
# CÓDIGOS DE FALTA
# =============================================================================
# Vocabulário compartilhado: padroes.py emite estes códigos, coercao.py decide
# quais têm correção e relatorio.py imprime a mensagem. Ficam aqui para que um
# erro de digitação não passe calado entre os três módulos.

CODIGOS = {
    # Especialização (Subkind, Role, Phase, RoleMixin)
    'SEM_KIND':                 'classe sem um kind acima na herança',
    'SEM_GENSET':               'especializações sem um genset que as agrupe',
    'POUCOS_ESPECIFICOS':       'o padrão exige pelo menos duas classes específicas',
    'ESTEREOTIPO_MISTURADO':    'os specifics não têm todos o mesmo estereótipo',
    'GENSET_SEM_DISJOINT':      "falta a restrição 'disjoint'",
    'GENSET_SEM_COMPLETE':      "falta a restrição 'complete'",
    'ROLE_COM_DISJOINT':        "'disjoint' não se aplica a roles",
    # RoleMixin
    'ROLEMIXIN_POUCAS_ROLES':   'o roleMixin precisa de pelo menos duas roles',
    'ROLEMIXIN_MESMO_KIND':     'as roles do roleMixin herdam do mesmo kind',
    'ROLE_SEM_MIXIN_NO_PAI':    'a role não lista o roleMixin em specializes',
    # Relator
    'RELATOR_POUCAS_MEDIACOES': 'o relator precisa de pelo menos duas @mediation',
    'RELATOR_MEDIA_NAO_ROLE':   'a @mediation aponta para uma classe que não é role',
    'RELATOR_SEM_MATERIAL':     'falta a @material entre as classes mediadas',
    # Mode
    'MODE_SEM_CHARACTERIZATION': 'o mode precisa de uma @characterization',
    'MODE_SEM_EXTERNAL':         'o mode precisa de uma @externalDependence',
    'ALVO_NAO_DECLARADO':        'a relação aponta para uma classe não declarada',
}

# Os quatro tipos de construto que o casador percorre. 'grupo' é o grupo de
# especialização: um pai mais os filhos de mesmo estereótipo que nenhum genset
# cobre — sem ele, as especializações sem genset nenhum nunca seriam visitadas.
CONSTRUTOS = ('genset', 'relator', 'mode', 'grupo')

# As consultas que semantico.py precisa expor para o catálogo funcionar.
CONSULTAS = ('existe', 'estereotipo', 'pais', 'linha')


# =============================================================================
# CONSTRUTORES
# =============================================================================
# Um construtor por forma, para que nenhum dos dois lados monte o dicionário na
# mão e invente um nome de campo.

def falta(codigo, mensagem, alvos=None, coagido=False):
    # Uma lacuna do padrão. 'coagido' vira True quando coercao.py conserta o nó;
    # a lacuna continua na lista, porque o relatório documenta o arquivo como
    # ele foi escrito, e a correção aparece na visão de coerções.
    #
    # 'alvos' é a lista de nomes que a coerção precisa alterar (o genset sem
    # 'disjoint', as roles sem o roleMixin no specializes). Sem ela a coerção
    # teria de adivinhar o nó a partir do texto da mensagem.
    return {'codigo': codigo, 'mensagem': mensagem,
            'alvos': alvos or [], 'coagido': coagido}


def construto(tipo, nome, linha):
    # O construto em que o padrão foi reconhecido. É ele que dá a linha
    # impressa no relatório: para os padrões baseados em genset, a linha do
    # genset, não a da classe.
    return {'tipo': tipo, 'nome': nome, 'linha': linha}


def ocorrencia(padrao, construto, ancora, classes, faltando, total, candidatos=None):
    # padrao     nome do padrão ('Subkind', 'Role', 'Phase', 'Relator', 'Mode',
    #            'RoleMixin')
    # construto  o dicionário de construto() acima
    # ancora     a classe que dá nome ao padrão (o kind, o relator, o mode...)
    # classes    as outras classes envolvidas, na ordem em que foram declaradas
    # faltando   lista de falta(); vazia = padrão completo
    # total      quantas condições de forma o padrão tem, para a pontuação k/n
    # candidatos outros padrões que casaram em parte, ordenados pela pontuação
    return {
        'padrao': padrao,
        'status': 'incompleto' if faltando else 'completo',
        'construto': construto,
        'ancora': ancora,
        'linha': construto['linha'],
        'classes': classes,
        'pontuacao': (total - len(faltando), total),
        'faltando': faltando,
        'candidatos': candidatos or [],
    }


def candidato(padrao, pontuacao, faltando):
    # Um padrão que casou em parte, quando a sobrecarga não se resolve: specifics
    # com estereótipos misturados, ou um general nunca declarado. É a saída "por
    # sobrecarregamento" que o enunciado pede.
    return {'padrao': padrao, 'pontuacao': pontuacao, 'faltando': faltando}


def coercao(linha, construto, codigo, descricao):
    # Uma correção escrita na árvore. 'descricao' conta o que foi inserido ou
    # removido, porque é isso que demonstra a técnica no relatório.
    return {
        'linha': linha,
        'construto': construto,
        'codigo': codigo,
        'descricao': descricao,
    }


def erro(linha, mensagem, sugestao):
    # Erro semântico puro: nenhum padrão candidato, ou nome citado e nunca
    # declarado. Mesmo formato dos erros sintáticos, para o relatório imprimir
    # os dois do mesmo jeito.
    return {'linha': linha, 'mensagem': mensagem, 'sugestao': sugestao}


def resultado(completos=None, incompletos=None, coercoes=None, erros=None):
    # A forma que main.py recebe e relatorio.py consome.
    return {
        'completos': completos or [],
        'incompletos': incompletos or [],
        'coercoes': coercoes or [],
        'erros': erros or [],
    }


# =============================================================================
# CONFERÊNCIA DO CONTRATO
# =============================================================================

def conferir_indice(modulo):
    # Confere que o módulo do índice expõe as quatro consultas combinadas.
    # Chamada nos testes, para a divergência aparecer de uma vez em vez de virar
    # um AttributeError no meio de uma condição.
    faltam = [nome for nome in CONSULTAS if not callable(getattr(modulo, nome, None))]
    if faltam:
        raise AttributeError(
            f"{modulo.__name__} nao expoe as consultas do contrato: {', '.join(faltam)}")
    return True


def conferir_regras(regras):
    # Confere a tabela de coerções: cada chave é (padrão, código), o código tem
    # de existir em CODIGOS e a correção tem de ser chamável. Pega o erro de
    # digitação no nome de um código antes de ele virar uma coerção que nunca
    # dispara — falha silenciosa, a pior de todas aqui.
    for chave, valor in regras.items():
        padrao, codigo = chave
        if codigo not in CODIGOS:
            raise ValueError(f'codigo de lacuna desconhecido em {padrao}: {codigo}')
        onde, corrigir = valor
        if onde not in ('genset', 'classe'):
            raise ValueError(f'alvo desconhecido na regra {chave}: {onde}')
        if not callable(corrigir):
            raise TypeError(f'a correcao da regra {chave} nao e chamavel')
    return True
