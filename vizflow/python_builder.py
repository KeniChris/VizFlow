"""Acumula líneas de Python y devuelve el código como texto."""


class PythonCodeBuilder:
    def __init__(self):
        self.lines: list[str] = []

    def emit(self, line: str) -> None:
        self.lines.append(line)

    def render(self) -> str:
        return "\n".join(self.lines) + "\n"
