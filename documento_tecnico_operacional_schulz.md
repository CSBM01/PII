# Documento Técnico e Operacional

------------------------------------------------------------------------

## 1. Objetivo e escopo

Este documento descreve a arquitetura, a operação, a geração do
executável, os testes de referência e as conclusões do sistema
apresentado nos arquivos-fonte. O programa recebe medições em arquivo
CSV, cadastra técnicos e equipamentos, armazena medições e parâmetros em
banco SQLite, valida os resultados frente às tolerâncias e apresenta
certificados de calibração no terminal.


### 1.1 Funcionalidades identificadas

-   Cadastro de técnicos, identificados por matrícula.
-   Cadastro de equipamentos, identificados por código TAG.
-   Importação de medições por CSV.
-   Agrupamento dos parâmetros por técnico, equipamento e data de
    calibração.
-   Persistência em SQLite.
-   Validação individual dos parâmetros e consolidação do status da
    medição.
-   Consulta de medições completas e emissão textual de certificados.

------------------------------------------------------------------------

## 2. Arquitetura final integrada

### 2.1 Visão dos componentes

A solução está organizada em dois módulos Python e uma definição SQL:

  -----------------------------------------------------------------------
  Componente                          Responsabilidade
  ----------------------------------- -----------------------------------
  `gerador_certificado.py`            Ponto de entrada; sanitização dos
                                      dados; ingestão CSV; agrupamento;
                                      validação acionada; montagem e
                                      exibição dos certificados.

  `classes.py`                        Entidades `Tecnico`, `Equipamento`
                                      e `Medicao`; regra de tolerância;
                                      conexão SQLite; criação, inserção e
                                      consulta de dados.

  `database/banco.db`                 Banco SQLite criado automaticamente
                                      por `ConexaoDB`, no caminho padrão.

  Arquivo CSV                         Fonte de dados de técnicos,
                                      equipamentos e parâmetros medidos.
  -----------------------------------------------------------------------

A criação efetiva do banco pela aplicação é feita por
`ConexaoDB.criar_tabelas()` em `classes.py`. Essa rotina cria quatro
tabelas, incluindo `medicao_parametro`.

### 2.2 Diagrama de fluxo ponta a ponta

``` mermaid
flowchart TD
    A[Operador inicia gerador_certificado.py] --> B[ConexaoDB abre ou cria database/banco.db]
    B --> C[Criação das tabelas, se não existirem]
    C --> D[Operador informa o nome do CSV]
    D --> E{Arquivo CSV existe?}
    E -- Não --> F[Exibe mensagem de arquivo não encontrado]
    E -- Sim --> G[Leitura CSV com DictReader e UTF-8-SIG]
    G --> H[Sanitização de campos e valores]
    H --> I[Cadastro ou recuperação de técnico por matrícula]
    I --> J[Cadastro ou recuperação de equipamento por TAG]
    J --> K[Agrupamento por técnico + equipamento + data]
    K --> L[Validação dos parâmetros pela tolerância]
    L --> M[Grava medição e parâmetros no SQLite]
    M --> N[Consulta de medições com técnico, equipamento e parâmetros]
    N --> O[Reagrupamento por ID da medição]
    O --> P[Revalidação dos parâmetros]
    P --> Q[Exibição do certificado no terminal]
    Q --> R[Fechamento da conexão]
```

### 2.3 Fluxo de dados

1.  O operador executa o módulo gerador.
2.  `ConexaoDB()` abre `database/banco.db`; se necessário, cria o
    diretório e as tabelas.
3.  O operador informa o caminho/nome do arquivo CSV.
4.  `ingestao_automatizada()` lê o CSV usando `csv.DictReader`, com
    codificação `utf-8-sig`.
5.  Os campos são sanitizados. Matrículas e TAGs são usadas como chaves
    de identificação.
6.  Técnicos e equipamentos existentes são recuperados quando ocorre
    conflito de unicidade.
7.  As linhas são agrupadas em uma medição por combinação de técnico,
    equipamento e data.
8.  `Medicao.validar_tolerancias()` determina o status de cada parâmetro
    e o status final.
9.  `inserir_medicao()` grava a medição e seus parâmetros.
10. `gerar_certificado()` consulta os dados, reagrupa os parâmetros por
    medição, valida novamente e imprime o certificado.

### 2.4 Modelo lógico do banco de dados

