# semantic/symbol_table.py

from dataclasses import dataclass
from typing import Any, Optional, Dict


@dataclass
class Symbol:
    """
    Representa una entrada en la tabla de símbolos.
    """
    name: str
    type: str
    value: Any = None
    is_const: bool = False


class SymbolTable:
    """
    Tabla de símbolos con soporte de scopes (ámbitos).
    """

    def __init__(self):
        # Cada scope es un diccionario independiente
        self.scopes: list[Dict[str, Symbol]] = [{}]

    # ==========================================================
    # SCOPES
    # ==========================================================

    def enter_scope(self):
        """Crea un nuevo ámbito (ej: funciones, if, for)."""
        self.scopes.append({})

    def exit_scope(self):
        """Elimina el ámbito actual."""
        if len(self.scopes) > 1:
            self.scopes.pop()

    # ==========================================================
    # OPERACIONES PRINCIPALES
    # ==========================================================

    def define(self, symbol: Symbol):
        """
        Define una nueva variable en el scope actual.
        """
        current_scope = self.scopes[-1]

        if symbol.name in current_scope:
            raise Exception(f"Variable '{symbol.name}' ya definida en este scope")

        current_scope[symbol.name] = symbol

    def assign(self, name: str, value: Any):
        """
        Actualiza el valor de una variable.
        """
        symbol = self.lookup(name)

        if symbol is None:
            raise Exception(f"Variable '{name}' no definida")

        if symbol.is_const:
            raise Exception(f"No se puede reasignar la constante '{name}'")

        symbol.value = value

    def lookup(self, name: str) -> Optional[Symbol]:
        """
        Busca una variable desde el scope actual hacia arriba.
        """
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return None

    # ==========================================================
    # UTILIDAD
    # ==========================================================

    def current_scope(self):
        return self.scopes[-1]

    def __repr__(self):
        return f"SymbolTable(scopes={self.scopes})"