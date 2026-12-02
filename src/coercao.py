# coercao.py - tratamento de erros por coerção
# Como na aula, o verificador insere a correção na árvore e a análise continua.
#
# CRITÉRIO: coage quando a correção é determinada pela especificação da
# linguagem ("disjoint é obrigatório para fases"); não coage quando exigiria
# inventar uma classe ou relação que a pessoa não escreveu.
#
# A tabela é indexada pelo padrão JÁ RESOLVIDO, nunca pela forma bruta do
# construto: senão "genset de role com disjoint -> remover disjoint" casaria
# também com o RoleMixin, que exige disjoint.

import contrato


# =============================================================================
# 1. AS CORREÇÕES
# =============================================================================
# Cada função altera o nó e devolve a descrição do que fez, ou None se não havia
# o que corrigir.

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
    # roleMixin, mas o specializes da role não o lista.
    mixin = ocorrencia['ancora']
    if mixin in no['pais']:
        return None
    no['pais'].append(mixin)
    return f"{mixin} acrescentado ao specializes de {no['nome']}"


# =============================================================================
# 2. A TABELA
# =============================================================================
# (padrão resolvido, código da lacuna) -> (onde achar o nó, o que fazer).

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
    # Corrige na árvore as lacunas que têm regra, marca cada uma como coagida e
    # devolve o registro das correções.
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
