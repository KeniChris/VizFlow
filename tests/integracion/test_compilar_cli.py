"""Prueba el comando que se usa durante la demostración."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[2]
CASOS = Path(__file__).resolve().parent


class TestCompilarCLI(unittest.TestCase):
    def setUp(self):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.carpeta = Path(temporal.name)
        self.salida = self.carpeta / "salida.py"
        self.entrada = self.carpeta / "fuentes" / "pipeline_completo.vf"
        self.entrada.parent.mkdir()
        shutil.copyfile(CASOS / self.entrada.name, self.entrada)
        shutil.copyfile(CASOS / "ventas.csv", self.entrada.parent / "ventas.csv")

    def ejecutar(self, *args):
        entorno = os.environ.copy()
        entorno.pop("PYTHONPATH", None)
        return subprocess.run(
            [sys.executable, *args],
            cwd=self.carpeta,
            env=entorno,
            capture_output=True,
            text=True,
            timeout=30,
        )

    def test_compila_y_ejecuta_python_por_separado(self):
        # Simula la modificación en vivo pedida para la demostración.
        fuente = self.entrada.read_text(encoding="utf-8")
        self.entrada.write_text(fuente.replace("monto > 100", "monto > 150"), encoding="utf-8")
        compilacion = self.ejecutar(RAIZ / "main.py", "--compilar", self.entrada)
        self.assertEqual(compilacion.returncode, 0, compilacion.stderr)
        self.assertTrue(self.salida.is_file())
        dashboard = self.carpeta / "vizflow_output" / "dashboard.html"
        self.assertFalse(dashboard.exists())

        ejecucion = self.ejecutar(self.salida)
        self.assertEqual(ejecucion.returncode, 0, ejecucion.stderr)
        html = dashboard.read_text(encoding="utf-8")
        self.assertIn("<td>Arequipa</td>", html)
        self.assertIn("<td>Lima</td>", html)
        self.assertIn("<td>400</td>", html)
        self.assertNotIn("<td>Cusco</td>", html)

    def test_rechaza_entradas_invalidas_sin_generar_python(self):
        casos = [
            ("@", "LEX001"),
            ("ventas |> GROUP_BY(region, COUNT(monto));", "SYN001"),
            ("fantasma |> FILTER(monto > 100);", "SEM001"),
        ]
        for fuente, codigo in casos:
            with self.subTest(codigo=codigo):
                self.entrada.write_text(fuente, encoding="utf-8")
                resultado = self.ejecutar(RAIZ / "main.py", "--compilar", self.entrada)
                self.assertNotEqual(resultado.returncode, 0)
                self.assertIn(codigo, resultado.stderr)
                self.assertFalse(self.salida.exists())
