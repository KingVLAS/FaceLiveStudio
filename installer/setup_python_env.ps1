# FaceLive Studio Local - Configuración entorno virtual Python
# Crea backend/.venv e instala todas las dependencias Python
# Uso: powershell -ExecutionPolicy Bypass -File installer/setup_python_env.ps1

$ErrorActionPreference = "Continue"
$ROOT = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$BACKEND = Join-Path $ROOT "backend"
$VENV = Join-Path $BACKEND ".venv"
$REQS = Join-Path $BACKEND "requirements.txt"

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

# ── Verificar Python ──────────────────────────────────────────────
Write-Header "Verificando Python"
if (-not (Test-CommandExists "python")) {
    Write-Fail "Python no encontrado en PATH."
    Write-Warn "Ejecuta primero: installer/install_base_software.ps1"
    Write-Warn "Si ya instalaste Python, cierra y abre la terminal de nuevo."
    exit 1
}
$pyVer = python --version 2>&1
Write-OK "Python encontrado: $pyVer"

# ── Verificar requirements.txt ───────────────────────────────────
Write-Header "Verificando requirements.txt"
if (-not (Test-Path $REQS)) {
    Write-Fail "No se encontró: $REQS"
    exit 1
}
Write-OK "requirements.txt encontrado"

# ── Crear entorno virtual ─────────────────────────────────────────
Write-Header "Creando entorno virtual backend/.venv"
if (Test-Path $VENV) {
    Write-Warn "Entorno virtual ya existe: $VENV"
    Write-Warn "Si quieres recrearlo, elimina la carpeta .venv manualmente"
} else {
    Write-Host "  Creando entorno virtual..." -ForegroundColor White
    python -m venv $VENV
    if ($LASTEXITCODE -ne 0) {
        Write-Fail "Error al crear entorno virtual"
        exit 1
    }
    Write-OK "Entorno virtual creado en $VENV"
}

# ── Activar entorno virtual ───────────────────────────────────────
$activateScript = Join-Path $VENV "Scripts\Activate.ps1"
Write-Header "Activando entorno virtual"
if (-not (Test-Path $activateScript)) {
    Write-Fail "No se encontró script de activación: $activateScript"
    exit 1
}
. $activateScript
Write-OK "Entorno virtual activado"

# ── Actualizar pip ────────────────────────────────────────────────
Write-Header "Actualizando pip / setuptools / wheel"
python -m pip install --upgrade pip setuptools wheel
if ($LASTEXITCODE -ne 0) {
    Write-Warn "Fallo al actualizar pip (no crítico, continuando)"
} else {
    Write-OK "pip actualizado"
}

# ── Instalar dependencias ─────────────────────────────────────────
Write-Header "Instalando dependencias Python (requirements.txt)"
Write-Warn "Esto puede tardar varios minutos..."
pip install -r $REQS
if ($LASTEXITCODE -ne 0) {
    Write-Fail "Algunas dependencias fallaron. Revisa los errores arriba."
    Write-Warn "Posible causa: Build Tools de C++ no instalados completamente"
    Write-Warn "Puedes reintentar después de instalar VS Build Tools"
} else {
    Write-OK "Todas las dependencias instaladas correctamente"
}

# ── Verificar instalación ─────────────────────────────────────────
Write-Header "Verificando instalación"
$checks = @(
    @("fastapi",       "FastAPI"),
    @("uvicorn",       "Uvicorn"),
    @("cv2",           "OpenCV"),
    @("mediapipe",     "MediaPipe"),
    @("onnxruntime",   "ONNX Runtime"),
    @("pyvirtualcam",  "pyvirtualcam"),
    @("firebase_admin","Firebase Admin")
)
foreach ($pair in $checks) {
    $mod = $pair[0]; $label = $pair[1]
    python -c "import $mod" 2>$null
    if ($LASTEXITCODE -eq 0) {
        Write-OK "$label"
    } else {
        Write-Warn "$label  (instalar manualmente: pip install $mod)"
    }
}

Write-Host ""
Write-OK "Entorno Python listo"
Write-Host ""
Write-Host "  Para activar manualmente el entorno virtual:" -ForegroundColor White
Write-Host "    backend\.venv\Scripts\activate" -ForegroundColor White
Write-Host ""