``` mermaid
erDiagram
    TECNICO ||--o{ MEDICAO : realiza
    EQUIPAMENTO ||--o{ MEDICAO : recebe
    MEDICAO ||--o{ MEDICAO_PARAMETRO : contem

    TECNICO {
        integer id_tecnico PK
        text matricula UK
        text nome
        text setor
    }
    EQUIPAMENTO {
        integer id_equipamento PK
        text codigo_tag UK
        text descricao
        text fabricante
    }
    MEDICAO {
        integer id_medicao PK
        integer id_tecnico FK
        integer id_equipamento FK
        text data_calibracao
        text status_final
    }
    MEDICAO_PARAMETRO {
        integer id_parametro PK
        integer id_medicao FK
        text parametro
        real valor_nominal
        real tolerancia
        real valor_obtido
        text status
    }
```


### 2.5 Regra de cálculo e aprovação

Para cada parâmetro, o código calcula a tolerância absoluta:

\[ T\_{abs} = `\frac{|V_{nominal}| \times T(\%)}{100}`{=tex} \]

e a diferença absoluta:

\[ D = \|V\_{obtido} - V\_{nominal}\| \]

O parâmetro é **APROVADO** quando (D `\leq `{=tex}T\_{abs}). Caso
contrário, é **REPROVADO**. A medição somente é aprovada quando todos os
parâmetros estão aprovados. Uma medição sem parâmetros é reprovada.

O código também reprova parâmetros com valor nominal ou tolerância
ausentes, valor obtido ausente ou igual a zero, tolerância negativa ou
valores numéricos inválidos/não finitos. A regra de tratar valor obtido
igual a zero como inválido deve ser confirmada com a área metrológica:
zero pode ser uma medição legítima em determinados parâmetros.

------------------------------------------------------------------------

## 3. Preparação do ambiente e geração do executável (build)

### 3.1 Estrutura de diretórios recomendada

Manter os arquivos Python no mesmo diretório facilita a resolução do
import `from classes import ...`.

``` text
projeto_certificados/
├── classes.py
├── gerador_certificado.py
├── banco.sql
├── dados/
│   └── medicoes.csv
└── database/
    └── banco.db       (criado automaticamente na primeira execução)
```

O caminho padrão do banco é relativo ao diretório de trabalho:
`database/banco.db`. O executável deve ser iniciado com diretório de
trabalho previsível ou o código deve ser ajustado para resolver o banco
a partir de um diretório de dados definido.

### 3.2 Requisitos

-   Python 3 instalado para execução a partir dos fontes.
-   `pip` disponível.
-   PyInstaller para empacotamento do executável.
-   Sistema operacional de destino compatível com o ambiente em que o
    build foi produzido. Para distribuir em Windows, gerar o executável
    em Windows; para Linux, gerar em Linux.

O código utiliza principalmente módulos da biblioteca padrão do Python:
`sqlite3`, `decimal`, `datetime`, `os` e `csv`.

### 3.4 Comando de build com PyInstaller

No terminal, dentro da pasta do projeto:

``` bat
@echo off

pip install pyinstaller

pyinstaller --onefile ^
    --name "Calibracao_Schulz" ^
    --add-data "classes.py;." ^
    --add-data "banco.sql;." ^
    --hidden-import sqlite3 ^
    --hidden-import decimal ^
    --hidden-import datetime ^
    gerador_certificado.py
```

O build_script.bat executa as funções e entrega o executável funcional.
O executável será criado em "dist/Calibracao_Schulz.exe"

**Importante:** o PyInstaller não transforma o programa em aplicação
gráfica. Como o código usa `input()` e `print()`, o executável precisa
manter o console. Não utilizar a opção `--windowed`/`--noconsole`.

### 3.5 Critério de aceite do build

Considerar o build apto para homologação quando: 1. o executável iniciar
em máquina limpa compatível; 2. aceitar o caminho/nome do CSV; 3.
criar/abrir o banco; 4. importar um conjunto controlado de dados; 5.
emitir certificados coerentes com os dados; 6. manter o histórico após
fechar e abrir novamente; 7. apresentar mensagens compreensíveis em caso
de arquivo ausente ou dados inválidos.

------------------------------------------------------------------------

## 4. Manual de uso --- técnico da Schulz S.A.

### 4.1 Antes de iniciar

1.  Confirme que recebeu o executável homologado e o modelo de CSV.
2.  Salve o CSV de entrada em uma pasta conhecida.
3.  Verifique se o arquivo contém os cabeçalhos esperados.
4.  Não altere manualmente o banco SQLite.
5.  Confirme que a pasta de execução permite criar/atualizar
    `database/banco.db`.

### 4.2 Layout esperado do CSV

