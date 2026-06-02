# FaceLive Studio Local - Instalador de entorno completo
# Windows 10/11  |  PowerShell 5.1+
# Uso:
#   powershell -ExecutionPolicy Bypass -File installer\install_windows.ps1
#
# NO requiere derechos de administrador.
# Usa Scoop para instalar Git, Python 3.11, Node.js y FFmpeg en el perfil del usuario.

$ErrorActionPreference = "Continue"
$ROOT     = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$BACKEND  = Join-Path $ROOT "backend"
$FRONTEND = Join-Path $ROOT "frontend"
$VENV     = Join-Path $BACKEND ".venv"

# ── Helpers ───────────────────────────────────────────────────────────────────
function Write-Banner {
    Write-Host ""
    Write-Host "  FaceLive Studio Local - Instalador de entorno" -ForegroundColor Cyan
    Write-Host "  Windows 10/11  |  Sin necesidad de administrador" -ForegroundColor Cyan
    Write-Host ""
}

function Write-Header($text) {
    Write-Host ""
    Write-Host ("-" * 62) -ForegroundColor DarkCyan
    Write-Host "  $text" -ForegroundColor Cyan
    Write-Host ("-" * 62) -ForegroundColor DarkCyan
}

function Write-Step($n, $text) {
    Write-Host ""
    Write-Host "  [$n] $text" -ForegroundColor White
}

function Write-OK($text)   { Write-Host "      OK  $text" -ForegroundColor Green }
function Write-Warn($text) { Write-Host "      !!  $text" -ForegroundColor Yellow }
function Write-Fail($text) { Write-Host "     ERR  $text" -ForegroundColor Red }
function Write-Info($text) { Write-Host "       >  $text" -ForegroundColor Gray }

function Update-Path {
    $machinePath = [System.Environment]::GetEnvironmentVariable("PATH", "Machine")
    $userPath    = [System.Environment]::GetEnvironmentVariable("PATH", "User")
    $scoopShims  = "$env:USERPROFILE\scoop\shims"
    $scoopGit    = "$env:USERPROFILE\scoop\apps\git\current\cmd"
    $scoopPy     = "$env:USERPROFILE\scoop\apps\python311\current"
    $scoopPySc   = "$env:USERPROFILE\scoop\apps\python311\current\Scripts"
    $scoopNode   = "$env:USERPROFILE\scoop\apps\nodejs-lts\current"
    $env:PATH = "$scoopShims;$scoopGit;$scoopPy;$scoopPySc;$scoopNode;$machinePath;$userPath"
}

function Test-Cmd($cmd) {
    return $null -ne (Get-Command $cmd -ErrorAction SilentlyContinue)
}

function Install-Scoop-Pkg($pkg) {
    Write-Info "Instalando $pkg ..."
    scoop install $pkg
    if ($LASTEXITCODE -eq 0) { Write-OK "$pkg instalado"; return $true }
    Write-Fail "Fallo al instalar $pkg (exit: $LASTEXITCODE)"
    return $false
}

# ─────────────────────────────────────────────────────────────────────────────
Write-Banner

# ── Paso 1: Instalar Scoop ───────────────────────────────────────────────────
Write-Header "Paso 1 - Instalar Scoop (gestor de paquetes sin admin)"
if (Test-Cmd "scoop") {
    Write-OK "Scoop ya instalado: $(scoop --version 2>&1 | Select-Object -First 1)"
} else {
    Write-Info "Descargando e instalando Scoop..."
    try {
        Invoke-RestMethod -Uri 'https://get.scoop.sh' | Invoke-Expression
        if (Test-Cmd "scoop") { Write-OK "Scoop instalado" }
        else { Write-Fail "Scoop no disponible tras instalacion"; exit 1 }
    } catch {
        Write-Fail "Error instalando Scoop: $_"
        exit 1
    }
}
Update-Path

# ── Paso 2: Agregar buckets de Scoop ────────────────────────────────────────
Write-Header "Paso 2 - Configurar buckets de Scoop"

if (-not (Test-Cmd "git")) {
    Write-Info "Git necesario para los buckets, instalando primero..."
    Install-Scoop-Pkg "git"
    Update-Path
}

