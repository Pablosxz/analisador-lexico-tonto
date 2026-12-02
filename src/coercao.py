# coercao.py - tratamento de erros por coerção
#
# A aula de análise semântica diz que o verificador de tipos "pode inserir uma
# conversão explícita na árvore sintática": em 2 * 3.14 o inteiro é convertido
# em ponto flutuante, e a análise continua. É literalmente o que este módulo
# faz. Quando um padrão está quase formado e falta apenas uma restrição que a
# própria especificação da linguagem torna obrigatória, escrevemos a restrição
# no nó da árvore, registramos a correção e seguimos analisando.
#
# CRITÉRIO: coagimos quando a correção é determinada pela especificação da
# linguagem — "disjoint é obrigatório para fases" não depende do domínio
# modelado. Não coagimos quando a correção exigiria inventar uma classe ou uma
# relação que a pessoa não escreveu (um relator com uma só @mediation, um mode
# sem @externalDependence): aí o analisador reporta e deixa a decisão com ela.
# Essa distinção é o que separa coerção de chute.
#
# A ORDEM IMPORTA: a coerção roda depois da resolução de sobrecarga e é indexada
# pelo PADRÃO JÁ RESOLVIDO, nunca pela forma bruta do construto. Sem isso a
# regra "genset de role com disjoint -> remover disjoint" também casaria com o
# RoleMixin Pattern, cujos specifics também são roles e que exige disjoint — o
# analisador estragaria o próprio arquivo de teste do professor.

import contrato


# =============================================================================
# 1. AS CORREÇÕES
# =============================================================================
# Cada função recebe o nó a corrigir e devolve a descrição do que fez, porque é
# a descrição que demonstra a técnica no relatório.

def _inserir_disjoint(no, _ocorrencia, _indice):
    if no['disjoint']:
        return None
    no['disjoint'] = True
    return f"'disjoint' inserido no genset {no['nome']}"


def _remover_disjoint(no, _ocorrencia, _indice):
    if not no['disjoint']:
        return None
    no['disjoint'] = False
    return f"'disjoint' removido do genset {no['nome']}"


def _inserir_complete(no, _ocorrencia, _indice):
    if no['complete']:
        return None
    no['complete'] = True
    return f"'complete' inserido no genset {no['nome']}"


def _inserir_pai(no, ocorrencia, _indice):
    # Especialização implícita: o genset diz que a role é específica do
    # roleMixin, mas o specializes da role não o lista (divergência entre o PDF
    # do enunciado e o arquivo de teste do professor; o PDF é a fonte de
    # verdade). Acrescentamos o pai no nó da classe.
    mixin = ocorrencia['ancora']
    if mixin in no['pais']:
        return None
    no['pais'].append(mixin)
    return f"{mixin} acrescentado ao specializes de {no['nome']}"


# =============================================================================
# 2. A TABELA
# =============================================================================
# Chave: (padrão já resolvido, código da lacuna). Valor: (onde está o nó, o que
# fazer). 'genset' e 'classe' dizem em que parte do índice procurar o alvo.

REGRAS = {
    ('Subkind',   'GENSET_SEM_DISJOINT'):  ('genset', _inserir_disjoint),
    ('Phase',     'GENSET_SEM_DISJOINT'):  ('genset', _inserir_disjoint),
    ('RoleMixin', 'GENSET_SEM_DISJOINT'):  ('genset', _inserir_disjoint),
    ('Role',      'ROLE_COM_DISJOINT'):    ('genset', _remover_disjoint),
    ('RoleMixin', 'GENSET_SEM_COMPLETE'):  ('genset', _inserir_complete),
    ('RoleMixin', 'ROLE_SEM_MIXIN_NO_PAI'): ('classe', _inserir_pai),
}


def _buscar(indice, onde, nome):
    if onde == 'classe':
        return indice['classes'].get(nome)
    return next((g for g in indice['gensets'] if g['nome'] == nome), None)


# =============================================================================
# 3. APLICAÇÃO
# =============================================================================

def aplicar(indice, ocorrencias):
    # Percorre as lacunas de cada ocorrência, corrige na árvore as que têm
    # regra, marca a lacuna como coagida e devolve o registro das correções.
    coercoes = []
    for ocorrencia in ocorrencias:
        for falta in ocorrencia['faltando']:
            regra = REGRAS.get((ocorrencia['padrao'], falta['codigo']))
            if regra is None:
                continue
            onde, corrigir = regra
            for alvo in falta['alvos']:
                no = _buscar(indice, onde, alvo)
                if no is None:
                    continue
                descricao = corrigir(no, ocorrencia, indice)
                if descricao is None:
                    continue
                falta['coagido'] = True
                coercoes.append(contrato.coercao(
                    ocorrencia['linha'], ocorrencia['construto'],
                    falta['codigo'], descricao))
    return coercoes
