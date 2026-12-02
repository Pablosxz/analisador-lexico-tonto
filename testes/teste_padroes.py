# teste_padroes.py - teste de aceitacao da fase semantica
#
# Criterio objetivo de "funcionou", definido no planejamento: cada um dos seis
# arquivos *_Pattern.tonto do professor tem de produzir exatamente UMA ocorrencia
# do padrao correspondente, e a unica coercao esperada e a do RoleMixin.
#
# Python puro, sem dependencia nova: basta `python3 testes/teste_padroes.py`.

import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, 'src'))

import coercao
import contrato
import erros
import parser
import semantico
import tabela_simbolos

VALIDOS = os.path.join(RAIZ, 'exemplos', 'validos')
INVALIDOS = os.path.join(RAIZ, 'exemplos', 'invalidos')

PADROES = ['Subkind', 'Role', 'Phase', 'Relator', 'Mode', 'RoleMixin']

falhas = []


def conferir(condicao, descricao):
    if condicao:
        print(f'  ok   {descricao}')
    else:
        print(f'  FALHOU  {descricao}')
        falhas.append(descricao)


def analisar(caminho):
    # Cada arquivo comeca do zero: as listas de erro e a tabela de simbolos sao
    # globais dos modulos e acumulariam de um arquivo para o outro.
    erros.ERROS.clear()
    parser.ERROS_SINTATICOS.clear()
    tabela_simbolos.SIMBOLOS.clear()
    with open(caminho, encoding='utf-8') as arquivo:
        arvore = parser.analisar(arquivo.read())
    return arvore, semantico.analisar(arvore)


# =============================================================================
# 1. OS SEIS ARQUIVOS DE PADRAO
# =============================================================================

print('0. O contrato entre os modulos')
conferir(contrato.conferir_indice(semantico), 'semantico expoe as quatro consultas do indice')
conferir(contrato.conferir_regras(coercao.REGRAS), 'a tabela de coercoes usa codigos conhecidos')

print('\n1. Cada *_Pattern.tonto produz uma ocorrencia do seu padrao')
coercoes_dos_padroes = []
for padrao in PADROES:
    arvore, r = analisar(os.path.join(VALIDOS, f'{padrao}_Pattern.tonto'))
    ocorrencias = r['completos'] + r['incompletos']
    coercoes_dos_padroes += r['coercoes']

    conferir(len(parser.ERROS_SINTATICOS) == 0,
             f'{padrao}_Pattern: sem erro sintatico')
    conferir(len(ocorrencias) == 1,
             f'{padrao}_Pattern: exatamente 1 ocorrencia '
             f'(achou {len(ocorrencias)}: {[o["padrao"] for o in ocorrencias]})')
    conferir(bool(ocorrencias) and ocorrencias[0]['padrao'] == padrao,
             f'{padrao}_Pattern: a ocorrencia e do padrao {padrao}')
    conferir(len(r['erros']) == 0,
             f'{padrao}_Pattern: nenhum erro semantico '
             f'({[e["mensagem"] for e in r["erros"]]})')

    # Cinco dos seis sao completos. O RoleMixin e o caso de coercao: no PDF do
    # enunciado as roles listam o roleMixin em specializes, no arquivo de teste
    # do professor nao — o PDF e a fonte de verdade.
    if padrao == 'RoleMixin':
        conferir(len(r['incompletos']) == 1 and not r['completos'],
                 'RoleMixin_Pattern: ocorrencia incompleta (divergencia PDF x teste)')
        conferir(all(f['coagido'] for f in r['incompletos'][0]['faltando']),
                 'RoleMixin_Pattern: toda lacuna foi coagida')

        # Segunda passada sobre a arvore ja corrigida: a coercao tem de ter
        # pegado, e nada mais deve haver para corrigir.
        depois = semantico.analisar(arvore)
        conferir(len(depois['completos']) == 1 and not depois['coercoes'],
                 'RoleMixin_Pattern: apos a coercao a arvore casa o padrao completo')
    else:
        conferir(len(r['completos']) == 1,
                 f'{padrao}_Pattern: padrao completo')

print('\n2. A unica coercao nos seis arquivos e a do RoleMixin')
conferir(all(c['codigo'] == 'ROLE_SEM_MIXIN_NO_PAI' for c in coercoes_dos_padroes),
         'todas as coercoes sao ROLE_SEM_MIXIN_NO_PAI '
         f'({[c["codigo"] for c in coercoes_dos_padroes]})')
