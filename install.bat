@echo off
setlocal EnableDelayedExpansion
title CDPR Setup - MonkeyMental

echo.
echo  ==================================================
echo   CDPR 2.4 - Cisco Discovery Protocol Reporter
echo   MonkeyMental Development Group
echo  ==================================================
echo.

:: Use %~dp0 directly - always has trailing backslash, which is fine
set "SCRIPT_DIR=%~dp0"
set "NPCAP_URL=https://npcap.com/dist/npcap-1.88.exe"
set "NPCAP_FILE=%SCRIPT_DIR%npcap-installer.exe"
set "DESKTOP=%USERPROFILE%\Desktop"
set "PYTHON_CMD="

:: ==================================================================
:: STEP 1 - Detect Python
:: ==================================================================
echo  [1/4] Verificando Python...
echo.

py --version >nul 2>&1
if not errorlevel 1 (
    set "PYTHON_CMD=py"
    goto :python_ok
)

python --version >nul 2>&1
if not errorlevel 1 (
    set "PYTHON_CMD=python"
    goto :python_ok
)

python3 --version >nul 2>&1
if not errorlevel 1 (
    set "PYTHON_CMD=python3"
    goto :python_ok
)

:: Python nao encontrado no PATH - procurar instalador no Desktop
echo  Python nao encontrado no PATH.
echo  Procurando instalador no Desktop: %DESKTOP%
echo.

set "PYTHON_INSTALLER="
for %%F in ("%DESKTOP%\python-*.exe") do (
    if exist "%%F" (
        set "PYTHON_INSTALLER=%%F"
    )
)

if "!PYTHON_INSTALLER!"=="" (
    echo  [ERRO] Nenhum instalador Python encontrado no Desktop!
    echo.
    echo  Por favor baixe Python 3 em:
    echo    https://www.python.org/downloads/
    echo.
    echo  Salve no Desktop e execute este script novamente.
    echo.
    start https://www.python.org/downloads/
    pause
    exit /b 1
)

echo  Instalador encontrado: !PYTHON_INSTALLER!
echo  Instalando Python silenciosamente...
echo.

"!PYTHON_INSTALLER!" /quiet InstallAllUsers=0 PrependPath=1 Include_pip=1 Include_launcher=1

if errorlevel 1 (
    echo  [ERRO] Falha na instalacao do Python!
    echo  Tente instalar manualmente e execute este script novamente.
    pause
    exit /b 1
)

echo  Python instalado! Aguarde alguns segundos...
timeout /t 3 >nul

:: Tentar detectar novamente apos instalacao
python --version >nul 2>&1
if not errorlevel 1 ( set "PYTHON_CMD=python" & goto :python_ok )
py -3 --version >nul 2>&1
if not errorlevel 1 ( set "PYTHON_CMD=py -3" & goto :python_ok )

echo.
echo  [AVISO] Python instalado mas terminal precisa ser reiniciado.
echo  Feche este terminal, abra um novo e execute install.bat novamente.
pause
exit /b 1

:python_ok
for /f "tokens=*" %%V in ('%PYTHON_CMD% --version 2^>^&1') do set "PY_VER=%%V"
echo  [OK] %PY_VER% detectado (%PYTHON_CMD%)
echo.

:: ==================================================================
:: STEP 2 - Instalar Npcap
:: ==================================================================
echo  [2/4] Verificando Npcap...
echo.

reg query "HKLM\SOFTWARE\Npcap" >nul 2>&1
if not errorlevel 1 (
    echo  [OK] Npcap ja esta instalado!
    goto :npcap_done
)

reg query "HKLM\SOFTWARE\WOW6432Node\Npcap" >nul 2>&1
if not errorlevel 1 (
    echo  [OK] Npcap ja esta instalado!
    goto :npcap_done
)

echo  Npcap nao encontrado. Baixando automaticamente...
echo  URL: %NPCAP_URL%
echo.

