# FaceLive Studio Local - Instalación de software base (Windows)
# Instala: Git, Python 3.11, Node.js LTS, FFmpeg, OBS, VC++ Redist, Build Tools
# Uso: powershell -ExecutionPolicy Bypass -File installer/install_base_software.ps1

param(
    [switch]$SkipBuildTools
)

$ErrorActionPreference = "Continue"

function Write-Header($text) {
    Write-Host ""
    Write-Host "=" * 60 -ForegroundColor Cyan
    Write-Host "  $text" -ForegroundColor Cyan
    Write-Host "=" * 60 -ForegroundColor Cyan
}

function Write-OK($text) {
    Write-Host "  [OK]  $text" -ForegroundColor Green
}

function Write-Warn($text) {
    Write-Host "  [ -]  $text" -ForegroundColor Yellow
}

function Write-Fail($text) {
    Write-Host "  [!!]  $text" -ForegroundColor Red
}

function Test-CommandExists($cmd) {
    return $null -ne (Get-Command $cmd -ErrorAction SilentlyContinue)
}

function Install-WithWinget($id, $name) {
    Write-Host ""
    Write-Host "  Instalando $name ..." -ForegroundColor White
    winget install --id $id -e --source winget --accept-package-agreements --accept-source-agreements
    if ($LASTEXITCODE -eq 0 -or $LASTEXITCODE -eq -1978335189) {
        Write-OK "$name instalado (o ya estaba instalado)"
        return $true
    } else {
        Write-Fail "Fallo al instalar $name (código: $LASTEXITCODE)"
        return $false
    }
}

# ── Verificar winget ──────────────────────────────────────────────
Write-Header "Verificando winget"
if (-not (Test-CommandExists "winget")) {
    Write-Fail "winget no está disponible."
    Write-Host ""
    Write-Host "  Para instalarlo:" -ForegroundColor Yellow
    Write-Host "  1. Abre Microsoft Store" -ForegroundColor Yellow
    Write-Host "  2. Busca 'App Installer'" -ForegroundColor Yellow
    Write-Host "  3. Instala o actualiza la app" -ForegroundColor Yellow
    Write-Host "  4. Reinicia PowerShell y vuelve a ejecutar este script" -ForegroundColor Yellow
    exit 1
}
$wingetVer = winget --version
Write-OK "winget disponible ($wingetVer)"

# ── Git ───────────────────────────────────────────────────────────
Write-Header "Git"
if (Test-CommandExists "git") {
    $v = git --version
    Write-OK "Git ya instalado: $v"
} else {
    Install-WithWinget "Git.Git" "Git"
}

# ── Python 3.11 ───────────────────────────────────────────────────
Write-Header "Python 3.11"
$pyExists = (Test-CommandExists "python") -or (Test-CommandExists "python3")
if ($pyExists) {
    try { $v = python --version 2>&1 } catch { $v = "desconocido" }
    Write-OK "Python ya instalado: $v"
} else {
    Install-WithWinget "Python.Python.3.11" "Python 3.11"
    Write-Warn "Si Python no aparece en PATH, cierra y abre la terminal"
}

# ── Node.js LTS ───────────────────────────────────────────────────
Write-Header "Node.js LTS"
if (Test-CommandExists "node") {
    $v = node --version
    Write-OK "Node.js ya instalado: $v"
} else {
    Install-WithWinget "OpenJS.NodeJS.LTS" "Node.js LTS"
    Write-Warn "Si node/npm no aparecen en PATH, cierra y abre la terminal"
}

# ── FFmpeg ────────────────────────────────────────────────────────
Write-Header "FFmpeg"
if (Test-CommandExists "ffmpeg") {
    Write-OK "FFmpeg ya instalado"
} else {
    Install-WithWinget "Gyan.FFmpeg" "FFmpeg"
}

# ── Visual C++ Redistributable ────────────────────────────────────
Write-Header "Visual C++ Redistributable 2015+"
Install-WithWinget "Microsoft.VCRedist.2015+.x64" "Visual C++ Redistributable x64"

# ── Visual Studio Build Tools ─────────────────────────────────────
if (-not $SkipBuildTools) {
    Write-Header "Visual Studio Build Tools 2022"
    Write-Warn "Esto puede tardar varios minutos y requiere ~5 GB de espacio"
    Install-WithWinget "Microsoft.VisualStudio.2022.BuildTools" "VS Build Tools 2022"
    Write-Host ""
    Write-Host "  IMPORTANTE: Los Build Tools se instalan en segundo plano." -ForegroundColor Yellow
    Write-Host "  Si algunas librerías Python fallan al compilar, abre el" -ForegroundColor Yellow
    Write-Host "  Visual Studio Installer y asegúrate de tener instalado:" -ForegroundColor Yellow
    Write-Host "    - Desktop development with C++" -ForegroundColor Yellow
    Write-Host "    - MSVC v143" -ForegroundColor Yellow
    Write-Host "    - Windows 10/11 SDK" -ForegroundColor Yellow
    Write-Host "    - C++ CMake tools for Windows" -ForegroundColor Yellow
}

Write-Host ""
Write-Header "Software base instalado"
Write-Host ""
Write-Warn "IMPORTANTE: Si instalaste Python o Node.js por primera vez,"
Write-Warn "cierra esta terminal y ábrela de nuevo antes de continuar."
Write-Host ""
Write-OK "Siguiente paso: ejecutar installer/setup_python_env.ps1"
Write-Host ""
