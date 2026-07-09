@echo off
title Instalador Npcap - MonkeyMental CDPR
echo.
echo  Iniciando download e instalacao do Npcap...
echo  (Pode aparecer janela de permissao UAC - clique em Sim)
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0instalar_npcap.ps1"
