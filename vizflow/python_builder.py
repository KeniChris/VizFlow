
"""Emisor de instrucciones Python para el compilador VizFlow."""

from pathlib import Path

from .codegen_visitor import CodeGenVisitor


class PythonCodeBuilder:

    def __init__(self, base_dir: Path | None = None):
        self.base_dir = base_dir
        self.project_dir = Path(__file__).resolve().parents[1]
        self._reset()

    def _reset(self):
        self.lines = []
        self.indent_level = 0

    def _indent(self):
        return "    " * self.indent_level

    def emit(self, instruction=""):
        """Agrega una instrucción al código generado."""
        self.lines.append(self._indent() + instruction)

    def indent(self):
        self.indent_level += 1

    def dedent(self):
        self.indent_level = max(0, self.indent_level - 1)

    

    def generate(self, program) -> str:
        """Genera código Python recorriendo el AST."""
        self._reset()

        visitor = CodeGenVisitor(self)

        self.emit("import pandas as pd")
        self.emit("from pathlib import Path")
        self.emit("")
        self.emit(
            "OUTPUT_DIR = "
            "Path(__file__).resolve().parent / Path(__file__).stem"
        )
        self.emit("PLOTS_DIR = OUTPUT_DIR / 'plots'")
        self.emit("PLOTS_DIR.mkdir(parents=True, exist_ok=True)")
        self.emit("")

        visitor.visit(program)

        self.emit("")

        if visitor.dashboard_requested:
            self.emit('print("\\nDashboard generado correctamente.")')
            self.emit("import webbrowser")
            self.emit(
                "webbrowser.open((OUTPUT_DIR / 'dashboard.html').resolve().as_uri())"
            )
        else:
            self.emit('print("\\n=== RESULTADO DEL ANÁLISIS ===")')
            self.emit(
                f"print({visitor.dataframe_name}.to_string(index=False))"
            )

            if visitor.plots:
                self.emit(
                    'print(f"\\nGráficos guardados en: {PLOTS_DIR}")'
                )

        return "\n".join(self.lines) + "\n"



