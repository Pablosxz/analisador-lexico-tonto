# contrato.py - formas de dados compartilhadas pela fase semântica
# Acordo entre o motor (semantico.py), a coerção (coercao.py) e a saída
# (relatorio.py): só os construtores das formas trocadas e os códigos de lacuna.
#
# semantico.analisar(arvore) devolve resultado(), com as quatro listas; árvore
# vazia devolve as quatro vazias. Uma ocorrência é um padrão encontrado num
# construto, e está completa quando 'faltando' está vazio.
#
# Consultas do índice que qualquer condição pode chamar:
#   existe(indice, nome)      -> bool
#   estereotipo(indice, nome) -> str | None
#   pais(indice, nome)        -> list[str]
#   linha(indice, nome)       -> int | None

# =============================================================================
# CÓDIGOS DE FALTA
# =============================================================================
# Vocabulário compartilhado: semantico.py emite estes códigos, coercao.py decide
# quais têm correção e relatorio.py imprime a mensagem.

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

# Os construtos que o casador percorre. 'grupo' é o grupo de especialização:
# um pai mais os filhos de mesmo estereótipo que nenhum genset cobre.
CONSTRUTOS = ('genset', 'relator', 'mode', 'grupo')

# As consultas que semantico.py precisa expor para o catálogo funcionar.
CONSULTAS = ('existe', 'estereotipo', 'pais', 'linha')


# =============================================================================
# CONSTRUTORES
# =============================================================================
# Um construtor por forma, para ninguém montar o dicionário na mão.

def falta(codigo, mensagem, alvos=None, coagido=False):
    # Uma lacuna do padrão. 'coagido' vira True quando coercao.py conserta o nó,
    # mas a lacuna continua na lista: o relatório documenta o arquivo como ele
    # foi escrito. 'alvos' são os nomes que a coerção precisa alterar.
    return {'codigo': codigo, 'mensagem': mensagem,
            'alvos': alvos or [], 'coagido': coagido}


def construto(tipo, nome, linha):
    # Onde o padrão foi reconhecido, e de onde sai a linha impressa: nos padrões
    # de genset, a linha do genset, não a da classe.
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
    # Um padrão que casou em parte, quando a sobrecarga não se resolve.
    return {'padrao': padrao, 'pontuacao': pontuacao, 'faltando': faltando}


def coercao(linha, construto, codigo, descricao):
    # Uma correção escrita na árvore; 'descricao' conta o que mudou.
    return {
        'linha': linha,
        'construto': construto,
        'codigo': codigo,
        'descricao': descricao,
    }


def erro(linha, mensagem, sugestao):
    # Erro semântico puro, no mesmo formato dos erros sintáticos.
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
    # Chamada nos testes: a divergência aparece de uma vez, em vez de virar um
    # AttributeError no meio de uma condição.
    faltam = [nome for nome in CONSULTAS if not callable(getattr(modulo, nome, None))]
    if faltam:
        raise AttributeError(
            f"{modulo.__name__} nao expoe as consultas do contrato: {', '.join(faltam)}")
    return True


def conferir_regras(regras):
    # Pega o erro de digitação num código antes de ele virar uma coerção que
    # nunca dispara.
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
