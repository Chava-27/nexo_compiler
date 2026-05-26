# NEXO Compiler

Un compilador completo para el lenguaje de programación **Nexo** (`.nx`), implementado en Python desde cero como proyecto académico de *Lenguajes y Autómatas II*.

El compilador incluye todas las fases clásicas: análisis léxico, sintáctico y semántico, generación de código intermedio (bytecode), optimización y ejecución sobre una máquina virtual de pila propia.

---

## Características del lenguaje

- Variables (`var`) y constantes (`const`)
- Tipos: entero, flotante, cadena, booleano, carácter
- Operadores aritméticos, relacionales y lógicos
- Estructuras de control: `if / else`, `swich`, `for / range`
- Funciones con `func` y `return`
- Manejo de errores con `try / catch`
- Control de flujo: `break`, `continue`
- Salida formateada: `print`, `print_f`

```nexo
// Ejemplo básico
var nombre = "NEXO"
var version = 1.0
const MAX = 100

print(nombre)
print(version)

func saludar(x) {
    print("Hola, " + x)
}

saludar(nombre)
```

---

## Arquitectura del compilador

```
Fuente (.nx)
    │
    ▼
[1] Lexer           →  Tokens
[2] Parser          →  AST (Árbol de Sintaxis Abstracta)
[3] SemanticAnalyzer→  Tabla de símbolos + validaciones
[4] BytecodeGenerator→ Bytecode intermedio (lista de instrucciones)
[4.5] Optimizer     →  Bytecode optimizado
[5] NexoVM          →  Ejecución (máquina virtual de pila)
[6] NexoDebugger    →  Reporte completo en debug/
```

### Módulos

| Módulo | Descripción |
|:---:|:---:|
| `lexer/` | Análisis léxico: tokenización del fuente |
| `parser/` | Análisis sintáctico: construcción del AST |
| `nexo_ast/` | Nodos del árbol de sintaxis abstracta |
| `semantic/` | Análisis semántico y tabla de símbolos |
| `codegen/` | Generación de bytecode para la VM |
| `optimizer/` | Optimización de bytecode |
| `vm/` | Máquina virtual de pila (`NexoVM`) |
| `debug/` | Generador de reportes de compilación |
| `runtime/` | Lanzador pre-compilado con PyInstaller |
| `tests/` | Archivos `.nx` de prueba |

---

## Instalación

### Requisitos

- **Python 3.10 o superior** — el compilador en sí no necesita dependencias externas (solo librería estándar).
- **Windows** — el flujo principal usa `nexo.bat` y genera `.exe` y `.bat` para distribución. En Linux/macOS puedes invocar `python run.py` directamente.
- *(Opcional)* PyInstaller — solo si necesitas recompilar el `runtime_launcher.exe`.

### Paso 1: Clonar el repositorio

```bash
git clone https://github.com/tu-usuario/nexo_compiler.git
cd nexo_compiler
```

### Paso 2: Agregar `nexo` al PATH de Windows

El comando `nexo` funciona porque `nexo.bat` actúa como punto de entrada y debe estar accesible desde cualquier terminal. Para eso, agrega la carpeta raíz del proyecto a las variables de entorno de Windows:

1. Abre **Configuración del sistema avanzada** → **Variables de entorno**.
2. En *Variables del sistema*, selecciona `Path` y haz clic en **Editar**.
3. Haz clic en **Nuevo** y agrega la ruta completa al proyecto, por ejemplo:
   ```
   C:\Users\TuUsuario\nexo_compiler
   ```
4. Acepta y **abre una nueva terminal** (CMD o PowerShell) para que el cambio surta efecto.

Verifica que funciona:

```bash
nexo
```

Deberías ver el mensaje de ayuda del compilador.

### Paso 3 (opcional): Entorno virtual para desarrollo

Si planeas modificar el compilador o recompilar el runtime con PyInstaller:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install pyinstaller
```

---

## Uso

### Compilar y ejecutar un archivo `.nx`

Genera el reporte de debug, el archivo objeto y ejecuta el programa:

```bash
nexo archivo.nx
```

Salidas en `debug/<nombre>/`:
- `dbg_<nombre>.txt` — reporte completo de todas las fases
- `cod_obj_<nombre>.obj` — bytecode en formato JSON

### Compilar y generar un ejecutable distribuible

```bash
nexo build archivo.nx
```

Genera en `dist/<nombre>/`:
- `<nombre>.exe` — lanzador independiente (no requiere Python)
- `<nombre>.obj` — bytecode del programa
- `ejecutar.bat` — script para ejecutar con doble clic

### Ejecutar directamente desde un `.obj`

```bash
nexo --obj dist/miprograma/miprograma.obj
```

---

## Archivos de prueba

La carpeta `tests/` contiene 19 programas de ejemplo:

| Archivo | Qué prueba |
|:---:|:---:|
| `01.nx` | Variables, constantes y tipos básicos |
| `02.nx` | Declaración múltiple de variables |
| `03.nx` | Operadores aritméticos |
| `04.nx` | Operadores relacionales |
| `05.nx` | Estructuras condicionales `if / else` |
| `06.nx` | Bucles `for / range` |
| `07.nx` | Funciones y `return` |
| `08.nx` | `try / catch` |
| … | … |
| `19.nx` | Programa complejo integrador |

Para probar cualquiera de ellos desde la raíz del proyecto:

```bash
nexo tests/01.nx
nexo tests/19.nx
```

---

## Estructura del proyecto

```
nexo_compiler/
├── nexo.bat                  # Comando principal (agregar al PATH)
├── run.py                    # Orquestador del compilador
├── main.py                   # Script de prueba rápida (dev)
│
├── lexer/                    # Análisis léxico
├── parser/                   # Análisis sintáctico
├── nexo_ast/                 # Nodos del AST
├── semantic/                 # Análisis semántico
├── codegen/                  # Generación de bytecode
├── optimizer/                # Optimización
├── vm/                       # Máquina virtual de pila
├── debug/                    # Generador de reportes
│
├── nexo/                     # Paquete Python (entrada alternativa)
│   ├── cli.py
│   └── __main__.py
│
├── runtime/                  # Runtime pre-compilado
│   ├── runtime_launcher.py
│   ├── runtime_launcher.spec
│   └── dist/
│       └── runtime_launcher.exe   # Lanzador pre-compilado
│
├── tests/                    # Programas .nx de prueba
├── debug/                    # Salidas de debug (generado, no versionado)
└── dist/                     # Builds distribuibles (generado, no versionado)
```

---

## Recompilar el runtime (opcional)

El archivo `runtime/dist/runtime_launcher.exe` es el lanzador que se empaqueta junto con los `.obj` al hacer `nexo build`. Viene pre-compilado en el repo. Si necesitas regenerarlo:

```bash
cd runtime
pyinstaller runtime_launcher.spec
```

El nuevo ejecutable quedará en `runtime/dist/runtime_launcher.exe`.

---

## Tecnologías

- **Python 3.10+** — lenguaje de implementación
- **PyInstaller** — empaquetado del runtime como `.exe` standalone
- Librería estándar únicamente (`json`, `sys`, `os`, `shutil`, `io`, `time`, `contextlib`)

---

## Contexto académico

Proyecto desarrollado para la materia *Lenguajes y Autómatas II*. Implementa las fases clásicas de un compilador moderno con un lenguaje de programación de propósito general diseñado desde cero.