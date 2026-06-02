"""
FaceLive Studio Local - Verificación de cámara virtual OBS
Ejecutar con: python installer/check_virtual_camera.py
"""
import sys
import os
import shutil
import subprocess
from pathlib import Path


def section(title):
    print()
    print("-" * 50)
    print(f"  {title}")
    print("-" * 50)


def ok(msg, detail=""):
    line = f"  [OK]  {msg}"
    if detail:
        line += f"  ({detail})"
    print(line)


def fail(msg, detail=""):
    line = f"  [!!]  {msg}"
    if detail:
        line += f"  ({detail})"
    print(line)


def warn(msg, detail=""):
    line = f"  [ -]  {msg}"
    if detail:
        line += f"  ({detail})"
    print(line)


print()
print("╔══════════════════════════════════════════════════════════╗")
print("║      FaceLive Studio — Verificación Cámara Virtual       ║")
print("╚══════════════════════════════════════════════════════════╝")

# ── OBS instalado ──────────────────────────────────────────────────
section("OBS Studio")
obs_paths = [
    r"C:\Program Files\obs-studio\bin\64bit\obs64.exe",
    r"C:\Program Files (x86)\obs-studio\bin\32bit\obs32.exe",
]
obs_exe = next((p for p in obs_paths if os.path.exists(p)), None)
if obs_exe:
    ok("OBS Studio encontrado", obs_exe)
else:
    fail("OBS Studio no encontrado",
         "ejecuta: winget install --id OBSProject.OBSStudio -e --source winget")

# ── OBS Virtual Camera DLL ─────────────────────────────────────────
section("OBS Virtual Camera DLL")
vcam_dll_paths = [
    r"C:\Program Files\obs-studio\data\obs-plugins\obs-virtualcam-module\obs-virtualcam-module32.dll",
    r"C:\Program Files\obs-studio\data\obs-plugins\obs-virtualcam-module\obs-virtualcam-module64.dll",
    r"C:\Windows\SysWOW64\obs-virtualcam-module32.dll",
    r"C:\Windows\System32\obs-virtualcam-module64.dll",
]
found_dll = [p for p in vcam_dll_paths if os.path.exists(p)]
if found_dll:
    for dll in found_dll:
        ok("DLL Virtual Camera", dll)
else:
    warn("DLL Virtual Camera no encontrada",
         "abre OBS > Tools > Virtual Camera > Start para registrarla")

# ── pyvirtualcam ───────────────────────────────────────────────────
section("pyvirtualcam")
try:
    import pyvirtualcam
    ok("pyvirtualcam importado", f"ruta: {pyvirtualcam.__file__}")
except ImportError:
    fail("pyvirtualcam no instalado", "pip install pyvirtualcam")
    print()
    print("  Para instalar en el entorno virtual del proyecto:")
    print("    backend\\.venv\\Scripts\\activate")
    print("    pip install pyvirtualcam")
    sys.exit(1)

# ── Intentar abrir cámara virtual ─────────────────────────────────
section("Prueba de cámara virtual")
import numpy as np

print("  Intentando abrir OBS Virtual Camera (1280x720 @ 30fps)...")
try:
    with pyvirtualcam.Camera(width=1280, height=720, fps=30) as cam:
        ok("Cámara virtual abierta", cam.device)
        frame = np.zeros((720, 1280, 3), dtype=np.uint8)
        frame[:, :, 1] = 100  # verde
        cam.send(frame)
        cam.sleep_until_next_frame()
        ok("Frame de prueba enviado", "imagen verde 1280x720")
    ok("Cámara virtual cerrada correctamente")
except Exception as e:
    err = str(e)
    fail("No se pudo abrir cámara virtual", err[:100])
    print()
    print("  Posibles soluciones:")
    print("  1. Abre OBS Studio")
    print("  2. Ve a Tools > Virtual Camera")
    print("  3. Haz clic en 'Start Virtual Camera'")
    print("  4. Cierra OBS (la cámara queda registrada en el sistema)")
    print("  5. Vuelve a ejecutar este script")
    print()
    if "obs" in err.lower() or "backend" in err.lower():
        print("  Si el error menciona 'obs-virtualcam' o 'backend':")
        print("  - Asegúrate de tener OBS Studio 28+ instalado")
        print("  - La DLL debe estar registrada en el sistema")

# ── Cámaras del sistema ────────────────────────────────────────────
section("Cámaras detectadas por OpenCV")
try:
    import cv2
    found_cameras = []
    for i in range(5):
        cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
        if cap.isOpened():
            found_cameras.append(i)
            cap.release()
    if found_cameras:
        ok(f"Cámaras físicas detectadas", f"índices: {found_cameras}")
    else:
        warn("No se detectaron cámaras físicas", "¿cámara conectada?")
except ImportError:
    warn("OpenCV no disponible", "pip install opencv-python")

print()
print("  Diagnóstico completado.")
print()
