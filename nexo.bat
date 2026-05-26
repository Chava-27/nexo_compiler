@echo off
setlocal

set NEXO_DIR=%~dp0
set ARGS=%*

if "%ARGS%"=="" (
    echo NEXO Compiler — Lenguajes y Automatas II
    echo.
    echo Uso:
    echo   nexo archivo.nx            ^> compilar, ejecutar y generar debug
    echo   nexo build archivo.nx      ^> compilar y generar exe distribuible
    echo   nexo --obj archivo.obj     ^> ejecutar directamente desde .obj
    exit /b 0
)

python3 "%NEXO_DIR%run.py" %ARGS%
endlocal