$buckets = scoop bucket list 2>&1
if ($buckets -notmatch "extras") {
    scoop bucket add extras | Out-Null; Write-OK "Bucket 'extras' agregado"
} else { Write-OK "Bucket 'extras' ya existe" }

if ($buckets -notmatch "versions") {
    scoop bucket add versions | Out-Null; Write-OK "Bucket 'versions' agregado"
} else { Write-OK "Bucket 'versions' ya existe" }

# ── Paso 3: Instalar software base ──────────────────────────────────────────
Write-Header "Paso 3 - Instalando software base con Scoop"
Write-Warn "Este proceso puede tardar 5-20 minutos dependiendo de tu conexion."

Write-Step "3.1" "Git"
if (Test-Cmd "git") {
    Write-OK "Git ya instalado: $(git --version)"
} else {
    Install-Scoop-Pkg "git"
    Update-Path
}

Write-Step "3.2" "Python 3.11"
$pyExe = "$env:USERPROFILE\scoop\apps\python311\current\python.exe"
if (Test-Path $pyExe) {
    Write-OK "Python 3.11 ya instalado: $(& $pyExe --version)"
} else {
    Install-Scoop-Pkg "python311"
    Update-Path
}

Write-Step "3.3" "Node.js LTS"
if (Test-Cmd "node") {
    Write-OK "Node.js ya instalado: $(node --version)"
} else {
    Install-Scoop-Pkg "nodejs-lts"
    Update-Path
}

Write-Step "3.4" "FFmpeg"
if (Test-Cmd "ffmpeg") {
    Write-OK "FFmpeg ya instalado"
} else {
    Install-Scoop-Pkg "ffmpeg"
    Update-Path
}

Write-Step "3.5" "OBS Studio"
$obsExe = "C:\Program Files\obs-studio\bin\64bit\obs64.exe"
if (Test-Path $obsExe) {
    Write-OK "OBS Studio ya instalado"
} else {
    Write-Warn "OBS Studio requiere admin para instalarse."
    Write-Info "Opciones:"
    Write-Info "  a) Descarga desde: https://obsproject.com/"
    Write-Info "  b) Pide a un admin: winget install OBSProject.OBSStudio"
    Write-Info "  c) Continua sin OBS (la camara virtual no estara disponible)"
}

# ── Paso 4: Refrescar PATH ───────────────────────────────────────────────────
Write-Header "Paso 4 - Refrescando PATH"
Update-Path
Write-OK "PATH actualizado en esta sesion"

# ── Paso 5: Entorno virtual Python ──────────────────────────────────────────
Write-Header "Paso 5 - Entorno virtual Python (backend/.venv)"
$pyExe = "$env:USERPROFILE\scoop\apps\python311\current\python.exe"
if (-not (Test-Path $pyExe)) {
    Write-Fail "Python 3.11 no encontrado. Revisa el paso 3.2."
    $skipPython = $true
} else {
    $skipPython = $false
    if (Test-Path $VENV) {
        Write-OK "Entorno virtual ya existe: $VENV"
    } else {
        Write-Info "Creando entorno virtual..."
        & $pyExe -m venv $VENV
        if ($LASTEXITCODE -ne 0) {
            Write-Fail "Error al crear entorno virtual"
            $skipPython = $true
        } else {
            Write-OK "Entorno virtual creado"
        }
    }
}

# ── Paso 6: Dependencias Python ─────────────────────────────────────────────
Write-Header "Paso 6 - Dependencias Python"
if (-not $skipPython) {
    $pip = Join-Path $VENV "Scripts\python.exe"
    Write-Info "Actualizando pip..."
    & $pip -m pip install --upgrade pip setuptools wheel | Out-Null
    Write-OK "pip actualizado"

    $reqs = Join-Path $BACKEND "requirements.txt"
    if (Test-Path $reqs) {
        Write-Info "Instalando requirements.txt (puede tardar varios minutos)..."
        & $pip -m pip install -r $reqs
        if ($LASTEXITCODE -ne 0) {
            Write-Fail "Algunas dependencias fallaron"
            Write-Warn "Puedes reintentar con: backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt"
        } else {
            Write-OK "Dependencias Python instaladas"
        }
    } else {
        Write-Fail "requirements.txt no encontrado: $reqs"
    }
} else {
    Write-Warn "Saltando instalacion de dependencias Python (Python no disponible)"
}

