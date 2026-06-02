"""
FaceLive Studio Local - Diagnóstico del sistema
Ejecutar con: python installer/check_system.py
"""
import sys
import os
import platform
import shutil
import subprocess
import json
from pathlib import Path

ROOT = Path(__file__).parent.parent

def check(label, ok, detail=""):
    status = "  OK " if ok else " FALTA"
    icon = "[+]" if ok else "[!]"
    line = f"{icon} {status}  {label}"
    if detail:
        line += f"  ({detail})"
    print(line)
    return ok


def run(cmd, capture=True):
    try:
        r = subprocess.run(cmd, capture_output=capture, text=True, timeout=10)
        return r.stdout.strip(), r.returncode == 0
    except Exception:
        return "", False


def section(title):
    print()
    print("=" * 60)
    print(f"  {title}")
    print("=" * 60)


def main():
    print()
    print("╔══════════════════════════════════════════════════════════╗")
    print("║       FaceLive Studio Local — Diagnóstico del sistema    ║")
    print("╚══════════════════════════════════════════════════════════╝")

    results = {}

    # ── Sistema operativo ─────────────────────────────────────────
    section("Sistema operativo")
    os_name = platform.system()
    os_ver = platform.version()
    arch = platform.machine()
    check("Sistema operativo", True, f"{os_name} {platform.release()}")
    check("Versión OS", True, os_ver[:60])
    is_x64 = arch in ("AMD64", "x86_64")
    check("Arquitectura x64", is_x64, arch)
    results["os_ok"] = is_x64

    # ── Python ───────────────────────────────────────────────────
    section("Python")
    py_path = shutil.which("python") or shutil.which("python3")
    has_python = py_path is not None
    if has_python:
        ver_out, _ = run([py_path, "--version"])
        check("Python instalado", True, ver_out)
        is_311 = "3.11" in ver_out or "3.12" in ver_out
        check("Versión Python 3.11+", is_311, ver_out)
    else:
        check("Python instalado", False, "no encontrado en PATH")
    results["python_ok"] = has_python

    pip_path = shutil.which("pip") or shutil.which("pip3")
    has_pip = pip_path is not None
    if has_pip:
        pip_ver, _ = run([pip_path, "--version"])
        check("pip instalado", True, pip_ver[:60])
    else:
        check("pip instalado", False, "no encontrado en PATH")
    results["pip_ok"] = has_pip

    # ── Node / npm ───────────────────────────────────────────────
    section("Node.js / npm")
    node_path = shutil.which("node")
    has_node = node_path is not None
    if has_node:
        node_ver, _ = run(["node", "--version"])
        check("Node.js instalado", True, node_ver)
    else:
        check("Node.js instalado", False, "no encontrado en PATH")
    results["node_ok"] = has_node

    npm_path = shutil.which("npm")
    has_npm = npm_path is not None
    if has_npm:
        npm_ver, _ = run(["npm", "--version"])
        check("npm instalado", True, f"v{npm_ver}")
    else:
        check("npm instalado", False, "no encontrado en PATH")
    results["npm_ok"] = has_npm

    # ── Git ──────────────────────────────────────────────────────
    section("Git")
    git_path = shutil.which("git")
    has_git = git_path is not None
    if has_git:
        git_ver, _ = run(["git", "--version"])
        check("Git instalado", True, git_ver)
    else:
        check("Git instalado", False, "no encontrado en PATH")
    results["git_ok"] = has_git

    # ── FFmpeg ───────────────────────────────────────────────────
    section("FFmpeg")
    ffmpeg_path = shutil.which("ffmpeg")
    has_ffmpeg = ffmpeg_path is not None
    if has_ffmpeg:
        ffmpeg_ver, _ = run(["ffmpeg", "-version"])
        first_line = ffmpeg_ver.split("\n")[0] if ffmpeg_ver else ""
        check("FFmpeg instalado", True, first_line[:60])
    else:
        check("FFmpeg instalado", False, "no encontrado en PATH")
    results["ffmpeg_ok"] = has_ffmpeg

    # ── OBS Studio ───────────────────────────────────────────────
    section("OBS Studio")
    obs_paths = [
        r"C:\Program Files\obs-studio\bin\64bit\obs64.exe",
        r"C:\Program Files (x86)\obs-studio\bin\32bit\obs32.exe",
    ]
    obs_installed = any(os.path.exists(p) for p in obs_paths)
    check("OBS Studio instalado", obs_installed,
          "encontrado" if obs_installed else "no encontrado en rutas estándar")
    results["obs_ok"] = obs_installed

    # ── Librerías Python ─────────────────────────────────────────
    section("Librerías Python")

    def check_import(mod_name, label=None):
        label = label or mod_name
        try:
            __import__(mod_name)
            return check(label, True)
        except ImportError:
            return check(label, False, "pip install " + mod_name)

    check_import("cv2", "OpenCV (cv2)")
    check_import("mediapipe", "MediaPipe")

    has_onnx = False
    try:
        import onnxruntime as ort
        providers = ort.get_available_providers()
        has_onnx = True
        check("ONNX Runtime", True, f"v{ort.__version__}")
        check("Providers ONNX", True, ", ".join(providers))
        results["onnx_gpu"] = "CUDAExecutionProvider" in providers
    except ImportError:
        check("ONNX Runtime", False, "pip install onnxruntime")
        results["onnx_gpu"] = False
    results["onnx_ok"] = has_onnx

    check_import("fastapi", "FastAPI")
    check_import("uvicorn", "Uvicorn")
    check_import("firebase_admin", "Firebase Admin SDK")

    # ── Cámara virtual ───────────────────────────────────────────
    section("Cámara virtual (pyvirtualcam)")
    try:
        import pyvirtualcam
        check("pyvirtualcam importado", True)
        try:
            with pyvirtualcam.Camera(width=1280, height=720, fps=30) as cam:
                check("OBS Virtual Camera backend", True, cam.device)
                results["virtualcam_ok"] = True
        except Exception as e:
            check("OBS Virtual Camera backend", False, str(e)[:80])
            results["virtualcam_ok"] = False
    except ImportError:
        check("pyvirtualcam importado", False, "pip install pyvirtualcam")
        results["virtualcam_ok"] = False

    # ── GPU / NVIDIA / CUDA ──────────────────────────────────────
    section("GPU / NVIDIA / CUDA")
    nvidia_smi = shutil.which("nvidia-smi")
    has_smi = nvidia_smi is not None
    check("nvidia-smi en PATH", has_smi)
    if has_smi:
        smi_out, _ = run(["nvidia-smi", "--query-gpu=name,driver_version,memory.total",
                           "--format=csv,noheader"])
        if smi_out:
            for line in smi_out.strip().split("\n"):
                check("GPU NVIDIA detectada", True, line.strip())
    else:
        check("GPU NVIDIA detectada", False,
              "instalar drivers NVIDIA para aceleración GPU")

    cuda_ok = results.get("onnx_gpu", False)
    check("CUDA disponible para ONNX", cuda_ok,
          "usando CPU fallback" if not cuda_ok else "CUDAExecutionProvider activo")

    # ── Firebase ─────────────────────────────────────────────────
    section("Firebase")
    key_path = ROOT / "firebase" / "serviceAccountKey.json"
    has_key = key_path.exists()
    check("serviceAccountKey.json", has_key,
          str(key_path) if not has_key else "encontrado")
    if has_key:
        try:
            with open(key_path) as f:
                data = json.load(f)
            project_id = data.get("project_id", "?")
            check("JSON válido", True, f"project_id: {project_id}")
        except Exception as e:
            check("JSON válido", False, str(e))
    results["firebase_ok"] = has_key

    # ── Carpetas locales ─────────────────────────────────────────
    section("Carpetas locales")
    folders = [
        ROOT / "local_data",
        ROOT / "local_data" / "projects",
        ROOT / "local_data" / "models",
        ROOT / "local_data" / "temp",
        ROOT / "local_data" / "logs",
    ]
    for folder in folders:
        check(f"local_data/{folder.name}", folder.exists(),
              str(folder) if not folder.exists() else "")

    # ── Resumen final ────────────────────────────────────────────
    section("Resumen")
    critical = {
        "Python": results.get("python_ok", False),
        "pip": results.get("pip_ok", False),
        "Node.js": results.get("node_ok", False),
        "npm": results.get("npm_ok", False),
        "ONNX Runtime": results.get("onnx_ok", False),
    }
    warnings = {
        "Git": results.get("git_ok", False),
        "FFmpeg": results.get("ffmpeg_ok", False),
        "OBS Studio": results.get("obs_ok", False),
        "Cámara virtual": results.get("virtualcam_ok", False),
        "Firebase Key": results.get("firebase_ok", False),
        "GPU/CUDA": results.get("onnx_gpu", False),
    }

    all_critical = all(critical.values())
    print()
    for name, ok in critical.items():
        icon = "[OK]" if ok else "[!!]"
        print(f"  {icon}  CRÍTICO   {name}")
    for name, ok in warnings.items():
        icon = "[OK]" if ok else "[ -]"
        print(f"  {icon}  opcional  {name}")

    print()
    if all_critical:
        print("  [+] Sistema listo para ejecutar FaceLive Studio Local")
    else:
        missing = [k for k, v in critical.items() if not v]
        print(f"  [!] Faltan componentes críticos: {', '.join(missing)}")
        print("      Ejecuta: powershell -ExecutionPolicy Bypass -File installer/install_windows.ps1")
    print()


if __name__ == "__main__":
    main()
