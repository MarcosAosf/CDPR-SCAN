[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$ProgressPreference = 'SilentlyContinue'
$out = "$PSScriptRoot\npcap.exe"
$url = "https://npcap.com/dist/npcap-1.88.exe"

Write-Host ""
Write-Host "  Baixando Npcap 1.88..." -ForegroundColor Cyan
Write-Host "  URL: $url" -ForegroundColor DarkGray
Write-Host "  Destino: $out" -ForegroundColor DarkGray
Write-Host ""

try {
    Invoke-WebRequest -Uri $url -OutFile $out -UseBasicParsing
    $size = (Get-Item $out).Length
    Write-Host "  [OK] Download concluido! Tamanho: $([math]::Round($size/1MB,1)) MB" -ForegroundColor Green
    Write-Host ""
    Write-Host "  Instalando Npcap (pode abrir janela de UAC - clique em Sim)..." -ForegroundColor Yellow
    Write-Host ""
    Start-Process -FilePath $out -ArgumentList "/loopback_support=yes /winpcap_mode=yes" -Wait
    Write-Host ""
    Write-Host "  [OK] Npcap instalado! Deletando instalador..." -ForegroundColor Green
    Remove-Item $out -Force -ErrorAction SilentlyContinue
    Write-Host ""
    Write-Host "  Pronto! Agora rode: cdpr -d Ethernet" -ForegroundColor Cyan
} catch {
    Write-Host "  [ERRO] Falha no download: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host ""
    Write-Host "  Baixe manualmente em: https://npcap.com" -ForegroundColor Yellow
    Write-Host "  Ou acesse direto: $url" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "  Pressione Enter para fechar..."
Read-Host
