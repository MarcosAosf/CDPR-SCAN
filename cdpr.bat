@echo off
title CDPR-SCAN - Cisco Discovery Protocol Reporter

:: Elevacao automatica para Administrador (necessario para o Npcap/Scapy)
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo Solicitando permissoes de Administrador...
    powershell -Command "Start-Process '%~f0' -Verb RunAs"
    exit /b
)

:: Garante que o terminal rode dentro da pasta onde o script esta salvo
cd /d "%~dp0"

:: Se aberto por duplo clique (sem parametros), roda no modo interativo (-i)
if "%~1"=="" (
    py "%~dp0cdpr.py" -i
) else (
    py "%~dp0cdpr.py" %*
)

echo.
echo ========================================================
echo Execucao finalizada. Pressione qualquer tecla para sair.
echo ========================================================
pause >nul
