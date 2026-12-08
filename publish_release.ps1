<#
.SYNOPSIS
  Gera uma nova versao do Prancheta PRO pronta para publicacao OTA (GitHub Releases ou servidor proprio):
    - PranchetaPRO-vX.Y.Z-Win64.zip  (pacote completo)
    - dist-vX.Y.Z.zip                (hot-patch leve de HUD, ~120 KB)
    - FM27AssistantPlugin.dll        (hot-patch de ponte FM27)
    - manifest.json                  (com hashes SHA-256 calculados automaticamente!)

.EXAMPLE
  .\publish_release.ps1 -Version "2.3.0" -BaseUrl "https://github.com/SEU_USER/prancheta-pro/releases/download/v2.3.0" -Notes "Compatibilidade com patch 27.3 + melhorias no Moneyball"
#>
param(
    [Parameter(Mandatory=$true)][string]$Version,
    [string]$BaseUrl = "",
    [string]$Notes = "Melhorias de desempenho e compatibilidade com FM27.",
    [switch]$RequiresFullUpdate
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

Write-Host "[1/4] Compilando frontend (Tailwind offline + Vite)..." -ForegroundColor Cyan
npx.cmd vite build

Write-Host "[2/4] Compilando motor Python (fm27-core.exe)..." -ForegroundColor Cyan
python -m PyInstaller --noconfirm --clean --onefile --noconsole --name fm27-core --paths core --distpath build_out\core --workpath build_out\pyi_work --specpath build_out core\server.py

$outDir = Join-Path $root "release\PranchetaPRO-v$Version-Win64"
$fullZip = Join-Path $root "release\PranchetaPRO-v$Version-Win64.zip"
$distZip = Join-Path $root "release\dist-v$Version.zip"
$manifestPath = Join-Path $root "release\manifest.json"

Write-Host "[3/4] Montando pasta de release v$Version..." -ForegroundColor Cyan
if (Test-Path $outDir) { Remove-Item -Recurse -Force $outDir }
if (Test-Path $fullZip) { Remove-Item -Force $fullZip }
if (Test-Path $distZip) { Remove-Item -Force $distZip }
New-Item -ItemType Directory -Path $outDir | Out-Null

# Localiza PranchetaPRO.exe mais recente
$existingExe = Get-ChildItem (Join-Path $root "release") -Recurse -Filter "PranchetaPRO.exe" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $existingExe) { throw "PranchetaPRO.exe nao encontrado. Compile desktop/FM27Assistant.csproj primeiro." }

Copy-Item $existingExe.FullName (Join-Path $outDir "PranchetaPRO.exe") -Force
Copy-Item (Join-Path $root "build_out\core\fm27-core.exe") (Join-Path $outDir "fm27-core.exe") -Force
Copy-Item (Join-Path $root "dist") (Join-Path $outDir "dist") -Recurse -Force

$dllSource = Join-Path $root "plugin\FM27AssistantPlugin\bin\Release\net6.0\FM27AssistantPlugin.dll"
if (-not (Test-Path $dllSource)) {
    $foundDll = Get-ChildItem (Join-Path $root "release") -Recurse -Filter "FM27AssistantPlugin.dll" | Select-Object -First 1
    if ($foundDll) { $dllSource = $foundDll.FullName }
}
if (Test-Path $dllSource) {
    New-Item -ItemType Directory -Path (Join-Path $outDir "assets") -Force | Out-Null
    Copy-Item $dllSource (Join-Path $outDir "assets\FM27AssistantPlugin.dll") -Force
}

@{ version = $Version; released_at = (Get-Date -Format "yyyy-MM-dd") } | ConvertTo-Json | Set-Content (Join-Path $outDir "version.json") -Encoding UTF8

# Cria update_config.json padrao e copia LEIA-ME.txt
$cfgTemplate = Join-Path $root "update_config.json"
if (Test-Path $cfgTemplate) {
    Copy-Item $cfgTemplate (Join-Path $outDir "update_config.json") -Force
}
$readmePath = Join-Path $root "LEIA-ME.txt"
if (Test-Path $readmePath) {
    Copy-Item $readmePath (Join-Path $outDir "LEIA-ME.txt") -Force
}

Compress-Archive -Path "$outDir\*" -DestinationPath $fullZip -CompressionLevel Optimal
Compress-Archive -Path (Join-Path $root "dist\*") -DestinationPath $distZip -CompressionLevel Optimal

Write-Host "[4/4] Gerando manifest.json com SHA-256..." -ForegroundColor Cyan
$fullHash = (Get-FileHash $fullZip -Algorithm SHA256).Hash.ToLower()
$distHash = (Get-FileHash $distZip -Algorithm SHA256).Hash.ToLower()
$dllHash = if (Test-Path $dllSource) { (Get-FileHash $dllSource -Algorithm SHA256).Hash.ToLower() } else { "" }

$urlBase = $BaseUrl.TrimEnd("/")
$manifest = [ordered]@{
    version = $Version
    released_at = (Get-Date -Format "yyyy-MM-dd")
    notes = $Notes
    requires_full_update = [bool]$RequiresFullUpdate
    zip_url = if ($urlBase) { "$urlBase/PranchetaPRO-v$Version-Win64.zip" } else { "" }
    sha256 = $fullHash
    hot_patch = [ordered]@{
        dist_zip_url = if ($urlBase) { "$urlBase/dist-v$Version.zip" } else { "" }
        dist_sha256 = $distHash
        plugin_dll_url = if ($urlBase -and $dllHash) { "$urlBase/FM27AssistantPlugin.dll" } else { "" }
        plugin_sha256 = $dllHash
    }
}
$manifest | ConvertTo-Json -Depth 4 | Set-Content $manifestPath -Encoding UTF8

Remove-Item -Recurse -Force (Join-Path $root "build_out")

Write-Host ""
Write-Host "Release v$Version gerada com sucesso em release/!" -ForegroundColor Green
Write-Host "  - $fullZip"
Write-Host "  - $distZip"
Write-Host "  - $manifestPath"
Write-Host "Faca upload desses arquivos (e da DLL se alterou o plugin) na sua GitHub Release v$Version." -ForegroundColor Yellow
