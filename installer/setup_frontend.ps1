# FaceLive Studio Local - Configuración frontend React
# Ejecuta npm install en la carpeta frontend/
# Uso: powershell -ExecutionPolicy Bypass -File installer/setup_frontend.ps1

$ErrorActionPreference = "Continue"
$ROOT     = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$FRONTEND = Join-Path $ROOT "frontend"

function Write-Header($text) {
    Write-Host ""
    Write-Host "=" * 60 -ForegroundColor Cyan
    Write-Host "  $text" -ForegroundColor Cyan
    Write-Host "=" * 60 -ForegroundColor Cyan
}

function Write-OK($text)   { Write-Host "  [OK]  $text" -ForegroundColor Green }
function Write-Warn($text) { Write-Host "  [ -]  $text" -ForegroundColor Yellow }
function Write-Fail($text) { Write-Host "  [!!]  $text" -ForegroundColor Red }

function Test-CommandExists($cmd) {
    return $null -ne (Get-Command $cmd -ErrorAction SilentlyContinue)
}

# ── Verificar Node.js / npm ───────────────────────────────────────
Write-Header "Verificando Node.js / npm"
if (-not (Test-CommandExists "node")) {
    Write-Fail "Node.js no encontrado en PATH."
    Write-Warn "Ejecuta primero: installer/install_base_software.ps1"
    Write-Warn "Si ya instalaste Node.js, cierra y abre la terminal de nuevo."
    exit 1
}
$nodeVer = node --version
Write-OK "Node.js: $nodeVer"

if (-not (Test-CommandExists "npm")) {
    Write-Fail "npm no encontrado en PATH."
    exit 1
}
$npmVer = npm --version
Write-OK "npm: v$npmVer"

# ── Verificar carpeta frontend ────────────────────────────────────
Write-Header "Verificando carpeta frontend"
if (-not (Test-Path $FRONTEND)) {
    Write-Fail "No se encontró la carpeta frontend: $FRONTEND"
    exit 1
}
$pkgJson = Join-Path $FRONTEND "package.json"
if (-not (Test-Path $pkgJson)) {
    Write-Fail "No se encontró package.json en: $FRONTEND"
    exit 1
}
Write-OK "package.json encontrado"

# ── npm install ───────────────────────────────────────────────────
Write-Header "Instalando dependencias frontend (npm install)"
Write-Warn "Esto puede tardar unos minutos..."
Set-Location $FRONTEND
npm install
if ($LASTEXITCODE -ne 0) {
    Write-Fail "npm install falló (código: $LASTEXITCODE)"
    Write-Warn "Revisa los errores arriba"
    exit 1
}
Write-OK "Dependencias frontend instaladas"

# ── Verificar build ───────────────────────────────────────────────
Write-Header "Verificando configuración Vite"
if (Test-Path (Join-Path $FRONTEND "vite.config.ts")) {
    Write-OK "vite.config.ts encontrado"
} elseif (Test-Path (Join-Path $FRONTEND "vite.config.js")) {
    Write-OK "vite.config.js encontrado"
} else {
    Write-Warn "vite.config no encontrado (puede ser normal si usas otro bundler)"
}

# ── .env ──────────────────────────────────────────────────────────
Write-Header "Archivo .env frontend"
$envFile    = Join-Path $FRONTEND ".env"
$envExample = Join-Path $FRONTEND ".env.example"
if (Test-Path $envFile) {
    Write-OK ".env ya existe"
} elseif (Test-Path $envExample) {
    Copy-Item $envExample $envFile
    Write-OK ".env creado desde .env.example"
} else {
    Write-Warn ".env.example no encontrado — crea frontend/.env manualmente si es necesario"
}

Set-Location $ROOT
Write-Host ""
Write-OK "Frontend listo"
Write-Host ""
Write-Host "  Para iniciar el servidor de desarrollo:" -ForegroundColor White
Write-Host "    cd frontend" -ForegroundColor White
Write-Host "    npm run dev" -ForegroundColor White
Write-Host "  Luego abre: http://localhost:5173" -ForegroundColor White
Write-Host ""