powershell -NoProfile -ExecutionPolicy Bypass -Command "[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; $ProgressPreference = 'SilentlyContinue'; try { Invoke-WebRequest -Uri '%NPCAP_URL%' -OutFile '%NPCAP_FILE%' -UseBasicParsing; Write-Host '  [OK] Download concluido.' } catch { Write-Host ('  [ERRO] ' + $_.Exception.Message) }"

if not exist "%NPCAP_FILE%" (
    echo.
    echo  [AVISO] Nao foi possivel baixar o Npcap.
    echo  Baixe manualmente em: https://npcap.com
    echo  Sem o Npcap, o CDPR funciona em modo DEMO.
    echo.
    goto :npcap_done
)

echo.
echo  Instalando Npcap (aceite o UAC se aparecer)...
"%NPCAP_FILE%" /loopback_support=yes /winpcap_mode=yes /silent

if errorlevel 1 (
    echo  [AVISO] Npcap pode nao ter instalado corretamente.
) else (
    echo  [OK] Npcap instalado com sucesso!
    del "%NPCAP_FILE%" >nul 2>&1
)

:npcap_done
echo.

:: ==================================================================
:: STEP 3 - Instalar pacotes Python
:: ==================================================================
echo  [3/4] Instalando pacotes Python...
echo.

%PYTHON_CMD% -m pip install --upgrade pip --quiet --no-warn-script-location 2>nul
%PYTHON_CMD% -m pip install rich scapy requests netifaces-plus --quiet --no-warn-script-location

if errorlevel 1 (
    echo  [AVISO] Alguns pacotes falharam. O modo demo ainda funcionara.
) else (
    echo  [OK] Todos os pacotes instalados!
)
echo.

:: ==================================================================
:: STEP 4 - Criar launcher cdpr.bat
:: ==================================================================
echo  [4/4] Criando launcher...
echo.

(
    echo @echo off
    echo %PYTHON_CMD% "%SCRIPT_DIR%cdpr.py" %%*
) > "%SCRIPT_DIR%cdpr.bat"

echo  [OK] Launcher criado: cdpr.bat
echo.

:: PATH opcional
echo  Deseja adicionar o CDPR ao PATH do sistema? (s/n)
set /p ADD_PATH="  > "
if /i "!ADD_PATH!"=="s" (
    powershell -NoProfile -ExecutionPolicy Bypass -Command "$p = [Environment]::GetEnvironmentVariable('PATH','User'); if ($p -notlike '*%SCRIPT_DIR:~0,-1%*') { [Environment]::SetEnvironmentVariable('PATH', $p + ';%SCRIPT_DIR:~0,-1%', 'User'); Write-Host '  [OK] Adicionado ao PATH. Reinicie o terminal.' } else { Write-Host '  [OK] Ja estava no PATH.' }"
) else (
    echo  [OK] Para usar em qualquer pasta, adicione "%SCRIPT_DIR%" ao PATH manualmente.
)

echo.
echo  ==================================================
echo   [OK] INSTALACAO CONCLUIDA!
echo  ==================================================
echo.
echo  COMANDOS:
echo.
echo    cdpr -h                  Ajuda completa
echo    cdpr -l                  Listar interfaces de rede
echo    cdpr -d Ethernet         Ver switch+porta (igual ao Ubuntu)
echo    cdpr -d Ethernet -v      Verbose (todos os campos CDP)
echo    cdpr -d Ethernet -vv -c  Extra verbose + continuo
echo    cdpr --demo -v           Demo sem hardware/Npcap
echo.
echo  EQUIVALENTE AO UBUNTU:
echo    Ubuntu:  sudo cdpr -d enp0s25
echo    Windows: cdpr -d Ethernet
echo.
echo  Pressione qualquer tecla para executar uma demo rapida...
pause >nul
echo.
%PYTHON_CMD% "%SCRIPT_DIR%cdpr.py" --demo -d Ethernet -t 20
echo.
pause
