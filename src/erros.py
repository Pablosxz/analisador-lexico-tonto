# erros.py - registro dos erros lexicos encontrados na analise.

# Lista de erros encontrados. Cada item: {'linha', 'coluna', 'lexema'}.
ERROS = []

def registrar(lexema, linha, coluna):
    # Chamada pelo t_error do lexer quando nenhum padrao casa com o caractere.
    # O arquivo e varrido duas vezes (fase lexica e parser), entao o mesmo erro
    # chega aqui duas vezes e so deve ser reportado uma.
    erro = {
        'linha': linha,
        'coluna': coluna,
        'lexema': lexema,
    }
    if erro not in ERROS:
        ERROS.append(erro)
