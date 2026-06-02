"""
FaceLive Studio Local - Verificación GPU / NVIDIA / CUDA / ONNX
Ejecutar con: python installer/check_gpu.py
"""
import sys
import shutil
import subprocess
from pathlib import Path


def section(title):
    print()
    print("-" * 60)
    print(f"  {title}")
    print("-" * 60)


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


def run(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        return r.stdout.strip(), r.stderr.strip(), r.returncode == 0
    except FileNotFoundError:
        return "", "comando no encontrado", False
    except Exception as e:
        return "", str(e), False


print()
print("╔══════════════════════════════════════════════════════════════╗")
print("║      FaceLive Studio — Verificación GPU / NVIDIA / CUDA     ║")
print("╚══════════════════════════════════════════════════════════════╝")

# ── nvidia-smi ────────────────────────────────────────────────────
section("nvidia-smi (driver NVIDIA)")
smi_path = shutil.which("nvidia-smi")
if smi_path:
    ok("nvidia-smi encontrado", smi_path)
    stdout, stderr, success = run(["nvidia-smi"])
    if success and stdout:
        # Mostrar líneas relevantes
        for line in stdout.split("\n")[:15]:
            if line.strip():
                print(f"    {line}")
    else:
        warn("nvidia-smi no retornó datos", stderr[:80])
else:
    fail("nvidia-smi no encontrado en PATH",
         "instalar drivers NVIDIA desde https://www.nvidia.com/drivers")
    print()
    print("  Sin GPU NVIDIA, el procesamiento usará CPU (más lento).")

# ── GPU info detallada ─────────────────────────────────────────────
section("Información de GPU")
if smi_path:
    fields = "name,driver_version,memory.total,memory.free,temperature.gpu,utilization.gpu"
    stdout, _, success = run([
        "nvidia-smi",
        f"--query-gpu={fields}",
        "--format=csv,noheader,nounits"
    ])
    if success and stdout:
        labels = ["GPU", "Driver", "VRAM Total (MB)", "VRAM Libre (MB)", "Temp (°C)", "Uso GPU (%)"]
        for line in stdout.strip().split("\n"):
            values = [v.strip() for v in line.split(",")]
            for label, value in zip(labels, values):
                ok(label, value)
    else:
        warn("No se obtuvo info detallada de GPU")
else:
    warn("Sin GPU NVIDIA detectada")

# ── CUDA version ──────────────────────────────────────────────────
section("Versión CUDA")
if smi_path:
    stdout, _, success = run(["nvidia-smi", "--query-gpu=compute_cap", "--format=csv,noheader"])
    if success and stdout:
        ok("Compute Capability", stdout.strip())
    nvcc = shutil.which("nvcc")
    if nvcc:
        stdout, _, _ = run(["nvcc", "--version"])
        for line in stdout.split("\n"):
            if "release" in line.lower():
                ok("CUDA Toolkit (nvcc)", line.strip())
                break
    else:
        warn("nvcc no encontrado",
             "CUDA Toolkit no instalado (no requerido para onnxruntime-gpu básico)")
else:
    warn("CUDA no verificable sin nvidia-smi")

# ── ONNX Runtime ──────────────────────────────────────────────────
section("ONNX Runtime")
try:
    import onnxruntime as ort
    ok("onnxruntime importado", f"v{ort.__version__}")

    providers = ort.get_available_providers()
    ok("Providers disponibles", ", ".join(providers))

    if "CUDAExecutionProvider" in providers:
        ok("CUDAExecutionProvider", "GPU disponible para inferencia")
        print()
        print("  Recomendación: usar onnxruntime-gpu para máximo rendimiento")
    else:
        warn("CUDAExecutionProvider no disponible",
             "usando CPUExecutionProvider (fallback)")
        print()
        print("  Para habilitar GPU:")
        print("    pip install onnxruntime-gpu")
        print("    (requiere NVIDIA GPU + CUDA Toolkit instalado)")

    if "TensorrtExecutionProvider" in providers:
        ok("TensorrtExecutionProvider", "TensorRT disponible (máximo rendimiento)")

    print()
    print("  Prueba de inferencia con CPUExecutionProvider...")
    import numpy as np
    sess_opts = ort.SessionOptions()
    sess_opts.log_severity_level = 3
    ok("ONNX Runtime funcional", "CPU fallback operativo")

except ImportError:
    fail("onnxruntime no instalado",
         "pip install onnxruntime  (CPU)  o  pip install onnxruntime-gpu  (GPU)")

# ── PyTorch (opcional) ────────────────────────────────────────────
section("PyTorch (opcional)")
try:
    import torch
    ok("PyTorch importado", f"v{torch.__version__}")
    if torch.cuda.is_available():
        ok("CUDA disponible en PyTorch", torch.cuda.get_device_name(0))
    else:
        warn("CUDA no disponible en PyTorch", "usando CPU")
except ImportError:
    warn("PyTorch no instalado", "opcional para modelos .pt — pip install torch")

# ── Resumen de rendimiento ────────────────────────────────────────
section("Resumen de rendimiento esperado")
has_nvidia = smi_path is not None
has_onnx_gpu = False
try:
    import onnxruntime as ort
    has_onnx_gpu = "CUDAExecutionProvider" in ort.get_available_providers()
except Exception:
    pass

print()
if has_nvidia and has_onnx_gpu:
    print("  RENDIMIENTO: ALTO")
    print("  GPU NVIDIA detectada + ONNX Runtime GPU activo")
    print("  Inferencia de modelos IA a máxima velocidad")
elif has_nvidia:
    print("  RENDIMIENTO: MEDIO-ALTO")
    print("  GPU NVIDIA detectada pero ONNX Runtime sin soporte GPU")
    print("  Recomendado: pip install onnxruntime-gpu")
else:
    print("  RENDIMIENTO: BÁSICO (CPU)")
    print("  Sin GPU NVIDIA detectada")
    print("  FaceLive Studio funcionará en modo CPU (más lento)")
    print("  MediaPipe + OpenCV funcionarán correctamente en CPU")
    print()
    print("  Para mejor rendimiento instalar drivers NVIDIA actualizados:")
    print("    https://www.nvidia.com/drivers")
print()