# ── Paso 6b: Corregir DLLs MSVC faltantes (MediaPipe/ONNX) ─────────────────
Write-Header "Paso 6b - Corregir DLLs MSVC (necesario para MediaPipe)"
$pyDir   = "$env:USERPROFILE\scoop\apps\python311\current"
$venvScr = Join-Path $VENV "Scripts"
$mpPyDir = Join-Path $VENV "Lib\site-packages\mediapipe\python"

function Copy-DllIfFound($dll, $searchDirs, $dests) {
    foreach ($dir in $searchDirs) {
        $src = Join-Path $dir $dll
        if (Test-Path $src) {
            # Verify it's x64
            try {
                $fs = [System.IO.File]::OpenRead($src)
                $r  = New-Object System.IO.BinaryReader($fs)
                $r.BaseStream.Seek(0x3C, 0) | Out-Null
                $peOff = $r.ReadInt32()
                $r.BaseStream.Seek($peOff + 4, 0) | Out-Null
                $mach  = $r.ReadUInt16()
                $r.Close(); $fs.Close()
                if ($mach -ne 0x8664) { continue }
            } catch { continue }
            foreach ($dest in $dests) {
                if (Test-Path $dest) { Copy-Item $src $dest -Force -ErrorAction SilentlyContinue }
            }
            Write-OK "$dll copiado desde $dir"
            return
        }
    }
    Write-Warn "$dll no encontrado - puede necesitar VC++ Redistributable"
}

$dllDests = @($pyDir, $venvScr, $mpPyDir)
$edgeDir  = "C:\Windows\System32\Microsoft-Edge-WebView"

# Rutas donde buscar msvcp140_1.dll (en DriverStore de drivers HP/Intel)
$driverDirs = @()
Get-ChildItem "C:\Windows\System32\DriverStore\FileRepository" -Directory -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -match "^hp|^icls|^ovwrap" } |
    ForEach-Object { $driverDirs += $_.FullName; $driverDirs += "$($_.FullName)\x64" }

Copy-DllIfFound "msvcp140.dll"            @($edgeDir) + $driverDirs     $dllDests
Copy-DllIfFound "msvcp140_1.dll"          $driverDirs                   $dllDests
Copy-DllIfFound "msvcp140_codecvt_ids.dll" @($edgeDir) + $driverDirs    $dllDests
Copy-DllIfFound "concrt140.dll"           @($edgeDir) + $driverDirs     $dllDests

# ── Paso 7: Dependencias frontend ───────────────────────────────────────────
Write-Header "Paso 7 - Dependencias frontend (npm install)"
if (-not (Test-Cmd "npm")) {
    Write-Fail "npm no encontrado en PATH"
    Write-Warn "Cierra esta terminal, abrela de nuevo y ejecuta:"
    Write-Warn "  powershell -ExecutionPolicy Bypass -File installer\setup_frontend.ps1"
} else {
    $pkgJson = Join-Path $FRONTEND "package.json"
    if (Test-Path $pkgJson) {
        Set-Location $FRONTEND
        Write-Info "Ejecutando npm install..."
        npm install
        if ($LASTEXITCODE -ne 0) {
            Write-Fail "npm install fallo"
        } else {
            Write-OK "Dependencias frontend instaladas"
        }
        Set-Location $ROOT
    } else {
        Write-Warn "package.json no encontrado en frontend/ - saltando npm install"
    }
}

# ── Paso 8: Carpetas locales ─────────────────────────────────────────────────
Write-Header "Paso 8 - Carpetas locales"
$folders = @("local_data", "local_data\projects", "local_data\models", "local_data\temp", "local_data\logs")
foreach ($f in $folders) {
    $path = Join-Path $ROOT $f
    if (-not (Test-Path $path)) {
        New-Item -ItemType Directory -Force -Path $path | Out-Null
        Write-OK "Creada: $f"
    } else {
        Write-OK "Existe:  $f"
    }
}

