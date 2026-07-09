@echo off
title CDPR Launcher

:: Se foi executado com duplo-clique (sem argumentos)
if "%~1"=="" (
    echo ==================================================
    echo  Bem-vindo ao CDPR - Cisco Discovery Protocol
    echo  Feito por Marcos Aosf - Versao 1.0 cdpr Windows
    echo ==================================================
    echo.
    echo  Como usar:
    echo    cdpr -l              ^(Listar interfaces^)
    echo    cdpr -d Ethernet     ^(Capturar na rede cabeada^)
    echo    cdpr -d "Wi-Fi"      ^(Capturar na rede sem fio^)
    echo.
    echo  Voce ja pode digitar os comandos 'cdpr' abaixo.
    echo.
    cmd /k "cd /d "%~dp0" & prompt CDPR $G & doskey cdpr=py "%~dp0cdpr.py" $*"
) else (
    py "%~dp0cdpr.py" %*
)
