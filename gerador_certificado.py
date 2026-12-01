# 07_gerador_certificado.py
# MÓDULO INTEGRADO DE INGESTÃO (ETL) E GERADOR DE CERTIFICADOS


from classes import Tecnico, Equipamento, Medicao, ConexaoDB
from datetime import date
from decimal import Decimal
import sqlite3
import os

def sanitizar_valor(v):
    if v is None:
        return None
    v_str = str(v).strip()
    if v_str == '':
        return None
    try:
        # remove caracteres não numéricos (exceto ponto decimal e vírgula)
        v_str = ''.join(c for c in v_str if c.isdigit() or c in '.,-')
        # troca vírgula por ponto para Decimal
        v_str = v_str.replace(',', '.')
        return float(v_str)
    except (ValueError, TypeError):
        return None


def sanitizar_nome(nome):
    if nome is None:
        return "Não informado"
    nome = str(nome).strip()
    nome = ''.join(c for c in nome if c.isalnum() or c in ' .-_')
    return nome if nome else "Não informado"


def sanitizar_texto(texto):
    if texto is None:
        return "Não informado"
    texto = str(texto).strip()
    texto = ''.join(c for c in texto if c.isalnum() or c in ' .-_/')
    return texto if texto else "Não informado"


def sanitizar_parametro(param):
    """Sanitiza cada item da lista de params da medição"""
    if not isinstance(param, dict):
        return None
    return {
        "parametro": sanitizar_texto(param.get("parametro", "Não informado")),
        "valor_nominal": sanitizar_valor(param.get("valor_nominal")),
        "tolerancia": sanitizar_valor(param.get("tolerancia")),
        "valor_obtido": sanitizar_valor(param.get("valor_obtido")),
    }


# ======================== INGESTÃO AUTOMATIZADA ========================
def ingestao_automatizada(db: ConexaoDB, arquivo_csv: str):

    import csv

    if not os.path.exists(arquivo_csv):
        print(f"Arquivo não encontrado: {arquivo_csv}")
        return None

    print(f"Iniciando ingestão: {arquivo_csv}")

    tecnicos = {}
    equipamentos = {}
    medicoes = {}

    with open(arquivo_csv, newline='', encoding='utf-8-sig') as f:

        reader = csv.DictReader(f)

        for row in reader:

            try:
                matricula = sanitizar_texto(row.get("matricula"))
                codigo_tag = sanitizar_texto(row.get("codigo_tag"))

                data = row.get("data_calibracao") or "2026-01-01"
                data = data.strip()

                if not matricula or not codigo_tag:
                    continue

                # Técnico

                if matricula not in tecnicos:

                    tec = Tecnico(
                        matricula=matricula,
                        nome=sanitizar_nome(row.get("nome_tecnico")),
                        setor=sanitizar_texto(row.get("setor"))
                    )

                    try:
                        id_tec = db.inserir_tecnico(tec)
                    except sqlite3.IntegrityError:
                        db.c.execute(
                            "SELECT id_tecnico FROM tecnico WHERE matricula = ?",
                            (matricula,)
                        )
                        id_tec = db.c.fetchone()["id_tecnico"]

                    tecnicos[matricula] = id_tec

                # Equipamento

                if codigo_tag not in equipamentos:

                    eq = Equipamento(
                        codigo_tag=codigo_tag,
                        descricao=sanitizar_texto(row.get("descricao")),
                        fabricante=sanitizar_texto(row.get("fabricante"))
                    )

                    try:
                        id_eq = db.inserir_equipamento(eq)
                    except sqlite3.IntegrityError:
                        db.c.execute(
                            "SELECT id_equipamento FROM equipamento WHERE codigo_tag = ?",
                            (codigo_tag,)
                        )
                        id_eq = db.c.fetchone()["id_equipamento"]

                    equipamentos[codigo_tag] = id_eq

                id_tec = tecnicos[matricula]
                id_eq = equipamentos[codigo_tag]

                # Agrupamento da medição

                chave = (id_tec, id_eq, data)

                if chave not in medicoes:

                    medicoes[chave] = Medicao(
                        id_tecnico=id_tec,
                        id_equipamento=id_eq,
                        data_calibracao=data,
                        params=[]
                    )


                param = sanitizar_parametro(row)

                if param:
                    medicoes[chave].params.append(param)

            except Exception as e:
                print(f"Erro ao processar linha: {e}")
                continue


    for med in medicoes.values():

        try:
            med.validar_tolerancias()

            id_medicao = db.inserir_medicao(med)

            print(
                f"Medição {id_medicao} registrada: "
                f"{med.data_calibracao} | "
                f"Status: {med.status_final} | "
                f"Parâmetros: {len(med.params)}"
            )

        except Exception as e:
            print(f"Erro ao salvar medição: {e}")

    print("Ingestão concluída!")

    return db


