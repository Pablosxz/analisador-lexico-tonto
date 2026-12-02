# analisador-lexico-tonto

Analisador léxico para a **Textual Ontology Language (TONTO)**, desenvolvido para a
disciplina de Compiladores da Universidade Federal Rural do Semi-Árido (UFERSA), 
sob orientação do professor Patrício de Alencar Silva.

O analisador lê um arquivo `.tonto` e executa as três fases do front-end: o
**léxico** reconhece os lexemas e produz a relação analítica dos tokens com linha e
coluna, mais a tabela de síntese por categoria; o **sintático** verifica a gramática
e monta a árvore com os pacotes e declarações; o **semântico** valida sobre essa
árvore os **padrões de projeto de ontologias** (Subkind, Role, Phase, Relator, Mode
e RoleMixin), separando os padrões completos dos incompletos e corrigindo por
**coerção** as lacunas que a especificação da linguagem determina. Erros de qualquer
fase são reportados com a localização exata e uma sugestão, sem interromper a
análise. A tabela de símbolos completa é gravada em JSON.

## Sumário

- [Objetivos](#objetivos)
- [Tecnologias utilizadas](#tecnologias-utilizadas)
- [Tutorial de execução](#tutorial-de-execução)
  - [Instalação das dependências](#instalação-das-dependências)
  - [Execução](#execução)
- [Estrutura do projeto](#estrutura-do-projeto)
- [Análise léxica](#análise-léxica)
  - [Tokens reconhecidos](#tokens-reconhecidos)
  - [Convenções de nomes](#convenções-de-nomes)
  - [Visão analítica](#visão-analítica)
  - [Tabela de síntese](#tabela-de-síntese)
  - [Tabela de símbolos em JSON](#tabela-de-símbolos-em-json)
  - [Tratamento de erros léxicos](#tratamento-de-erros-léxicos)
- [Análise sintática](#análise-sintática)
  - [Construções reconhecidas](#construções-reconhecidas)
  - [Decisões de projeto](#decisões-de-projeto)
  - [Conflito shift/reduce](#conflito-shiftreduce)
  - [Tratamento de erros sintáticos](#tratamento-de-erros-sintáticos)
- [Análise semântica](#análise-semântica)
  - [Os seis padrões validados](#os-seis-padrões-validados)
  - [Sobrecarga: um construto, quatro significados](#sobrecarga-um-construto-quatro-significados)
  - [Padrões incompletos por sobrecarregamento](#padrões-incompletos-por-sobrecarregamento)
  - [Tratamento de erros por coerção](#tratamento-de-erros-por-coerção)
  - [Saída da análise semântica](#saída-da-análise-semântica)
  - [Erros semânticos](#erros-semânticos)
  - [Premissas assumidas](#premissas-assumidas)
  - [Limites conhecidos](#limites-conhecidos)
  - [Teste de aceitação](#teste-de-aceitação)
- [Sobre a implementação](#sobre-a-implementação)
  - [De expressão regular a analisador](#de-expressão-regular-a-analisador)
  - [Ordem das regras](#ordem-das-regras)
  - [Por que uma regra só para nomes](#por-que-uma-regra-só-para-nomes)
  - [Implementação da tabela de símbolos](#implementação-da-tabela-de-símbolos)
- [Autores](#autores)
- [Referências](#referências)

## Objetivos

O projeto tem como objetivo dar suporte à análise de corretude de uma ontologia
especificada textualmente com a linguagem TONTO, reconhecendo:

- estereótipos de classe, como `kind`, `role`, `phase` e `category`;
- estereótipos de relação, como `componentOf`, `mediation` e `material`;
- palavras reservadas da linguagem, como `package`, `import` e `genset`;
- símbolos especiais, incluindo os operadores de relação `<>--`, `--<>` e `<o>--`;
- nomes de classe, de relação e de instância, segundo as convenções da linguagem;
- tipos de dados nativos e novos tipos definidos pelo usuário;
- meta-atributos, como `ordered`, `const` e `derived`.

## Tecnologias utilizadas

| Tecnologia | Versão | Finalidade |
| --- | --- | --- |
| Python | 3.10 ou superior | linguagem de implementação |
| PLY (Python Lex-Yacc) | 3.11 | geração dos analisadores léxico (lex) e sintático (yacc) |

O PLY é a implementação em Python das ferramentas LEX e YACC. A partir das expressões
regulares declaradas no projeto, ele constrói o autômato finito que reconhece os
tokens da linguagem.

## Tutorial de execução

### Instalação das dependências

Clonar o repositório e entrar no diretório do projeto:

```bash
git clone https://github.com/Pablosxz/analisador-lexico-tonto.git
cd analisador-lexico-tonto
```

Criar e ativar um ambiente virtual:

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux e macOS
python3 -m venv venv
source venv/bin/activate
```

Instalar as dependências:

```bash
pip install -r requirements.txt
```

### Execução

O programa recebe como argumento o caminho do arquivo a ser analisado:

```bash
python src/main.py exemplos/validos/Hospital.tonto
```

O programa termina com código de saída `0` quando nenhum erro é encontrado, `1`
quando há erro léxico, sintático ou semântico, e `2` em caso de erro de uso, como
arquivo inexistente. Padrão de projeto incompleto não é erro: ele é reportado e o
código de saída continua `0`.

O teste de aceitação da fase semântica roda sem argumento:

```bash
python3 testes/teste_padroes.py
```

## Estrutura do projeto

```
analisador-lexico-tonto/
├── exemplos/
│   ├── validos/                 Arquivos .tonto corretos
│   └── invalidos/               Arquivos .tonto com erros propositais
├── src/
│   ├── especificacao.py         Palavras da linguagem e categorias de token
│   ├── lexer.py                 Regras léxicas, linha e coluna
│   ├── parser.py                Gramática LALR(1), árvore e modo pânico
│   ├── contrato.py              Formas de dados compartilhadas pela fase semântica
│   ├── semantico.py             Índice do modelo e casamento dos padrões
│   ├── coercao.py               Correções escritas na árvore
│   ├── erros.py                 Registro dos erros léxicos encontrados
│   ├── tabela_simbolos.py       Registro dos nomes encontrados
│   ├── relatorio.py             Impressão das saídas
│   └── main.py                  Programa principal
├── testes/
│   └── teste_padroes.py         Teste de aceitação da fase semântica
├── saida/                       tabela_simbolos.json (gerado a cada execução)
├── requirements.txt
└── README.md
```

Cada módulo tem uma responsabilidade única. O `lexer.py` reconhece, o `parser.py`
monta a árvore, o `semantico.py` casa os padrões, o `coercao.py` corrige, o
`erros.py` acumula, a `tabela_simbolos.py` registra, o `relatorio.py` imprime e o
`main.py` orquestra. Nenhum módulo imprime fora do `relatorio.py`, e nenhum lê ou
escreve arquivo fora do `main.py`.

## Análise léxica

### Tokens reconhecidos

| Token | Descrição | Exemplo |
| --- | --- | --- |
| `EST_CLASSE` | estereótipo de classe | `kind`, `role`, `phase` |
| `EST_RELACAO` | estereótipo de relação | `componentOf`, `mediation` |
| `PACKAGE`, `IMPORT`, `GENSET`... | palavra reservada, um token para cada | `package`, `import`, `datatype` |
| `NATUREZA` | natureza ontológica, usada após `of` | `functional-complexes`, `relators` |
| `TIPO_NATIVO` | tipo de dado nativo | `string`, `number`, `date` |
| `META_ATRIBUTO` | meta-atributo de atributo | `ordered`, `const` |
| `NOME_CLASSE` | nome de classe | `Person`, `Second_Baptist_Church` |
| `NOME_RELACAO` | nome de relação | `hasParent`, `is_part_of` |
| `NOME_INSTANCIA` | nome de instância | `Planeta1`, `pizza03` |
| `NOVO_TIPO` | novo tipo de dado | `CPFDataType` |
| `INTEIRO` | inteiro de cardinalidade | `1`, `2` |
| `ABRE_CHAVE` `FECHA_CHAVE` | delimitadores de bloco | `{` `}` |
| `ABRE_PAR` `FECHA_PAR` | parênteses | `(` `)` |
| `ABRE_COL` `FECHA_COL` | colchetes de cardinalidade | `[` `]` |
| `INTERVALO` | intervalo de cardinalidade | `..` |
| `AGREG_ESQ` `AGREG_DIR` | agregação | `<>--` `--<>` |
| `COMPOSICAO` | composição | `<o>--` |
| `CONECTOR` | conector de relação comum | `--` |
| `ASTERISCO` | cardinalidade ilimitada | `*` |
| `ARROBA` | prefixo de estereótipo de relação | `@` |
| `DOIS_PONTOS` | tipo de atributo | `:` |
| `VIRGULA` | separador de itens | `,` |

Cada palavra reservada tem um token próprio porque o analisador sintático precisa
diferenciá-las: `package` e `genset`, por exemplo, iniciam construções diferentes.

### Convenções de nomes

Todo nome é reconhecido por uma única expressão regular,
`[A-Za-z][A-Za-z0-9]*([_-][A-Za-z0-9]+)*_?`, e a categoria é decidida depois pela
função `classificar_nome`, nesta ordem:

| Condição | Token | Exemplo |
| --- | --- | --- |
| é uma palavra da linguagem | token da palavra | `kind`, `package` |
| só letras e termina em `DataType` | `NOVO_TIPO` | `CPFDataType` |
| termina em número | `NOME_INSTANCIA` | `Planeta1`, `pizza03` |
| começa com maiúscula | `NOME_CLASSE` | `Person`, `Second_Baptist_Church` |
| começa com minúscula | `NOME_RELACAO` | `hasParent`, `is_part_of` |

### Visão analítica

A primeira visualização relaciona todos os tokens encontrados, com a linha e a
coluna de sua localização no código-fonte:

```
VISAO ANALITICA
 LINHA   COL  TOKEN            LEXEMA
     1     1  RESERVADA        package
     1     9  NOME_CLASSE      Hospital
     3     1  EST_CLASSE       kind
     3     6  NOME_CLASSE      Unidade_Basica_De_Saude
     4     1  EST_CLASSE       kind
     4     6  NOME_CLASSE      Pessoa
     4    13  ABRE_CHAVE       {
     5     5  NOME_RELACAO     nome
     5    10  DOIS_PONTOS      :
     5    12  TIPO_NATIVO      string
     5    19  ABRE_COL         [
     5    20  INTEIRO          1
```

A coluna é calculada a partir da posição absoluta do lexema no arquivo, medindo a
distância até a última quebra de linha anterior. Esse cálculo não depende de nenhum
contador acumulado, de modo que a coluna permanece correta mesmo após a recuperação
de um erro léxico.

### Tabela de síntese

A segunda visualização apresenta as quantidades por categoria, distinguindo o
número de nomes distintos do número total de ocorrências:

```
TABELA DE SINTESE
CATEGORIA                    DISTINTOS  OCORRENCIAS
Estereotipos de classe               4           15
Estereotipos de relacao              2           15
Palavras reservadas                  9           30
Tipos nativos                        3            6
Meta-atributos                       0            0
Classes                             23           63
Relacoes                            17           17
Instancias                          23           23
Novos tipos de dado                  0            0
```

As contagens são obtidas da tabela de símbolos, que registra cada lexema junto de
sua categoria e da lista de todas as suas ocorrências no arquivo.

### Tabela de símbolos em JSON

Além das duas visualizações impressas no terminal, cada execução grava a tabela de
símbolos completa em `saida/tabela_simbolos.json`, agrupada por lexema:

```json
[
  {
    "lexema": "kind",
    "categoria": "EST_CLASSE",
    "ocorrencias": [
      { "linha": 3, "coluna": 1 },
      { "linha": 4, "coluna": 1 },
      { "linha": 10, "coluna": 1 }
    ]
  }
]
```

O arquivo é reconstruído a cada execução: `tabela_simbolos.serializar()` converte o
dicionário interno em uma estrutura serializável e o `main.py` a grava em disco.
Serve como saída estruturada para uso por outra ferramenta, como uma fase futura de
análise sintática, que precisaria justamente da lista de tokens com suas posições.

Para o arquivo `Hospital.tonto`, o JSON gerado contém 81 lexemas distintos.

### Tratamento de erros léxicos

Um erro léxico ocorre quando um caractere da entrada não pertence a nenhum padrão
da linguagem. Nesse caso o analisador **não interrompe a análise**: registra a
ocorrência com sua posição exata, avança um caractere e prossegue. Uma única
execução reporta, portanto, todos os problemas do arquivo, e não apenas o primeiro.

A recuperação é feita pela regra `t_error` do `lexer.py`, que calcula a coluna e
delega o registro ao módulo `erros.py`. Este acumula as ocorrências em uma lista,
sem imprimir nada: a exibição fica a cargo do `relatorio.py`, ao final da análise.

Exemplo de saída para um arquivo com quatro construções inválidas:

```
ERROS LEXICOS (5)
  Erro lexico: simbolo nao reconhecido '_' na linha 2, coluna 6
  Erro lexico: simbolo nao reconhecido ';' na linha 3, coluna 12
  Erro lexico: simbolo nao reconhecido '=' na linha 4, coluna 6
  Erro lexico: simbolo nao reconhecido 'Ó' na linha 5, coluna 6
  Erro lexico: simbolo nao reconhecido 'ã' na linha 5, coluna 9
```

O último caso ilustra o comportamento da recuperação: o nome `Órgão` produz duas
ocorrências, uma para cada letra acentuada, porque o analisador retoma a leitura
no caractere seguinte a cada falha.

Havendo ao menos um erro léxico, o programa encerra com código de saída `1`.

## Análise sintática

O analisador sintático (`src/parser.py`) é gerado pelo módulo `yacc` do PLY, que
constrói um analisador ascendente LALR(1), o mesmo método do Bison. Cada regra da
gramática é uma função `p_...`: a regra fica na docstring e o corpo é executado
quando o PLY reduz aquela regra. O resultado da análise de um arquivo é uma lista
com os pacotes e as declarações de cada um, usada pelas saídas.

### Construções reconhecidas

| Construção | Exemplo |
| --- | --- |
| Pacotes e importação | `import Pessoa` e `package Hospital` (um ou mais por arquivo) |
| Classe | `role Medico specializes Pessoa { especialidade : Especialidade }` |
| Classe enumerada | `enum Especialidade { Pediatra01, Dentista02 }` |
| Tipo de dado complexo | `datatype Telefone { ddd : number numero : string }` |
| Relação interna (dentro da classe) | `@mediation [1..*] -- [1] Paciente` |
| Relação externa | `@material relation Paciente [1..*] -- consulta -- [1..*] Medico` |
| Conjunto de generalização | `disjoint complete genset Fases { general Pessoa specifics Crianca, Adulto }` |

<details>
<summary>Gramática completa</summary>

```text
ontologia         → ontologia pacote | pacote
pacote            → lista_imports PACKAGE nome conteudo
lista_imports     → lista_imports importacao | vazio
importacao        → IMPORT nome
conteudo          → conteudo elemento | vazio
elemento          → classe | enum_decl | datatype_decl | genset_decl
                  | relacao_externa | error

classe            → EST_CLASSE nome natureza heranca corpo_classe
natureza          → OF lista_naturezas | vazio
lista_naturezas   → lista_naturezas VIRGULA NATUREZA | NATUREZA
heranca           → SPECIALIZES lista_nomes | vazio
lista_nomes       → lista_nomes VIRGULA nome | nome
corpo_classe      → ABRE_CHAVE membros FECHA_CHAVE | vazio
membros           → membros membro | vazio
membro            → atributo | relacao_interna

atributo          → nome DOIS_PONTOS tipo cardinalidade_opc meta_opc
tipo              → TIPO_NATIVO | nome
cardinalidade     → ABRE_COL limite FECHA_COL
                  | ABRE_COL limite INTERVALO limite FECHA_COL
limite            → INTEIRO | ASTERISCO
cardinalidade_opc → cardinalidade | vazio
meta_opc          → ABRE_CHAVE lista_meta FECHA_CHAVE | vazio
lista_meta        → lista_meta VIRGULA META_ATRIBUTO | META_ATRIBUTO

enum_decl         → ENUM nome ABRE_CHAVE valores_enum FECHA_CHAVE
valores_enum      → valores_enum VIRGULA nome | nome

datatype_decl     → DATATYPE nome heranca_tipo corpo_datatype
heranca_tipo      → SPECIALIZES tipo | vazio
corpo_datatype    → ABRE_CHAVE atributos FECHA_CHAVE | vazio
atributos         → atributos atributo | vazio

genset_decl       → restricoes GENSET nome ABRE_CHAVE GENERAL nome
                    SPECIFICS lista_nomes FECHA_CHAVE
restricoes        → DISJOINT COMPLETE | DISJOINT | COMPLETE | vazio

relacao_externa   → estereotipo_rel RELATION nome dados_relacao
relacao_interna   → estereotipo_rel dados_relacao
estereotipo_rel   → ARROBA EST_RELACAO | vazio
dados_relacao     → cardinalidade_opc ligacao cardinalidade nome
ligacao           → tipo_ligacao | CONECTOR nome CONECTOR | AGREG_ESQ nome CONECTOR
tipo_ligacao      → CONECTOR | AGREG_ESQ | AGREG_DIR

nome              → NOME_CLASSE | NOME_RELACAO | NOME_INSTANCIA | NOVO_TIPO
```

</details>

### Decisões de projeto

- **Vários pacotes no mesmo arquivo.** Cada pacote tem os seus `import` antes do
  `package`, e um arquivo pode ter um ou mais pacotes. Assim, uma ontologia com
  pacotes que se importam pode ser analisada de uma vez, e a tabela de síntese
  mostra quantos e quais pacotes existem e o que cada um importa.
- **Qualquer nome onde a gramática espera um nome.** Os exemplos do professor nem
  sempre seguem as convenções (a classe `ClassName1`, por exemplo, termina em
  número), então os quatro tipos de nome são aceitos.
- **Reconhecer sem guardar.** Naturezas, cardinalidades, meta-atributos, tipos de
  ligação das relações e valores de enums são reconhecidos para que o arquivo seja
  aceito, mas não são guardados, porque as saídas não os utilizam. As **restrições
  do genset** (`disjoint`, `complete`) e o **estereótipo das relações**
  (`@mediation`, `@material`, …) são exceção: passaram a ser guardados na árvore
  porque a análise semântica depende deles para distinguir um padrão do outro.

### Conflito shift/reduce

O PLY aponta um conflito: dentro de uma classe, depois de um atributo como
`nome : string`, um `[` pode ser a cardinalidade do atributo ou o início de uma
relação interna sem estereótipo. O PLY resolve pelo *shift*, associando o `[` ao
atributo, que é o comportamento desejado, como no caso do *else* pendente. O
conflito aparece no arquivo `src/parser.out`, gerado junto com o analisador.

Um segundo conflito foi evitado escrevendo as ligações com nome por extenso
(`CONECTOR nome CONECTOR` e `AGREG_ESQ nome CONECTOR`), para que o PLY só decida o
tipo da ligação depois de ler o nome.

### Tratamento de erros sintáticos

Quando nenhuma regra aceita o próximo token, a função `p_error` consulta a tabela do
PLY para saber quais tokens eram esperados naquele ponto e monta uma sugestão. Para
continuar depois do erro, a regra `elemento : error` aplica o modo pânico: o
analisador descarta tokens até o início da próxima declaração e retoma a análise.

Erros encontrados em `exemplos/invalidos/sintaxe_invalida.tonto`:

| Linha | Erro | Sugestão |
| --- | --- | --- |
| 6 | `'string'` não era esperado | confira a escrita desta linha perto de `'string'` |
| 9 | `'kind'` não era esperado | faltou um nome antes de `'kind'` |
| 10 | `'Verde'` não era esperado | esperava `','` ou `'}'` |
| 12 | `'specifics'` não era esperado | faltou `'general'` antes de `'specifics'` |
| fim | o arquivo terminou antes da hora | falta fechar uma `'}'` |

Se o arquivo termina no meio de uma declaração, não há onde retomar: o erro é
registrado e o restante do arquivo não é analisado.

## Análise semântica

A terceira fase (`src/semantico.py`) não olha mais para caracteres nem para a ordem
dos tokens, e sim para o **contexto**: quais classes existem, com que estereótipo
foram declaradas e como se ligam umas às outras. O objetivo é validar **padrões de
projeto de ontologias** (*ontology design patterns*) presentes no código.

A ideia que transporta a aula de verificação de tipos para o TONTO é uma só: **o
tipo de uma classe é o seu estereótipo**. `kind`, `subkind`, `phase`, `role`,
`relator` e `mode` não são decoração — são categorias da UFO, e cada uma restringe
o que pode ser feito com a classe.

| Conceito da aula | No analisador de TONTO |
| --- | --- |
| Tipo de um identificador | Estereótipo da classe (`kind`, `role`, …) |
| Operador | Construto: `genset`, `relator { }`, `mode { }` |
| Operandos | Classes citadas em `general`, `specifics`, `specializes` e nas relações |
| Assinatura do operador | Regra do padrão: que estereótipos e que restrições ele exige |
| Verificação de tipo bem-sucedida | Padrão completo |
| Sobrecarga | Decidir *qual* padrão o construto instancia |
| Coerção | Inserir a restrição faltante no nó da árvore |
| `SemanticError()` | Nome citado e nunca declarado |

### Os seis padrões validados

| Padrão | Construto | Exige | Fica incompleto quando |
| --- | --- | --- | --- |
| **Subkind** | genset | um `kind` como general, ≥2 `subkind`, genset `disjoint` | falta o genset, falta `disjoint`, só um específico |
| **Role** | genset | um sortal como general, ≥2 `role`, genset **sem** `disjoint` | o genset tem `disjoint` (papéis coexistem), roles sem genset |
| **Phase** | genset | ≥2 `phase` do mesmo sortal, genset `disjoint` | falta `disjoint` — um indivíduo está em uma fase de cada vez |
| **Relator** | `relator { }` | ≥2 `@mediation` para papéis distintos, uma `@material` entre eles | uma só mediação, mediação para classe que não é papel, falta a `@material` |
| **Mode** | `mode { }` | uma `@characterization` e uma `@externalDependence` | só a caracterização: é um modo intrínseco, não o padrão completo |
| **RoleMixin** | genset | ≥2 `role` de **kinds diferentes**, genset `disjoint complete`, cada role listando o roleMixin em `specializes` | roles do mesmo kind (aí é Role Pattern), falta `complete`, role sem o mixin no `specializes` |

### Sobrecarga: um construto, quatro significados

O `genset` é o construto sobrecarregado: ele aparece em quatro dos seis padrões com
a mesma sintaxe e significados diferentes, e quem desempata são os estereótipos das
classes envolvidas — exatamente como o `+` sobrecarregado é resolvido pelos tipos
dos operandos. Esta é a tabela de resolução:

| Estereótipo dos `specifics` | Estereótipo do `general` | Restrições | Padrão resolvido |
| --- | --- | --- | --- |
| todos `subkind` | `kind` | `disjoint` obrigatório, `complete` opcional | Subkind |
| todos `role` | sortal | **sem** `disjoint`, `complete` opcional | Role |
| todos `phase` | sortal | `disjoint` obrigatório, `complete` opcional | Phase |
| todos `role`, de kinds distintos | `roleMixin` | `disjoint` e `complete` | RoleMixin |
| misturam estereótipos | qualquer | — | candidatos parciais → incompleto |
| qualquer | nunca declarado | — | candidatos parciais + erro semântico |

### Padrões incompletos por sobrecarregamento

Cada padrão é uma lista de condições, avaliada por inteiro e não só até a primeira
falha — daí sai a pontuação `k/n` do relatório. Há três desfechos:

1. **Todas as condições passam** → padrão completo.
2. **A condição de escolha passa, mas alguma condição de forma falha** → padrão
   incompleto, com a pontuação e exatamente o que faltou.
3. **Nenhum padrão casa por inteiro** → o analisador pontua os quatro padrões de
   genset e reporta o mais próximo, listando os outros como **candidatos**. É a
   saída "por sobrecarregamento" que o enunciado pede.

A distinção entre **condição de escolha** (o construto é uma tentativa daquele
padrão?) e **condição de forma** (ele está completo?) evita ruído: uma `role` solta
sob um `kind`, sem genset nenhum, é apenas uma declaração de papel, não uma
tentativa frustrada do Role Pattern, e por isso não vira ocorrência.

A ambiguidade de verdade aparece em dois casos, os dois presentes em
`exemplos/invalidos/padroes_incompletos.tonto`:

- **`specifics` com estereótipos misturados** — uma `role` e uma `phase` sob o
  mesmo `general`: nem Role nem Phase casam por inteiro.
- **`general` nunca declarado** — sem o estereótipo dele, Subkind, Role e Phase
  continuam todos possíveis.

### Tratamento de erros por coerção

A aula diz que o verificador de tipos *pode inserir uma conversão explícita na
árvore sintática*: em `2 * 3.14` o inteiro é convertido em ponto flutuante e a
análise continua. É literalmente o que o `src/coercao.py` faz — ele **escreve a
correção no nó da árvore**, registra o que fez e segue analisando com a árvore
corrigida.

| Situação (padrão **já resolvido**) | Ação na árvore |
| --- | --- |
| Subkind ou Phase sem `disjoint` | insere `disjoint` no nó do genset |
| Role com `disjoint` | remove `disjoint` do nó do genset |
| RoleMixin sem `complete` (ou sem `disjoint`) | insere a restrição no nó do genset |
| Role que não lista o roleMixin em `specializes` | acrescenta o pai no nó da classe |
| Relator com uma só `@mediation`; Mode sem `@externalDependence`; nome não declarado | **não coage** — só reporta |

**Critério:** coagimos quando a correção é determinada pela *especificação da
linguagem* — "`disjoint` é obrigatório para fases" não depende do domínio modelado.
Não coagimos quando a correção exigiria inventar uma classe ou uma relação que a
pessoa não escreveu. Essa distinção é o que separa coerção de chute.

**A ordem importa:** a coerção roda *depois* da resolução de sobrecarga e cada
regra é indexada pelo **padrão já resolvido**, nunca pela forma bruta do construto.
Sem isso, a regra "genset de role com `disjoint` → remover o `disjoint`" também
casaria com o RoleMixin Pattern, cujos `specifics` também são roles e que *exige*
`disjoint` — o analisador estragaria o próprio arquivo de teste do professor.

A lacuna coagida **continua aparecendo** como incompleta no relatório, marcada como
corrigida: o relatório documenta o arquivo como ele foi escrito, e a correção
aparece na visão de coerções.

### Saída da análise semântica

Quatro visões, no mesmo formato de colunas das visões léxica e sintática. Trecho
real de `python src/main.py exemplos/invalidos/padroes_incompletos.tonto`:

```
PADROES INCOMPLETOS POR SOBRECARREGAMENTO (8)
  Phase Pattern   [4/6]
      linha  71  genset Situacao_Do_Animal
      Animal -> Animal_De_Estimacao, Filhote
      faltou: Animal_De_Estimacao nao e(sao) phase
      faltou: os specifics de Situacao_Do_Animal misturam phase, role: nenhum padrao resolve a sobrecarga
      candidatos por sobrecarga: RoleMixin (6/9), Subkind (4/6), Role (3/6)
  Role Pattern   [4/5]
      linha  23  genset Papeis_Da_Pessoa
      Pessoa -> Cliente, Vendedor
      faltou: o genset Papeis_Da_Pessoa nao deveria ser disjoint: roles coexistem (corrigido por coercao)

COERCOES APLICADAS (3)
  linha  12  genset Tipos_De_Veiculo
      'disjoint' inserido no genset Tipos_De_Veiculo; a analise seguiu com o no corrigido
  linha  23  genset Papeis_Da_Pessoa
      'disjoint' removido do genset Papeis_Da_Pessoa; a analise seguiu com o no corrigido
  linha  59  genset Tipos_De_Pagador
      'complete' inserido no genset Tipos_De_Pagador; a analise seguiu com o no corrigido

ERROS SEMANTICOS (1)
  [Linha 78] 'Documento' citado em specializes de Nota_Fiscal mas nunca declarado neste arquivo
      -> Sugestão de tratamento: declare a classe ou corrija a escrita de Documento
```

Um padrão incompleto **não** é erro de compilação: o código de saída só muda com
erro léxico, sintático ou semântico. O `saida/tabela_simbolos.json` passou a trazer
também o estereótipo de cada classe, que só a fase semântica conhece.

### Erros semânticos

Além dos padrões, a fase faz as duas verificações estáticas da aula:

- **"Só um identificador por escopo"** — o pacote é o escopo; declarar a mesma
  classe duas vezes no mesmo pacote é erro.
- **Declarar × citar** — `kind Pessoa` *declara* (cria a entrada), `specifics
  Pessoa` *cita* (exige que a entrada já exista). Citar um nome nunca declarado é o
  erro semântico mais comum, e é reportado uma vez por nome, na primeira linha em
  que ele aparece.
- Um sortal dependente (`subkind`, `phase`, `role`) **sem `specializes`** também é
  reportado: sem pai sortal não há de onde herdar o princípio de identidade.

### Premissas assumidas

O enunciado deixa dois pontos em aberto, resolvidos assim:

1. **"Sobrecarregamento"** não é definido no PDF. Adotamos a leitura do slide de
   sobrecarga da aula: o construto é resolvido pelos estereótipos envolvidos e,
   quando nenhuma assinatura casa por inteiro, o candidato mais próximo é reportado
   como incompleto.
2. **RoleMixin: PDF ≠ arquivo de teste.** No PDF do enunciado as roles são
   declaradas como `role Role_Name1 specializes ClassName1, RoleMixin_Name`; no
   `RoleMixin_Pattern.tonto` do repositório de testes esse segundo pai não aparece.
   Tratamos o **PDF como fonte de verdade**: o analisador coage, acrescenta o pai no
   nó da classe e avisa.

### Limites conhecidos

- **Uma ontologia por arquivo.** Os modelos do professor existem em duas formas:
  um arquivo por pacote (`Pizzaria_Model/src/*.tonto`, com `import` entre eles) e
  a versão monobloco (`Monobloco/Pizzaria_MONO.tonto`). O analisador trabalha um
  arquivo por vez, então, nos arquivos separados, um nome declarado em pacote
  importado é indistinguível de um nome inexistente — ele é reportado como erro
  semântico, e a sugestão diz de quais pacotes importados ele pode vir. Padrões que
  atravessam arquivos ficam fora do escopo; **use a versão monobloco**.
- **Cardinalidades não entram nas regras.** O artigo de Ruy *et al.* exige
  `Sum(minCard) ≥ 2` nas mediações de um relator; o enunciado não cobra, e o
  analisador só verifica a quantidade de `@mediation`.
- **Dependência relacional do papel.** O artigo exige que toda `role` esteja ligada
  a um relator por `@mediation`. O enunciado não cobra, e isso não entra como
  condição de completude do Role Pattern.

### Teste de aceitação

```bash
python3 testes/teste_padroes.py
```

O critério objetivo de "funcionou": cada um dos seis `*_Pattern.tonto` produz
**exatamente uma ocorrência** do padrão correspondente, sem nenhum erro semântico, e
a única coerção esperada é a do RoleMixin. O teste confere ainda as lacunas de
`padroes_incompletos.tonto`, roda os arquivos de domínio (Hospital, Pizzaria, TDAH,
alergia alimentar) e os inválidos, e faz uma segunda passada sobre a árvore já
corrigida para confirmar que a coerção pegou.

## Sobre a implementação

### De expressão regular a analisador

O projeto não implementa o reconhecedor manualmente. As expressões regulares
declaradas no `lexer.py` são convertidas pelo PLY em um autômato finito, seguindo a
cadeia estudada na disciplina:

1. cada expressão regular é convertida em um autômato finito não determinista
   pelo algoritmo de McNaughton-Yamada-Thompson;
2. o autômato não determinista é convertido em um autômato finito determinista
   pela construção de subconjuntos;
3. o autômato determinista é simulado sobre a cadeia de entrada.

Como a simulação consome cada caractere uma única vez, a análise é linear no
tamanho do arquivo. Todo o custo de construção ocorre antes da leitura do primeiro
caractere.

### Ordem das regras

O material da disciplina descreve a ferramenta LEX, que resolve a ambiguidade entre
duas regras pelo critério do casamento mais longo, característico dos motores de
expressão regular da família POSIX. O PLY delega o casamento ao módulo `re` do
Python, de semântica *leftmost-first*, no qual vence a primeira alternativa que
casa, independentemente do número de caracteres consumidos.

Por isso a ordem de declaração importa nos operadores de relação: `<o>--`, `<>--` e
`--<>` são testados antes de `--`, senão o `--` inicial seria consumido sozinho. Nos
nomes o problema não ocorre, porque uma única regra reconhece a palavra inteira.

### Por que uma regra só para nomes

Com uma regra por categoria de nome, cada uma reconhecia apenas o trecho da palavra
que combinava com ela. No exemplo `TDAH.tonto` do professor, `Criterion_A1a` era
dividido em `Criterion_A1` (instância) e `a` (relação), e o analisador sintático
recebia dois nomes seguidos. Reconhecendo a palavra inteira primeiro e decidindo a
categoria depois, como já era feito com as palavras reservadas, nenhum nome é
cortado.

### Implementação da tabela de símbolos

Atendendo aos requisitos do projeto, a tabela de símbolos foi implementada utilizando uma **Tabela de Dispersão (Hash Table)** por meio do uso de dicionários nativos (`dict`) da linguagem Python. Essa escolha arquitetural garante um desempenho de tempo médio constante $O(1)$ para inserções e buscas, essencial para a eficiência do analisador léxico e sintático.

**Detalhamento Estrutural:**
- **Estrutura de Dados:** Tabela Hash baseada em array com tratamento de colisões por endereçamento aberto (*open addressing*), nativo da implementação CPython.
- **Chave (Key):** O `lexema` (string pura encontrada no código-fonte).
- **Valor (Value):** Um objeto aninhado contendo os metadados do símbolo:
  - `categoria`: O tipo do token associado (ex: `NOME_CLASSE`, `EST_CLASSE`).
  - `ocorrencias`: Uma lista de tuplas `(linha, coluna)` mapeando todas as aparições do símbolo no arquivo.

**Fluxo de Execução:** 
O gerenciamento da tabela ocorre de forma dinâmica através da função `registrar(lexema, categoria, linha, coluna)`. Durante a varredura, ao reconhecer um token válido cujas categorias pertençam à Tabela de Síntese, o analisador léxico invoca o registo. O sistema calcula o *hash* do lexema e verifica a sua presença na tabela:
1. **Símbolo Inédito:** A chave é alocada na tabela de dispersão e inicializada com a categoria estrutural e a sua primeira ocorrência.
2. **Símbolo Existente:** O sistema recupera a chave existente e apenas anexa a nova coordenada `(linha, coluna)` à lista de ocorrências, evitando redundância na memória.

**Trecho de implementação base:**
```python
SIMBOLOS = {} # Inicialização da Tabela de Dispersão

def registrar(lexema, categoria, linha, coluna):
    # Uso do setdefault implementa o lookup O(1) e inserção atômica na Hash Table
    entrada = SIMBOLOS.setdefault(lexema, {'categoria': categoria, 'ocorrencias': []})
    entrada['ocorrencias'].append((linha, coluna))
```

## Autores

- Pablo Lucas de Souza Ernesto (https://github.com/Pablosxz)
- Clara Leticia Lopes de Oliveira (https://github.com/ClaraLeticia)

## Referências

1. AHO, A. V. et al. *Compiladores: princípios, técnicas e ferramentas*. 2. ed.
   São Paulo: Pearson, 2008.
2. COUTINHO, M. L.; ALMEIDA, J. P. A.; SALES, T. P.; GUIZZARDI, G. A Textual Syntax
   and Toolset for Well-Founded Ontologies. In: *14th International Conference on
   Formal Ontology in Information Systems (FOIS 2024)*, p. 208-222. IOS Press, 2024.
3. GUIZZARDI, G. et al. Endurant Types in Ontology-Driven Conceptual Modeling:
   Towards OntoUML 2.0. In: *International Conference on Conceptual Modeling*,
   p. 136-150. Springer, 2018.
4. LENKE, M. *Tonto: A Textual Syntax for OntoUML*. Disponível em:
   https://matheuslenke.github.io/tonto-docs/
5. BEAZLEY, D. *PLY (Python Lex-Yacc)*. Disponível em:
   https://www.dabeaz.com/ply/