conferir(len(coercoes_dos_padroes) == 2,
         'duas coercoes, uma por role (Role_Name1 e Role_Name2) '
         f'(achou {len(coercoes_dos_padroes)})')


# =============================================================================
# 3. O ARQUIVO DE LACUNAS PROPOSITAIS
# =============================================================================

print('\n3. padroes_incompletos.tonto exercita uma lacuna de cada padrao')
_, r = analisar(os.path.join(INVALIDOS, 'padroes_incompletos.tonto'))
incompletos = r['incompletos']
for padrao in PADROES:
    conferir(any(o['padrao'] == padrao for o in incompletos),
             f'ha um {padrao} incompleto')
conferir(len([o for o in incompletos if o['candidatos']]) == 2,
         'dois construtos com candidatos por sobrecarga: specifics misturados e '
         f'general nao declarado (achou {len([o for o in incompletos if o["candidatos"]])})')
conferir(len(r['coercoes']) == 3,
         f"tres coercoes: disjoint inserido, disjoint removido e complete inserido "
         f"({[c['codigo'] for c in r['coercoes']]})")
conferir(len(r['erros']) == 1,
         f"um erro semantico: 'Documento' nunca declarado ({len(r['erros'])})")


# =============================================================================
# 3b. UM GENSET AMBIGUO NAO PODE APAGAR UM GENSET VALIDO IRMAO
# =============================================================================
# Dois gensets sob o MESMO general: um valido (phases) e um ambiguo (role +
# phase). A resolucao de sobrecarga reivindica so os especificos do ambiguo; se
# ela reivindicasse o general, o Phase Pattern valido sumiria da saida.

print('\n3b. Genset valido convive com genset ambiguo sob o mesmo general')
FONTE_IRMAOS = '''
package Irmaos

kind Pessoa
phase Crianca specializes Pessoa
phase Adulto specializes Pessoa
role Cliente specializes Pessoa
phase Aposentado specializes Pessoa

disjoint complete genset Fases {
    general Pessoa
    specifics Crianca, Adulto
}

disjoint genset Misturado {
    general Pessoa
    specifics Cliente, Aposentado
}
'''
parser.ERROS_SINTATICOS.clear()
r = semantico.analisar(parser.analisar(FONTE_IRMAOS))
conferir(any(o['padrao'] == 'Phase' and o['construto']['nome'] == 'Fases'
             for o in r['completos']),
         'o genset Fases continua sendo reportado como Phase completo')
conferir(any(o['construto']['nome'] == 'Misturado' and o['candidatos']
             for o in r['incompletos']),
         'o genset Misturado sai como incompleto com candidatos')


# =============================================================================
# 4. ARQUIVOS DE DOMINIO E ARQUIVOS INVALIDOS
# =============================================================================

print('\n4. Arquivos de dominio e invalidos nao quebram a analise')
for nome in ['Hospital', 'Pizzaria_MONO', 'TDAH', 'alergiaalimentar', 'varios_pacotes']:
    try:
        _, r = analisar(os.path.join(VALIDOS, f'{nome}.tonto'))
        conferir(True, f'{nome}: analisou ({len(r["completos"])} completos, '
                       f'{len(r["incompletos"])} incompletos, {len(r["coercoes"])} coercoes)')
    except Exception as e:  # noqa: BLE001 - o teste existe para pegar qualquer quebra
        conferir(False, f'{nome}: excecao {type(e).__name__}: {e}')

# Os gensets de role do Hospital e da Pizzaria sao 'disjoint complete', e
# disjoint nao se aplica a roles: tem de virar coercao em arquivo real.
_, r = analisar(os.path.join(VALIDOS, 'Hospital.tonto'))
conferir(any(c['codigo'] == 'ROLE_COM_DISJOINT' for c in r['coercoes']),
         'Hospital: genset de role com disjoint foi coagido')

for nome in ['nomes_invalidos', 'simbolos_invalidos', 'sintaxe_invalida']:
    try:
        _, r = analisar(os.path.join(INVALIDOS, f'{nome}.tonto'))
        reportou = bool(parser.ERROS_SINTATICOS) or bool(erros.ERROS)
        conferir(reportou, f'{nome}: erro reportado, sem excecao')
    except Exception as e:  # noqa: BLE001
        conferir(False, f'{nome}: excecao {type(e).__name__}: {e}')


# =============================================================================
# RESULTADO
# =============================================================================

print()
if falhas:
    print(f'{len(falhas)} verificacao(oes) falharam:')
    for f in falhas:
        print(f'  - {f}')
    sys.exit(1)
print('todas as verificacoes passaram')