# ======================== MOTOR DE EMISSÃO DE CERTIFICADOS ========================

def gerar_certificado(db: ConexaoDB, id_equipamento: int = None):

    print(
        f"Gerando certificado para equipamento: "
        f"{id_equipamento or 'TODOS'}"
    )

    resultados = db.obter_medicoes_completo(id_equipamento)

    if not resultados:
        print("Nenhum registro encontrado.")
        return None


    medicoes = {}

    for res in resultados:

        id_med = res["id_medicao"]

        if id_med not in medicoes:
            medicoes[id_med] = {
                "dados": res,
                "params": []
            }

        if res["id_parametro"] is not None:

            medicoes[id_med]["params"].append({
                "parametro": res["parametro"],
                "valor_nominal": res["valor_nominal"],
                "tolerancia": res["tolerancia"],
                "valor_obtido": res["valor_obtido"]
            })

    resultados_finais = []

    for id_med, grupo in medicoes.items():

        dados = grupo["dados"]

        med = Medicao(
            id_tecnico=dados["id_tecnico"],
            id_equipamento=dados["id_equipamento"],
            data_calibracao=dados["data_calibracao"],
            params=grupo["params"]
        )

        med.validar_tolerancias()

        print("\n" + "=" * 80)
        print("CERTIFICADO DE CALIBRAÇÃO - SCHULZ S.A.")
        print("=" * 80)

        print(f"Certificado / Medição: {id_med}")
        print(f"Data da calibração: {dados['data_calibracao']}")
        print(f"Técnico: {dados['tecnico_nome']}")
        print(f"Matrícula: {dados['matricula']}")
        print(f"Setor: {dados['setor'] or 'Não informado'}")

        print("-" * 80)

        print(f"Equipamento: {dados['codigo_tag']}")
        print(f"Descrição: {dados['descricao']}")
        print(f"Fabricante: {dados['fabricante']}")

        print("-" * 80)
        print("PARÂMETROS MENSURADOS:")

        for p in med.params:

            print(
                f"Parâmetro: {p['parametro']}\n"
                f"  Valor nominal: {p['valor_nominal']}\n"
                f"  Tolerância: {p['tolerancia']}%\n"
                f"  Valor obtido: {p['valor_obtido']}\n"
                f"  Status: {p['status']}"
            )

            if "motivo" in p:
                print(f"  Motivo: {p['motivo']}")

        print("-" * 80)

        print(f"STATUS FINAL DO CERTIFICADO: {med.status_final}")

        print("=" * 80)

        resultados_finais.append(med.status_final)

    return resultados_finais




if __name__ == "__main__":
    print("=== INICIANDO MÓDULO INTEGRADO 07_gerador_certificado.py ===\n")
    db = ConexaoDB()

    # exemplo

    nome = input("Insira o nome do arquivo csv: ")
    if ".csv" not in nome:
        nome += ".csv"

    if os.path.exists(nome):

        ingestao_automatizada(db, nome)

        gerar_certificado(db)

        db.fechar()
    else: print(f"Arquivo '{nome}' não encontrado. Tente novamente.")

    input("\nPressione enter para sair.")