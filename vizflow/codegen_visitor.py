"""Visita las reglas de VizFlow y traduce sus operaciones a Python."""

from decimal import Decimal
from pathlib import Path

from gen.VizFlowParserVisitor import VizFlowParserVisitor

from . import ast_nodes as ast
from .ast_builder import ASTBuilder
from .python_builder import PythonCodeBuilder


AGGREGATES = {"SUM": "sum", "AVG": "mean", "MIN": "min", "MAX": "max"}
PLOT_KINDS = {"BAR": "bar", "LINE": "line", "SCATTER": "scatter"}


class CodeGenVisitor(VizFlowParserVisitor):
    def __init__(self, builder: PythonCodeBuilder, base_dir: Path | None = None):
        self.builder = builder
        self.base_dir = base_dir
        self.ast_builder = ASTBuilder()
        self.dataframe_name = "df"
        self.plots: list[str] = []
        self.plot_counters: dict[str, int] = {}
        self.operations: list[dict[str, str]] = []
        self.main_variable: str | None = None

    def visitPrograma(self, ctx):
        self.builder.emit("import pandas as pd")
        self.builder.emit("")
        self.visitChildren(ctx)

    def visitDeclaracionDataset(self, ctx):
        node = self.ast_builder.visitDeclaracionDataset(ctx)
        path = node.path
        if self.base_dir is not None:
            path = str((self.base_dir / path).resolve())
        self.builder.emit(f"{node.name} = pd.read_csv({path!r})")
        self.record_operation("LOAD", f"Cargar dataset desde {node.path}")

    def visitPipeline(self, ctx):
        self.dataframe_name = ctx.ID().getText()
        self.visitChildren(ctx)

    def visitFilterOp(self, ctx):
        node = self.ast_builder.visitFilterOp(ctx)
        condition = self.build_expression(node.condition)
        self.builder.emit(f"{self.dataframe_name} = {self.dataframe_name}[{condition}]")
        self.record_operation("FILTER", f"Filtrar registros donde {condition}")

    def visitTransformOp(self, ctx):
        node = self.ast_builder.visitTransformOp(ctx)
        expression = self.build_expression(node.expression)
        if self.main_variable is None:
            self.main_variable = node.target
        self.builder.emit(f"{self.dataframe_name}[{node.target!r}] = {expression}")
        self.record_operation("TRANSFORM", f"Asignar {expression} a la columna {node.target}")

    def visitGroupByOp(self, ctx):
        node = self.ast_builder.visitGroupByOp(ctx)
        aggregate = node.aggregates[0]
        dataset = self.dataframe_name

        if aggregate.function == "COUNT":
            self.main_variable = f"total_{dataset}"
            self.builder.emit(
                f"{dataset} = {dataset}.groupby({node.column!r})"
                f".size().reset_index(name={self.main_variable!r})"
            )
        else:
            column = aggregate.arguments[0].name
            self.main_variable = column
            function = AGGREGATES[aggregate.function]
            self.builder.emit(
                f"{dataset} = {dataset}.groupby({node.column!r}, as_index=False)"
                f".agg(**{{{column!r}: ({column!r}, {function!r})}})"
            )

        self.record_operation("GROUP_BY", f"Agrupar por {node.column} utilizando {aggregate.function}")

    def visitPlotOp(self, ctx):
        node = self.ast_builder.visitPlotOp(ctx)
        kind = PLOT_KINDS[node.kind]
        x = node.axes[0].expression.name
        y = node.axes[1].expression.name
        self.main_variable = y

        number = self.plot_counters.get(kind, 0) + 1
        self.plot_counters[kind] = number
        filename = f"grafico_{kind}_{number}.png"

        self.builder.emit("import matplotlib")
        self.builder.emit("matplotlib.use('Agg')")
        self.builder.emit("import matplotlib.pyplot as plt")
        self.builder.emit("")
        self.builder.emit(f"{self.dataframe_name}.plot(kind={kind!r}, x={x!r}, y={y!r})")
        self.builder.emit("plt.tight_layout()")
        self.builder.emit(f"plt.savefig({filename!r})")
        self.builder.emit("plt.close()")

        self.plots.append(filename)
        self.record_operation("PLOT", f"Generar gráfico de tipo {node.kind}")

    def visitDashboardOpcional(self, ctx):
        if ctx.DASHBOARD() is None:
            return
        if self.base_dir is not None:
            project_dir = str(Path(__file__).resolve().parents[1])
            self.builder.emit("import sys")
            self.builder.emit(f"sys.path.insert(0, {project_dir!r})")
        self.builder.emit("from vizflow.dashboard_builder import generate_dashboard")
        self.builder.emit("")
        self.builder.emit(
            f"generate_dashboard({self.dataframe_name}, "
            f"plots={self.plots!r}, operations={self.operations!r},"
            f"main_variable={self.main_variable!r})"
        )

    def record_operation(self, kind: str, description: str) -> None:
        self.operations.append({"type": kind, "description": description})

    def build_expression(self, node: ast.Node) -> str:
        if isinstance(node, ast.Literal):
            return str(node.value) if isinstance(node.value, Decimal) else repr(node.value)
        if isinstance(node, ast.Column):
            return f"{self.dataframe_name}[{node.name!r}]"
        if isinstance(node, ast.Unary):
            operator = {"NOT": "~", "-": "-", "+": "+"}[node.operator]
            return f"({operator}{self.build_expression(node.operand)})"
        if isinstance(node, ast.Binary):
            operator = {"AND": "&", "OR": "|"}.get(node.operator, node.operator)
            left = self.build_expression(node.left)
            right = self.build_expression(node.right)
            return f"({left} {operator} {right})"
        raise TypeError(f"Expresión no soportada: {type(node).__name__}")
