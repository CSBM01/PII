
# classes.py
import sqlite3
from decimal import Decimal


class Tecnico:
    def __init__(self, matricula: str, nome: str, setor: str = None):
        self.matricula = matricula
        self.nome = nome
        self.setor = setor


class Equipamento:
    def __init__(self, codigo_tag: str, descricao: str, fabricante: str = None):
        self.codigo_tag = codigo_tag
        self.descricao = descricao
        self.fabricante = fabricante


class Medicao:
    def __init__(self, id_tecnico: int, id_equipamento: int,
                 data_calibracao: str, params: list = None):

        self.id_tecnico = id_tecnico
        self.id_equipamento = id_equipamento
        self.data_calibracao = data_calibracao
        self.params = params if params else []
        self.status_final = None

    def validar_tolerancias(self):
        """Valida todos os parâmetros da medição."""

        if not self.params:
            self.status_final = "REPROVADO"
            return self.status_final

        for p in self.params:

            if p["valor_nominal"] is None or p["tolerancia"] is None:
                p["status"] = "REPROVADO"
                p["motivo"] = "Valor nominal ou tolerância inválidos"
                continue

            if p["valor_obtido"] is None or p["valor_obtido"] == 0:
                p["status"] = "REPROVADO"
                p["motivo"] = "Valor obtido inválido"
                continue

            try:
                nominal = Decimal(str(p["valor_nominal"]))
                obtido = Decimal(str(p["valor_obtido"]))
                tolerancia = Decimal(str(p["tolerancia"]))

                if not nominal.is_finite() or not obtido.is_finite():
                    raise ValueError("Valor não finito")

                if not tolerancia.is_finite() or tolerancia < 0:
                    raise ValueError("Tolerância inválida")

                tolerancia_absoluta = (
                    abs(nominal) * tolerancia / Decimal("100")
                )

                diferenca = abs(obtido - nominal)

                if diferenca <= tolerancia_absoluta:
                    p["status"] = "APROVADO"
                else:
                    p["status"] = "REPROVADO"

            except (ValueError, TypeError, ArithmeticError):
                p["status"] = "REPROVADO"
                p["motivo"] = "Erro na validação numérica"

        self.status_final = (
            "APROVADO"
            if all(p.get("status") == "APROVADO" for p in self.params)
            else "REPROVADO"
        )

        return self.status_final


class ConexaoDB:

    def __init__(self, db_path: str = "database/banco.db"):

        import os

        diretorio = os.path.dirname(db_path)

        if diretorio:
            os.makedirs(diretorio, exist_ok=True)

        self.db_path = db_path
        self.conn = sqlite3.connect(self.db_path)

        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")

        self.c = self.conn.cursor()

        self.criar_tabelas()

    def criar_tabelas(self):

        self.c.execute("""
            CREATE TABLE IF NOT EXISTS tecnico (
                id_tecnico INTEGER PRIMARY KEY AUTOINCREMENT,
                matricula TEXT UNIQUE NOT NULL,
                nome TEXT NOT NULL,
                setor TEXT
            )
        """)

        self.c.execute("""
            CREATE TABLE IF NOT EXISTS equipamento (
                id_equipamento INTEGER PRIMARY KEY AUTOINCREMENT,
                codigo_tag TEXT UNIQUE NOT NULL,
                descricao TEXT,
                fabricante TEXT
            )
        """)

        self.c.execute("""
            CREATE TABLE IF NOT EXISTS medicao (
                id_medicao INTEGER PRIMARY KEY AUTOINCREMENT,
                id_tecnico INTEGER NOT NULL,
                id_equipamento INTEGER NOT NULL,
                data_calibracao TEXT NOT NULL,
                status_final TEXT,
                FOREIGN KEY (id_tecnico)
                    REFERENCES tecnico(id_tecnico),
                FOREIGN KEY (id_equipamento)
                    REFERENCES equipamento(id_equipamento)
            )
        """)

        

        self.c.execute("""
            CREATE TABLE IF NOT EXISTS medicao_parametro (
                id_parametro INTEGER PRIMARY KEY AUTOINCREMENT,
                id_medicao INTEGER NOT NULL,
                parametro TEXT NOT NULL,
                valor_nominal REAL,
                tolerancia REAL,
                valor_obtido REAL,
                status TEXT,
                FOREIGN KEY (id_medicao)
                    REFERENCES medicao(id_medicao)
                    ON DELETE CASCADE
            )
        """)

        self.conn.commit()

    def inserir_tecnico(self, tecnico: Tecnico) -> int:

        self.c.execute("""
            INSERT INTO tecnico (matricula, nome, setor)
            VALUES (?, ?, ?)
        """, (
            tecnico.matricula,
            tecnico.nome,
            tecnico.setor
        ))

        self.conn.commit()
        return self.c.lastrowid

    def inserir_equipamento(self, equipamento: Equipamento) -> int:

        self.c.execute("""
            INSERT INTO equipamento (codigo_tag, descricao, fabricante)
            VALUES (?, ?, ?)
        """, (
            equipamento.codigo_tag,
            equipamento.descricao,
            equipamento.fabricante
        ))

        self.conn.commit()
        return self.c.lastrowid

    def inserir_medicao(self, medicao: Medicao) -> int:
        """Insere uma medição e todos os seus parâmetros."""

        if medicao.status_final is None:
            medicao.validar_tolerancias()

        try:
            with self.conn:

                self.c.execute("""
                    INSERT INTO medicao (
                        id_tecnico,
                        id_equipamento,
                        data_calibracao,
                        status_final
                    )
                    VALUES (?, ?, ?, ?)
                """, (
                    medicao.id_tecnico,
                    medicao.id_equipamento,
                    medicao.data_calibracao,
                    medicao.status_final
                ))

                id_medicao = self.c.lastrowid

                for p in medicao.params:

                    self.c.execute("""
                        INSERT INTO medicao_parametro (
                            id_medicao,
                            parametro,
                            valor_nominal,
                            tolerancia,
                            valor_obtido,
                            status
                        )
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (
                        id_medicao,
                        p["parametro"],
                        p["valor_nominal"],
                        p["tolerancia"],
                        p["valor_obtido"],
                        p.get("status", "REPROVADO")
                    ))

            return id_medicao

        except Exception:
            raise

    def obter_medicoes_completo(self, id_equipamento: int = None):
        """Consulta medições, técnicos, equipamentos e parâmetros."""

        query = """
            SELECT
                m.id_medicao,
                m.id_tecnico,
                m.id_equipamento,
                m.data_calibracao,
                m.status_final,

                t.nome AS tecnico_nome,
                t.matricula,
                t.setor,

                e.codigo_tag,
                e.descricao,
                e.fabricante,

                mp.id_parametro,
                mp.parametro,
                mp.valor_nominal,
                mp.tolerancia,
                mp.valor_obtido,
                mp.status AS status_parametro

            FROM medicao m

            INNER JOIN tecnico t
                ON m.id_tecnico = t.id_tecnico

            INNER JOIN equipamento e
                ON m.id_equipamento = e.id_equipamento

            LEFT JOIN medicao_parametro mp
                ON m.id_medicao = mp.id_medicao
        """

        params = []

        if id_equipamento is not None:
            query += " WHERE m.id_equipamento = ?"
            params.append(id_equipamento)

        query += """
            ORDER BY
                m.data_calibracao,
                m.id_medicao,
                mp.id_parametro
        """

        self.c.execute(query, params)

        return [
            dict(row)
            for row in self.c.fetchall()
        ]

    def fechar(self):
        self.conn.close()
