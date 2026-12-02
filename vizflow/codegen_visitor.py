
"""Visitador del AST de VizFlow y traductor a instrucciones Python."""

from decimal import Decimal

from . import ast_nodes as ast


class CodeGenVisitor:
    def __init__(self, builder):
        self.builder = builder
        self.dataframe_name = "df"
        self.plots = []
        self.plot_counters = {}
        self.operations = []
        self.main_variable = None
        self.dashboard_requested = False

    def visit(self, node):
        """Recorre el AST y genera instrucciones Python."""
        if isinstance(node, ast.Program):
            for statement in node.statements:
                self.visit(statement)

        elif isinstance(node, ast.LoadDataset):
            self.visit_load_dataset(node)

        elif isinstance(node, ast.Pipeline):
            self.dataframe_name = node.dataset
            for operation in node.operations:
                self.visit(operation)

        elif isinstance(node, ast.Filter):
            self.visit_filter(node)

        elif isinstance(node, ast.Transform):
            self.visit_transform(node)

        elif isinstance(node, ast.GroupBy):
            self.visit_group_by(node)

        elif isinstance(node, ast.Plot):
            self.visit_plot(node)

        elif isinstance(node, ast.Dashboard):
            self.visit_dashboard()

        else:
            raise NotImplementedError(
                f"Generación no implementada para {type(node).__name__}"
            )

    def visit_load_dataset(self, node):
        # Actualizar el nombre del DataFrame principal
        self.dataframe_name = node.name

        path = node.path

        if self.builder.base_dir is not None:
            path = str((self.builder.base_dir / path).resolve())

        self.builder.emit(
            f"{node.name} = pd.read_csv({path!r})"
        )

        self.operations.append({
            "type": "LOAD",
            "description": f"Cargar dataset desde {node.path}"
        })

    def visit_filter(self, node):
        condition = self.build_expression(node.condition)

        self.builder.emit(
            f"{self.dataframe_name} = "
            f"{self.dataframe_name}[{condition}]"
        )

        self.operations.append({
            "type": "FILTER",
            "description": f"Filtrar registros donde {condition}"
        })

    def visit_transform(self, node):
        expression = self.build_expression(node.expression)

        if self.main_variable is None:
            self.main_variable = node.target

        self.builder.emit(
            f"{self.dataframe_name}[{node.target!r}] = "
            f"{expression}"
        )

        self.operations.append({
            "type": "TRANSFORM",
            "description": (
                f"Asignar {expression} a la columna {node.target}"
            )
        })

    def visit_group_by(self, node):
        if len(node.aggregates) != 1:
            raise NotImplementedError(
                "GROUP_BY actualmente admite una agregación."
            )

        aggregate = node.aggregates[0]

        if aggregate.function == "COUNT":
            output_name = f"total_{self.dataframe_name}"
            self.main_variable = output_name

            self.builder.emit(
                f"{self.dataframe_name} = "
                f"{self.dataframe_name}.groupby({node.column!r})"
                f".size().reset_index(name={output_name!r})"
            )

        else:
            functions = {
                "SUM": "sum",
                "AVG": "mean",
                "MIN": "min",
                "MAX": "max"
            }

            function = functions.get(aggregate.function)

            if function is None:
                raise ValueError(
                    f"Agregación no soportada: {aggregate.function}"
                )

            if (
                len(aggregate.arguments) != 1
                or not isinstance(aggregate.arguments[0], ast.Column)
            ):
                raise ValueError(
                    "La agregación necesita una columna como argumento."
                )

            column = aggregate.arguments[0].name
            self.main_variable = column

            self.builder.emit(
                f"{self.dataframe_name} = "
                f"{self.dataframe_name}.groupby("
                f"{node.column!r}, as_index=False)"
                f".agg(**{{{column!r}: ({column!r}, {function!r})}})"
            )

        self.operations.append({
            "type": "GROUP_BY",
            "description": (
                f"Agrupar por {node.column} "
                f"utilizando {aggregate.function}"
            )
        })

    def visit_plot(self, node):
        functions = {
            "BAR": "bar",
            "LINE": "line",
            "SCATTER": "scatter"
        }

        kind = functions.get(node.kind)

        if kind is None:
            raise NotImplementedError(
                f"Gráfico todavía no implementado: {node.kind}"
            )

        x = node.axes[0].expression.name
        y = node.axes[1].expression.name

        self.main_variable = y

        self.builder.emit("import matplotlib")
        self.builder.emit("matplotlib.use('Agg')")
        self.builder.emit("import matplotlib.pyplot as plt")
        self.builder.emit("")

        self.builder.emit(
            f"{self.dataframe_name}.plot("
            f"kind={kind!r}, x={x!r}, y={y!r})"
        )
        self.builder.emit("plt.tight_layout()")

        self.plot_counters[kind] = (
            self.plot_counters.get(kind, 0) + 1
        )

        filename = (
            f"grafico_{kind}_{self.plot_counters[kind]}.png"
        )

        self.builder.emit(
            f"plt.savefig(str(PLOTS_DIR / {filename!r}))"
        )
        self.builder.emit("plt.close()")

        self.plots.append(filename)

        self.operations.append({
            "type": "PLOT",
            "description": f"Generar gráfico de tipo {node.kind}"
        })

    def visit_dashboard(self):
        self.dashboard_requested = True

        if self.builder.base_dir is not None:
            project_dir = str(
                self.builder.project_dir
            )
            self.builder.emit("import sys")
            self.builder.emit(
                f"sys.path.insert(0, {project_dir!r})"
            )

        self.builder.emit(
            "from vizflow.dashboard_builder "
            "import generate_dashboard"
        )
        self.builder.emit("")

        self.builder.emit(
            f"generate_dashboard("
            f"{self.dataframe_name}, "
            f"plots={self.plots!r}, "
            f"operations={self.operations!r}, "
            f"main_variable={self.main_variable!r}, "
            f"output_dir=OUTPUT_DIR)"
        )

    def build_expression(self, node):
        if isinstance(node, ast.Literal):
            return self.visit_literal(node)

        if isinstance(node, ast.Column):
            return self.visit_column(node)

        if isinstance(node, ast.Unary):
            return self.visit_unary(node)

        if isinstance(node, ast.Binary):
            return self.visit_binary(node)

        raise TypeError(
            f"Expresión no soportada: {type(node).__name__}"
        )

    def visit_literal(self, node):
        if isinstance(node.value, Decimal):
            return str(node.value)
        return repr(node.value)

    def visit_column(self, node):
        return f"{self.dataframe_name}[{node.name!r}]"

    def visit_unary(self, node):
        operand = self.build_expression(node.operand)

        operators = {
            "NOT": "~",
            "-": "-",
            "+": "+"
        }

        operator = operators.get(node.operator)

        if operator is None:
            raise ValueError(
                f"Operador unario no soportado: {node.operator}"
            )

        return f"({operator}{operand})"

    def visit_binary(self, node):
        left = self.build_expression(node.left)
        right = self.build_expression(node.right)

        operators = {
            "AND": "&",
            "OR": "|",
            "==": "==",
            "!=": "!=",
            "<": "<",
            ">": ">",
            "<=": "<=",
            ">=": ">=",
            "+": "+",
            "-": "-",
            "*": "*",
            "/": "/"
        }

        operator = operators.get(node.operator)

        if operator is None:
            raise ValueError(
                f"Operador binario no soportado: {node.operator}"
            )

        return f"({left} {operator} {right})"

