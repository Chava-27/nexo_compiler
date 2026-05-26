# nexo/cli.py
"""
CLI de NEXO — delega toda la lógica a run.py
para mantener un único punto de entrada consistente.
"""

import sys
import os

# Agregar el directorio del proyecto al path
_HERE = os.path.dirname(os.path.abspath(__file__))
_PROJECT = os.path.dirname(_HERE)
sys.path.insert(0, _PROJECT)

# Importar y ejecutar run.py
from run import main

if __name__ == "__main__":
    main()