# ── Paso 9: Archivos .env ────────────────────────────────────────────────────
Write-Header "Paso 9 - Archivos de configuracion .env"

$backendEnv = Join-Path $BACKEND ".env"
$backendEx  = Join-Path $BACKEND ".env.example"
if (-not (Test-Path $backendEnv)) {
    if (Test-Path $backendEx) {
        Copy-Item $backendEx $backendEnv
        # Activar modo local por defecto
        (Get-Content $backendEnv) -replace 'LOCAL_MODE=false', 'LOCAL_MODE=true' | Set-Content $backendEnv
        Write-OK "backend/.env creado (LOCAL_MODE=true)"
    } else {
        Write-Warn "backend/.env.example no encontrado"
    }
} else {
    Write-OK "backend/.env ya existe"
}

$frontendEnv = Join-Path $FRONTEND ".env"
$frontendEx  = Join-Path $FRONTEND ".env.example"
if (-not (Test-Path $frontendEnv)) {
    if (Test-Path $frontendEx) {
        Copy-Item $frontendEx $frontendEnv
        Write-OK "frontend/.env creado desde .env.example"
    } else {
        Write-Warn "frontend/.env.example no encontrado"
    }
} else {
    Write-OK "frontend/.env ya existe"
}

# ── Paso 10: OBS Virtual Camera ─────────────────────────────────────────────
Write-Header "Paso 10 - OBS Virtual Camera"
if (Test-Path "C:\Program Files\obs-studio\bin\64bit\obs64.exe") {
    Write-OK "OBS Studio instalado"
    Write-Info "Para registrar la camara virtual:"
    Write-Info "  1. Abre OBS Studio"
    Write-Info "  2. Ve a Tools > Virtual Camera > Start Virtual Camera"
} else {
    Write-Warn "OBS Studio no detectado - la camara virtual no estara disponible"
    Write-Info "La app funcionara en modo local sin camara virtual"
    Write-Info "Para instalar OBS: https://obsproject.com/"
}

# ── Paso 11: Diagnostico final ───────────────────────────────────────────────
Write-Header "Paso 11 - Diagnostico del sistema"
$pyExe = Join-Path $VENV "Scripts\python.exe"
$checkScript = Join-Path $ROOT "installer\check_system.py"
if ((Test-Path $pyExe) -and (Test-Path $checkScript)) {
    Write-Info "Ejecutando check_system.py..."
    & $pyExe $checkScript
} else {
    Write-Warn "No se pudo ejecutar check_system.py"
    Write-Info "Ejecuta manualmente: backend\.venv\Scripts\python.exe installer\check_system.py"
}

# ── Instrucciones finales ────────────────────────────────────────────────────
Write-Host ""
Write-Host ("=" * 62) -ForegroundColor Green
Write-Host "  INSTALACION COMPLETADA" -ForegroundColor Green
Write-Host ("=" * 62) -ForegroundColor Green
Write-Host ""
Write-Host "  PROXIMOS PASOS:" -ForegroundColor White
Write-Host ""
Write-Host "  1. (Opcional) Coloca tu archivo Firebase en:" -ForegroundColor White
Write-Host "       firebase\serviceAccountKey.json" -ForegroundColor Yellow
Write-Host "     Sin Firebase la app funciona en modo local." -ForegroundColor Gray
Write-Host ""
Write-Host "  2. Edita la configuracion si es necesario:" -ForegroundColor White
Write-Host "       backend\.env" -ForegroundColor Yellow
Write-Host "       frontend\.env" -ForegroundColor Yellow
Write-Host ""
Write-Host "  3. (Opcional) Instala OBS Studio y activa la camara virtual" -ForegroundColor White
Write-Host "       https://obsproject.com/" -ForegroundColor Yellow
Write-Host ""
Write-Host "  4. Inicia la aplicacion:" -ForegroundColor White
Write-Host "       START_APP.bat" -ForegroundColor Yellow
Write-Host ""
Write-Host "  5. Abre en el navegador:" -ForegroundColor White
Write-Host "       http://localhost:5173" -ForegroundColor Yellow
Write-Host ""
