"""Visita las reglas de VizFlow y delega la emisión de Python al builder."""

from gen.VizFlowParserVisitor import VizFlowParserVisitor

from . import ast_nodes as ast
from .ast_builder import ASTBuilder


class CodeGenVisitor(VizFlowParserVisitor):
    def __init__(self, builder):
        self.builder = builder
        self.ast_builder = ASTBuilder()

    def visit(self, node):
        # Los consumidores que ya tienen un AST también pueden generar Python.
        if isinstance(node, ast.Node):
            return self.visit_ast(node)
        return super().visit(node)

    def visitDeclaracionDataset(self, ctx):
        self.visit_ast(self.ast_builder.visitDeclaracionDataset(ctx))

    def visitPipeline(self, ctx):
        self.builder.dataframe_name = ctx.ID().getText()
        self.visitChildren(ctx)

    def visitFilterOp(self, ctx):
        self.visit_ast(self.ast_builder.visitFilterOp(ctx))

    def visitTransformOp(self, ctx):
        self.visit_ast(self.ast_builder.visitTransformOp(ctx))

    def visitGroupByOp(self, ctx):
        self.visit_ast(self.ast_builder.visitGroupByOp(ctx))

    def visitPlotOp(self, ctx):
        self.visit_ast(self.ast_builder.visitPlotOp(ctx))

    def visitDashboardOpcional(self, ctx):
        if ctx.DASHBOARD() is not None:
            self.builder.emit_dashboard()

    def visit_ast(self, node):
        if isinstance(node, ast.Program):
            for statement in node.statements:
                self.visit_ast(statement)
        elif isinstance(node, ast.Pipeline):
            self.builder.dataframe_name = node.dataset
            for operation in node.operations:
                self.visit_ast(operation)
        elif isinstance(node, ast.LoadDataset):
            self.builder.emit_load_dataset(node)
        elif isinstance(node, ast.Filter):
            self.builder.emit_filter(node)
        elif isinstance(node, ast.Transform):
            self.builder.emit_transform(node)
        elif isinstance(node, ast.GroupBy):
            self.builder.emit_group_by(node)
        elif isinstance(node, ast.Plot):
            self.builder.emit_plot(node)
        elif isinstance(node, ast.Dashboard):
            self.builder.emit_dashboard()
        else:
            raise NotImplementedError(f"Generación no implementada para {type(node).__name__}.")