Pelos campos acessados no código, o arquivo deve conter os seguintes
cabeçalhos:

  Coluna              Conteúdo
  ------------------- ----------------------------------
  `matricula`         Matrícula do técnico.
  `nome_tecnico`      Nome do técnico.
  `setor`             Setor do técnico.
  `codigo_tag`        TAG/código único do equipamento.
  `descricao`         Descrição do equipamento.
  `fabricante`        Fabricante do equipamento.
  `data_calibracao`   Data da calibração.
  `parametro`         Nome do parâmetro medido.
  `valor_nominal`     Valor de referência.
  `tolerancia`        Tolerância percentual.
  `valor_obtido`      Valor medido.

Uma linha do CSV representa um parâmetro. Linhas com a mesma matrícula,
TAG e data são agrupadas em uma única medição, com vários parâmetros.

Exemplo ilustrativo de conteúdo (confirmar separador e padrão decimal
com o arquivo exportador utilizado):

``` csv
matricula,nome_tecnico,setor,codigo_tag,descricao,fabricante,data_calibracao,parametro,valor_nominal,tolerancia,valor_obtido
T001,Joao Silva,Metrologia,EQ-001,Manometro,Marca A,2026-11-20,Pressao,10,5,10.2
T001,Joao Silva,Metrologia,EQ-001,Manometro,Marca A,2026-11-20,Retorno,20,2,20.1
```

O código lê os nomes de coluna exatamente como escritos. Campos ausentes
podem resultar em valores `"Não informado"` ou em dados inválidos. A
data, se vazia, recebe atualmente o valor fixo `2026-01-01`; essa regra
deve ser corrigida ou formalmente aprovada antes do uso produtivo.

### 4.3 Iniciar o programa

Rode o executável. O mesmo irá requisitar o arquivo da planilha CSV, digite-o exatamente como está salvo.
Caso não seja encontrado, o programa não irá rodar.

### 4.4 Acompanhar a importação

Quando o arquivo existe, o programa apresenta mensagens semelhantes a:

``` text
Iniciando ingestão: dados/medicoes.csv
Medição 1 registrada: 2026-11-20 | Status: APROVADO | Parâmetros: 2
Ingestão concluída!
Gerando certificado para equipamento: TODOS
```

Os números de identificação e os status acima são apenas ilustrativos. O
resultado real depende do CSV e do banco local.

### 4.5 Interpretar o certificado

**Resultado de um teste a partir de dados de exemplo**

``` text
================================================================================
CERTIFICADO DE CALIBRAÇÃO - SCHULZ S.A.
================================================================================
Certificado / Medição: 1
Data da calibração: 2026-07-28
Técnico: João da Silva
Matrícula: T987
Setor: Manutenção
--------------------------------------------------------------------------------
Equipamento: E-6767
Descrição: Manômetro Digital
Fabricante: Fluke
--------------------------------------------------------------------------------
PARÂMETROS MENSURADOS:
Parâmetro: Pressão bar
  Valor nominal: 10.0
  Tolerância: 2.0%
  Valor obtido: 10.02
  Status: APROVADO
Parâmetro: Pressão bar
  Valor nominal: 5.0
  Tolerância: 1.5%
  Valor obtido: 4.925
  Status: APROVADO
Parâmetro: Temperatura C
  Valor nominal: 20.0
  Tolerância: 0.5%
  Valor obtido: 19.8
  Status: REPROVADO
--------------------------------------------------------------------------------
STATUS FINAL DO CERTIFICADO: REPROVADO
================================================================================
```

O status final será `APROVADO` somente se todos os parâmetros da medição
passarem pela regra de tolerância. Caso algum parâmetro seja reprovado,
a medição inteira será `REPROVADO`.

### 4.6 Mensagens e ações do técnico

  -----------------------------------------------------------------------
  Mensagem/situação                   Ação recomendada
  ----------------------------------- -----------------------------------
  `Arquivo '...' não encontrado`      Conferir o caminho, nome e
                                      extensão; executar novamente.

  `Nenhum registro encontrado`        Conferir se a importação foi
                                      realizada e se há medições
                                      cadastradas.

  `Erro ao processar linha`           Registrar a linha/arquivo e
                                      encaminhar ao responsável pelo
                                      sistema; revisar os campos da
                                      linha.

  `Erro ao salvar medição`            Não considerar a importação
                                      concluída para aquela medição;
                                      preservar o CSV e comunicar o
                                      suporte.

  Status `REPROVADO`                  Conferir valores, unidade, nominal
                                      e tolerância com o procedimento
                                      metrológico aplicável. Não alterar
                                      o resultado manualmente.
  -----------------------------------------------------------------------

### Conclusão

O projeto está pronto para ser utilizado pelos técnicos operacionais, com espaço para modificações futuras conforme a necessidade da empresa.
É importante ressaltar que é necessário o desenvolvimento por profissional adequado, a fim de garantir o bom funcionamento do programa e garantir a segurança do processamento dos dados.