
"""Ejecutar desde la raíz:
PYTHONPATH=. .venv/bin/python -m unittest discover -s tests/integracion -v
"""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from xml.etree import ElementTree

from antlr4 import CommonTokenStream, FileStream

from gen.VizFlowLexer import VizFlowLexer
from gen.VizFlowParser import VizFlowParser
from vizflow.ast_nodes import Location
from vizflow.diagnostics import Diagnostic
from vizflow.frontend import CollectErrors
from vizflow.python_builder import PythonCodeBuilder
from vizflow.semantic_visitor import SemanticVisitor


RAIZ = Path(__file__).resolve().parents[2]
CASOS = Path(__file__).resolve().parent


@contextmanager
def etapa(nombre):
    print(f"[EN CURSO] {nombre}", flush=True)
    try:
        yield
    except Exception:
        print(f"[FALLO] {nombre}", flush=True)
        raise
    else:
        print(f"[OK] {nombre}", flush=True)


class TestIntegracionVizFlow(unittest.TestCase):

    def comprobar_diagnosticos(self, archivo, diagnosticos):
        self.assertFalse(
            diagnosticos,
            "\n".join(
                diagnostico.render(archivo.name)
                for diagnostico in diagnosticos
            ),
        )

    def analizar_lexico(self, entrada):
        lexer = VizFlowLexer(
            FileStream(str(entrada), encoding="utf-8")
        )
        errores = CollectErrors("léxico", "LEX001")
        lexer.removeErrorListeners()
        lexer.addErrorListener(errores)

        tokens = CommonTokenStream(lexer)
        tokens.fill()

        errores.diagnostics.extend(
            Diagnostic(
                "LEX001",
                f"Carácter no reconocido {token.text!r}.",
                Location(token.line, token.column + 1),
                "léxico",
            )
            for token in tokens.tokens
            if token.type == VizFlowLexer.ERROR_CHAR
        )

        return tokens, errores.diagnostics

    def analizar_sintaxis(self, entrada, tokens):
        parser = VizFlowParser(tokens)
        errores = CollectErrors("sintáctico", "SYN001")
        parser.removeErrorListeners()
        parser.addErrorListener(errores)

        arbol = parser.programa()
        return arbol, errores.diagnostics

    def test_pipeline_completo_con_dashboard(self):
        with tempfile.TemporaryDirectory(
            prefix="vizflow-integracion-"
        ) as temporal:
            carpeta = Path(temporal)
            entrada = carpeta / "pipeline_completo.vf"

            shutil.copyfile(CASOS / entrada.name, entrada)
            shutil.copyfile(CASOS / "ventas.csv", carpeta / "ventas.csv")

            print(
                f"\nPrograma de integración: {entrada.name}",
                flush=True,
            )

            with etapa("1/6 Análisis léxico"):
                tokens, errores = self.analizar_lexico(entrada)
                self.comprobar_diagnosticos(entrada, errores)

            with etapa("2/6 Análisis sintáctico"):
                arbol, errores = self.analizar_sintaxis(
                    entrada, tokens
                )
                self.comprobar_diagnosticos(entrada, errores)

            with etapa("3/6 Análisis semántico"):
                analisis = SemanticVisitor(carpeta).visit(arbol)
                self.comprobar_diagnosticos(
                    entrada, analisis.diagnostics
                )

            with etapa("4/6 Generación de código Python"):
                codigo = PythonCodeBuilder().generate(
                    analisis.program
                )
                self.assertTrue(
                    codigo.strip(),
                    "El generador devolvió código vacío.",
                )

                programa_python = carpeta / "pipeline_completo.py"
                compile(codigo, programa_python.name, "exec")
                programa_python.write_text(
                    codigo, encoding="utf-8"
                )

                print(
                    f"\nCódigo Python generado:\n{codigo}",
                    flush=True,
                )

            with etapa("5/6 Ejecución del código Python"):
                entorno = os.environ.copy()
                rutas_python = [str(RAIZ)]

                if entorno.get("PYTHONPATH"):
                    rutas_python.append(entorno["PYTHONPATH"])

                entorno["PYTHONPATH"] = os.pathsep.join(rutas_python)
                entorno["PYTHONIOENCODING"] = "utf-8"
                entorno["MPLCONFIGDIR"] = str(
                    carpeta / "matplotlib"
                )

                resultado = subprocess.run(
                    [sys.executable, str(programa_python)],
                    cwd=carpeta,
                    env=entorno,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    timeout=30,
                )

                self.assertEqual(
                    resultado.returncode,
                    0,
                    f"Python terminó con código "
                    f"{resultado.returncode}.\n"
                    f"Salida: {resultado.stdout}\n"
                    f"Errores: {resultado.stderr}",
                )

            with etapa("6/6 Verificación del dashboard HTML"):
                salida = carpeta / "pipeline_completo"
                dashboard = salida / "dashboard.html"

                self.assertTrue(
                    dashboard.is_file(),
                    "No se generó vizflow_output/dashboard.html.",
                )

                html = dashboard.read_text(encoding="utf-8")
                self.assertIn("VizFlow Dashboard", html)
                self.assertIn(
                    "<table",
                    html,
                    "El dashboard no incluye la tabla de resultados.",
                )

                inicio_tabla = html.index("<table")
                fin_tabla = (
                    html.index("</table>", inicio_tabla)
                    + len("</table>")
                )

                tabla = ElementTree.fromstring(
                    html[inicio_tabla:fin_tabla]
                )

                columnas = [
                    columna.text
                    for columna in tabla.findall("./thead/tr/th")
                ]

                self.assertEqual(
                    columnas,
                    ["region", "monto_doble"],
                )

                filas = [
                    tuple(celda.text for celda in fila.findall("td"))
                    for fila in tabla.findall("./tbody/tr")
                ]

                self.assertCountEqual(
                    filas,
                    [
                        ("Arequipa", "600"),
                        ("Cusco", "240"),
                        ("Lima", "700"),
                    ],
                )

                print(
                    f"Totales verificados por región: {dict(filas)}",
                    flush=True,
                )

                grafico = Path("plots/grafico_bar_1.png")

                self.assertIn(grafico.as_posix(), html)
                self.assertTrue(
                    (salida / grafico).is_file(),
                    "Falta el gráfico enlazado en el HTML.",
                )

                with (salida / grafico).open("rb") as imagen:
                    self.assertEqual(
                        imagen.read(8),
                        b"\x89PNG\r\n\x1a\n",
                        "El gráfico no es un PNG.",
                    )

                print(
                    "Dashboard generado en "
                    "vizflow_output/dashboard.html con su gráfico.",
                    flush=True,
                )

    def test_programas_invalidos_se_detienen_en_su_etapa(self):
        casos = [
            ("error_lexico.vf", "léxico"),
            ("error_sintactico.vf", "sintáctico"),
            ("error_semantico.vf", "semántico"),
        ]

        for nombre, etapa_esperada in casos:
            with self.subTest(archivo=nombre):
                with tempfile.TemporaryDirectory(
                    prefix="vizflow-error-"
                ) as temporal:
                    carpeta = Path(temporal)
                    entrada = carpeta / nombre

                    shutil.copyfile(CASOS / nombre, entrada)
                    shutil.copyfile(
                        CASOS / "ventas.csv",
                        carpeta / "ventas.csv",
                    )

                    print(
                        f"\nPrograma de prueba: {nombre}",
                        flush=True,
                    )

                    programa_python = (
                        carpeta / f"{entrada.stem}.py"
                    )

                    with etapa("1/3 Análisis léxico"):
                        tokens, errores_lexicos = (
                            self.analizar_lexico(entrada)
                        )

                        if etapa_esperada == "léxico":
                            self.assertTrue(errores_lexicos)
                            print(
                                "[RECHAZADO] Error léxico detectado.",
                                flush=True,
                            )

                        else:
                            self.comprobar_diagnosticos(
                                entrada, errores_lexicos
                            )

                    if etapa_esperada != "léxico":
                        with etapa("2/3 Análisis sintáctico"):
                            arbol, errores_sintacticos = (
                                self.analizar_sintaxis(
                                    entrada, tokens
                                )
                            )

                            if etapa_esperada == "sintáctico":
                                self.assertTrue(errores_sintacticos)
                                print(
                                    "[RECHAZADO] Error sintáctico detectado.",
                                    flush=True,
                                )

                            else:
                                self.comprobar_diagnosticos(
                                    entrada, errores_sintacticos
                                )

                    if etapa_esperada == "semántico":
                        with etapa("3/3 Análisis semántico"):
                            analisis = SemanticVisitor(
                                carpeta
                            ).visit(arbol)

                            self.assertTrue(
                                analisis.diagnostics,
                                "Se esperaba un error semántico.",
                            )

                            print(
                                "[RECHAZADO] Error semántico detectado.",
                                flush=True,
                            )

                    self.assertFalse(
                        programa_python.exists(),
                        "No debería generarse código Python "
                        "para un programa inválido.",
                    )

                    print(
                        "[OK] No se generó ningún archivo Python.",
                        flush=True,
                    )


if __name__ == "__main__":
    unittest.main()

