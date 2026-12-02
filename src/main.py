import sys, os, json
import especificacao as esp
import lexer
import erros
import tabela_simbolos
import relatorio
import parser   # analisador sintatico
import semantico  # analisador semantico

SUCESSO = 0
ERRO_COMPILACAO = 1
ERRO_DE_USO = 2

ARQUIVO_SAIDA = os.path.join('saida', 'tabela_simbolos.json')

# Mantemos a sua função original, mas renomeada para deixar claro seu propósito
def analisar_lexico(entrada):
    analisador = lexer.construir()
    analisador.input(entrada)
    encontrados = []

    for token in analisador:
        coluna = lexer.encontrar_coluna(entrada, token)
        encontrados.append((token.lineno, coluna, token.type, token.value))

        if token.type in esp.CATEGORIAS:
            tabela_simbolos.registrar(token.value, token.type, token.lineno, coluna)

    return encontrados

def ler_entrada(caminho):
    try:
        with open(caminho, encoding='utf-8') as arquivo:
            return arquivo.read()
    except FileNotFoundError:
        print(f'erro: arquivo nao encontrado: {caminho}')
    except UnicodeDecodeError:
        print(f'erro: {caminho} nao esta em UTF-8')
    return None

def exportar_tabela(arvore):
    # A tabela de simbolos do lexico mais o estereotipo que a fase semantica
    # descobriu na arvore. Gravar e responsabilidade do main: so ele le e
    # escreve arquivo.
    os.makedirs(os.path.dirname(ARQUIVO_SAIDA), exist_ok=True)
    simbolos = tabela_simbolos.serializar(semantico.estereotipos_declarados(arvore))
    with open(ARQUIVO_SAIDA, 'w', encoding='utf-8') as arquivo:
        json.dump(simbolos, arquivo, ensure_ascii=False, indent=2)
    relatorio.mostrar_exportacao(ARQUIVO_SAIDA)

def main():
    # Espera exatamente um argumento: o caminho do arquivo .tonto
    if len(sys.argv) != 2:
        print('uso: python src/main.py <arquivo.tonto>')
        return ERRO_DE_USO

    entrada = ler_entrada(sys.argv[1])
    if entrada is None:
        return ERRO_DE_USO

    # 1. Análise Léxica (extrai tokens e popula a tabela de símbolos)
    tokens = analisar_lexico(entrada)

    # 2. Análise Sintática (constrói a árvore e captura erros de sintaxe)
    arvore_ontologia = parser.analisar(entrada)

    # 3. Análise Semântica (casa os padrões de projeto sobre a árvore).
    # Sem árvore — um erro de sintaxe impediu a análise — as quatro listas
    # voltam vazias e a fase simplesmente não tem o que verificar.
    resultado_semantico = semantico.analisar(arvore_ontologia)

    # 4. Relatórios Léxicos
    relatorio.mostrar_visao_analitica(tokens)
    print()
    relatorio.mostrar_tabela_sintese()
    print()
    relatorio.mostrar_erros()
    print()

    # 5. Relatórios Sintáticos
    if arvore_ontologia:
        relatorio.mostrar_sintese_sintatica(arvore_ontologia)
        print()
    relatorio.mostrar_erros_sintaticos(parser.ERROS_SINTATICOS)
    print()

    # 6. Relatórios Semânticos
    relatorio.mostrar_semantica(resultado_semantico)
    print()

    # 7. Tabela de símbolos em JSON
    exportar_tabela(arvore_ontologia)

    # Verifica se houve falha em qualquer uma das fases. Padrão incompleto NÃO
    # é falha de compilação: o enunciado pede que ele apareça no relatório, e a
    # coerção existe justamente para a análise seguir.
    houve_erro_lexico = len(erros.ERROS) > 0
    houve_erro_sintatico = len(parser.ERROS_SINTATICOS) > 0
    houve_erro_semantico = len(resultado_semantico['erros']) > 0

    if houve_erro_lexico or houve_erro_sintatico or houve_erro_semantico:
        return ERRO_COMPILACAO

    return SUCESSO

if __name__ == '__main__':
    sys.exit(main())
