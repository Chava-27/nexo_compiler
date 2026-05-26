# semantic/semantic_error.py


class SemanticError(Exception):
    """
    Excepción para errores semánticos en el lenguaje NEXO.
    Se lanza cuando el código es sintácticamente correcto,
    pero no tiene sentido en ejecución.
    """

    def __init__(self, message: str, line: int = None, column: int = None):
        self.message = message
        self.line = line
        self.column = column

    def __str__(self):
        location = ""

        if self.line is not None:
            location += f"Línea {self.line}"

        if self.column is not None:
            location += f", Columna {self.column}"

        if location:
            return f"[SemanticError] {location}: {self.message}"

        return f"[SemanticError]: {self.message}"