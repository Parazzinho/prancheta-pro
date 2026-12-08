<#
.SYNOPSIS
  Painel rapido de downloads oficiais do Prancheta PRO direto da API do GitHub Releases.
#>
param(
    [string]$Repo = "Parazzinho/prancheta-pro"
)

$ErrorActionPreference = "Stop"
$url = "https://api.github.com/repos/$Repo/releases"
$releases = Invoke-RestMethod -Uri $url -Headers @{ "User-Agent" = "PranchetaPRO-Metrics" }

$totalFull = 0
$totalHot = 0

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  METRICAS DE DOWNLOADS - PRANCHETA PRO ($Repo)" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

foreach ($rel in $releases) {
    Write-Host ""
    Write-Host ("Versao: {0}  (publicada em {1})" -f $rel.tag_name, ($rel.published_at.Substring(0,10))) -ForegroundColor Green
    foreach ($a in $rel.assets) {
        $nm = $a.name
        $dl = [int]$a.download_count
        Write-Host ("  - {0,-38} : {1,6} downloads" -f $nm, $dl)
        if ($nm -like "PranchetaPRO-*.zip") { $totalFull += $dl }
        elseif ($nm -like "dist-*.zip") { $totalHot += $dl }
    }
}

Write-Host ""
Write-Host "------------------------------------------------------------" -ForegroundColor DarkGray
Write-Host ("TOTAL INSTALACOES (ZIP Completo) : {0}" -f $totalFull) -ForegroundColor Yellow
Write-Host ("TOTAL HOT-PATCHES (OTA Aplicados): {0}" -f $totalHot) -ForegroundColor Cyan
Write-Host "------------------------------------------------------------" -ForegroundColor DarkGray
Write-Host ""
