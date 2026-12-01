# Sistema de Certificados de Calibração — Schulz S.A.

Sistema desenvolvido em Python para automatizar a importação, validação e emissão de certificados de calibração a partir de arquivos CSV.

---

## Funcionalidades

- Cadastro e identificação de técnicos e equipamentos.
- Importação automatizada de medições via CSV.
- Armazenamento de dados em banco SQLite.
- Validação automática de parâmetros conforme tolerâncias.
- Geração de certificados de calibração diretamente no terminal.

---

## Tecnologias utilizadas

- Python 3
- SQLite
- CSV
- PyInstaller

---

## Estrutura do projeto

    projeto_certificados/
    ├── classes.py
    ├── gerador_certificado.py
    ├── banco.sql
    ├── dados/
    │   └── medicoes.csv
    └── database/
        └── banco.db

O banco de dados é criado automaticamente na primeira execução.

---

## Como executar

### Pré-requisitos

- Python 3 instalado.
- Arquivos-fonte do projeto.

### Execução

No terminal, dentro da pasta do projeto, execute:

    python gerador_certificado.py

Informe o caminho do arquivo CSV quando solicitado.

---

## Gerar executável

Instale o PyInstaller:

    pip install pyinstaller

Gere o executável:

    pyinstaller --onefile --name "Calibracao_Schulz" gerador_certificado.py

O executável será gerado na pasta `dist/`.

**Importante:** O executável deve ser gerado no mesmo sistema operacional em que será utilizado. O programa requer o terminal habilitado.

---

## Formato do arquivo CSV

O arquivo de entrada deve conter os seguintes cabeçalhos:

    matricula,nome_tecnico,setor,codigo_tag,descricao,fabricante,data_calibracao,parametro,valor_nominal,tolerancia,valor_obtido

Cada linha representa um parâmetro de medição.

Registros com a mesma matrícula, TAG e data de calibração são agrupados em uma única medição.

---

## Critério de validação

A aprovação de cada parâmetro é determinada pela diferença entre o valor nominal e o valor obtido, considerando a tolerância percentual estabelecida.

- **APROVADO:** todos os parâmetros estão dentro da tolerância.
- **REPROVADO:** pelo menos um parâmetro ultrapassa a tolerância ou apresenta dados inválidos.

O certificado somente recebe o status **APROVADO** quando todos os parâmetros são aprovados.

---

## Projeto

**Schulz S.A. — Sistema de Certificados de Calibração**

Desenvolvido em Python | Automação de processos de calibração
```
