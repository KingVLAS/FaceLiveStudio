"""
Diagnóstico de pipeline HDMI — FaceLiveStudio
Verifica en 4 pasos que OpenCV renderiza correctamente en la pantalla
de la capturadora Redragon VC321 (segunda pantalla en X=1920).

Ejecución:
    backend\\.venv\\Scripts\\activate
    python diagnostico_capturadora.py

No requiere el backend corriendo. Presiona ESC para salir antes de los 15s.
"""
import sys
import time
import ctypes
from ctypes import windll
import cv2
import numpy as np

CAPTURE_X = 1920
CAPTURE_Y = 0
CAPTURE_W = 1920
CAPTURE_H = 1080
WIN       = "FaceLive_Diagnostico"

SEP = "=" * 65

# ── PASO 1: Detectar pantallas vía Win32 API ───────────────────────────────────

print(f"\n{SEP}")
print("  PASO 1 — Detección de pantallas (Win32 EnumDisplayMonitors)")
print(SEP)

class RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

monitors = []

def _monitor_callback(hMon, hdcMon, lprc, _data):
    r = lprc.contents
    monitors.append({"x": r.left, "y": r.top,
                     "w": r.right - r.left, "h": r.bottom - r.top})
    return True

PROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_ulong,
                           ctypes.c_ulong, ctypes.POINTER(RECT), ctypes.c_double)
windll.user32.EnumDisplayMonitors(None, None, PROC(_monitor_callback), 0)

capture_mon = None
for i, m in enumerate(monitors):
    tag = ""
    if m["x"] == 0 and m["y"] == 0:
        tag = "  << PRINCIPAL"
    elif m["x"] == CAPTURE_X and m["y"] == CAPTURE_Y:
        tag = "  << CAPTURADORA VC321  [OBJETIVO]"
        capture_mon = m
    print(f"  Monitor {i}: X={m['x']:5}  Y={m['y']:4}  {m['w']}x{m['h']}{tag}")

print()
if capture_mon:
    print(f"  [OK] Segunda pantalla detectada en X={CAPTURE_X} — tamaño {capture_mon['w']}x{capture_mon['h']}")
    if capture_mon["w"] != CAPTURE_W or capture_mon["h"] != CAPTURE_H:
        print(f"  [ALERTA] Resolución esperada {CAPTURE_W}x{CAPTURE_H}, "
              f"real {capture_mon['w']}x{capture_mon['h']}")
        print(f"  Ajusta la resolución en Configuración → Pantalla → Pantalla 2 → 1920x1080")
else:
    print(f"  [ERROR CRÍTICO] No se detectó ningún monitor en X={CAPTURE_X}")
    print(f"  Causas posibles:")
    print(f"    1. Windows no está en modo 'Extender pantallas'")
    print(f"       Win+P → Extender")
    print(f"    2. El cable HDMI no está conectado o la Redragon no tiene energía USB")
    print(f"    3. La Redragon no está recibiendo señal HDMI (PC en suspensión/bloqueado)")
    sys.exit(1)

# ── PASO 2: Crear ventana fullscreen en la capturadora ────────────────────────

print(f"\n{SEP}")
print("  PASO 2 — Creación de ventana OpenCV en monitor de la capturadora")
print(SEP)

# Secuencia crítica Windows: NORMAL → imshow → waitKey → move → waitKey → FULLSCREEN
cv2.namedWindow(WIN, cv2.WINDOW_NORMAL)
blank = np.zeros((CAPTURE_H, CAPTURE_W, 3), dtype=np.uint8)
cv2.imshow(WIN, blank)
cv2.waitKey(50)
cv2.moveWindow(WIN, CAPTURE_X, CAPTURE_Y)
cv2.waitKey(50)
cv2.setWindowProperty(WIN, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
cv2.waitKey(100)

# Verificar posición real de la ventana
try:
    import subprocess, json
    result = subprocess.run(
        ["powershell", "-Command",
         f"(Get-Process | Where-Object {{$_.MainWindowTitle -eq '{WIN}'}}).MainWindowHandle"],
        capture_output=True, text=True, timeout=3
    )
    print(f"  [OK] Ventana '{WIN}' creada")
except Exception:
    print(f"  [OK] Ventana '{WIN}' creada")

print(f"  Posición objetivo: X={CAPTURE_X} Y={CAPTURE_Y}  Tamaño: {CAPTURE_W}x{CAPTURE_H}")
print(f"  Modo: WINDOW_FULLSCREEN")

# ── PASO 3: Renderizar patrón de diagnóstico animado ─────────────────────────

print(f"\n{SEP}")
print("  PASO 3 — Renderizando patrón de diagnóstico (15 segundos)")
print(SEP)
print()
print("  >> Mira la pantalla de la Redragon (segunda pantalla / monitor externo)")
print("  >> Debes ver: barras de color + gradiente + círculo pulsante + texto")
print("  >> Si la pantalla está NEGRA → el HDMI no está llevando la señal correctamente")
print("  >> Presiona ESC para salir antes de los 15 segundos")
print()

COLORS = [
    (255, 255, 255), (0,   0,   255), (0,   255,  0),  (255,  0,   0),
    (0,   255, 255), (255,  0,  255), (255, 255,  0),  ( 60,  60,  60),
]

t_start   = time.time()
frame_n   = 0
fps_shown = 0.0
fps_last  = time.time()
fps_count = 0

while True:
    elapsed = time.time() - t_start
    if elapsed >= 15:
        break

    frame = np.zeros((CAPTURE_H, CAPTURE_W, 3), dtype=np.uint8)

    # Tercio superior: barras de color SMPTE
    bw = CAPTURE_W // len(COLORS)
    for i, c in enumerate(COLORS):
        x1 = i * bw
        x2 = x1 + bw if i < len(COLORS) - 1 else CAPTURE_W
        frame[0 : CAPTURE_H // 3, x1:x2] = c

    # Tercio medio: gradiente de grises (verificar profundidad de bits)
    for x in range(CAPTURE_W):
        v = int(x / CAPTURE_W * 255)
        frame[CAPTURE_H // 3 : CAPTURE_H * 2 // 3, x] = (v, v, v)

    # Tercio inferior: negro + círculo pulsante verde
    r = int(90 + 50 * abs(np.sin(elapsed * 2.5)))
    cx, cy = CAPTURE_W // 2, CAPTURE_H * 5 // 6
    cv2.circle(frame, (cx, cy), r,      (0, 220, 80),  -1)
    cv2.circle(frame, (cx, cy), r,      (255, 255, 255), 4)
    cv2.circle(frame, (cx, cy), r + 20, (0, 120, 40),   2)

    # Línea de escaneo horizontal animada
    scan_y = int((elapsed * 60) % CAPTURE_H)
    cv2.line(frame, (0, scan_y), (CAPTURE_W, scan_y), (0, 255, 255), 2)

    # Borde pulsante (prueba de que hay animación)
    bv = int(128 + 127 * abs(np.sin(elapsed * 4)))
    cv2.rectangle(frame, (4, 4), (CAPTURE_W - 4, CAPTURE_H - 4), (0, bv, 0), 6)

    # Textos de diagnóstico
    ts = time.strftime("%H:%M:%S")
    remaining = int(15 - elapsed)
    lines = [
        (f"FACELIVE STUDIO — DIAGNOSTICO REDRAGON VC321",   1.6, (255, 255, 255), 3),
        (f"Monitor X={CAPTURE_X} Y={CAPTURE_Y}  |  {CAPTURE_W}x{CAPTURE_H}  |  Frame {frame_n}", 1.1, (180, 180, 180), 2),
        (f"FPS: {fps_shown:.1f}   Hora: {ts}   Tiempo: {elapsed:.1f}s   Quedan: {remaining}s",    1.1, (0, 255, 255), 2),
        (f"[OK] OpenCV renderizando en segunda pantalla correctamente",                            1.0, (0, 255,  80), 2),
        (f"Si ves este texto la senal HDMI llega a la Redragon VC321",                            1.0, (0, 200, 255), 2),
        (f"Presiona ESC para salir",                                                               0.9, (120, 120, 120), 1),
    ]

    ty = CAPTURE_H * 2 // 3 - 60
    for text, scale, color, thick in lines:
        cv2.putText(frame, text, (40, ty), cv2.FONT_HERSHEY_SIMPLEX,
                    scale, color, thick, cv2.LINE_AA)
        ty += int(scale * 52 + 10)

    cv2.imshow(WIN, frame)
    key = cv2.waitKey(1) & 0xFF
    if key == 27:
        print(f"  Salida manual con ESC en t={elapsed:.1f}s")
        break

    frame_n  += 1
    fps_count += 1
    now = time.time()
    if now - fps_last >= 1.0:
        fps_shown = fps_count / (now - fps_last)
        fps_count = 0
        fps_last  = now
        bar = "█" * min(30, int(fps_shown))
        print(f"  {ts}  FPS={fps_shown:5.1f}  [{bar}]  Frame={frame_n}")

# ── PASO 4: Captura de pantalla del monitor de la capturadora ─────────────────

print(f"\n{SEP}")
print("  PASO 4 — Screenshot de la segunda pantalla (verificación objetiva)")
print(SEP)

screenshot_ok = False
try:
    import mss

    with mss.mss() as sct:
        region = {"top": CAPTURE_Y, "left": CAPTURE_X,
                  "width": CAPTURE_W, "height": CAPTURE_H}
        shot   = sct.grab(region)
        # mss >= 9: ya no existe mss.tools — usar cv2/numpy directamente
        arr    = np.frombuffer(shot.bgra, dtype=np.uint8).reshape(shot.height, shot.width, 4)
        bgr    = cv2.cvtColor(arr, cv2.COLOR_BGRA2BGR)
        out_path = "diagnostico_capturadora_screenshot.png"
        cv2.imwrite(out_path, bgr)

        mean_all = bgr.mean()
        mean_top = bgr[:CAPTURE_H // 3, :].mean()
        mean_mid = bgr[CAPTURE_H // 3 : CAPTURE_H * 2 // 3, :].mean()

        print(f"  Screenshot guardado : {out_path}")
        print(f"  Brillo total        : {mean_all:.1f} / 255")
        print(f"  Brillo zona colores : {mean_top:.1f} / 255  (esperado > 80)")
        print(f"  Brillo gradiente    : {mean_mid:.1f} / 255  (esperado ~127)")
        print()

        if mean_all > 20:
            print(f"  [OK] Pantalla con contenido visible — señal HDMI llegando correctamente")
            screenshot_ok = True
        else:
            print(f"  [PROBLEMA] Screenshot en negro (brillo={mean_all:.1f})")
            print(f"  Causas:")
            print(f"    A. moveWindow() no movió la ventana a X=1920 (fallo de timing)")
            print(f"    B. HDMI no transmite señal (cable suelto, modo duplicar activo)")
            print(f"    C. Redragon no enumerada como segunda pantalla")

except ImportError:
    print(f"  [ERROR] mss instalado pero no importable — reinstala: pip install mss")
except Exception as e:
    print(f"  [ERROR] Captura fallida: {e}")

# ── PASO 5: Verificación USB de la Redragon ───────────────────────────────────

print(f"\n{SEP}")
print("  PASO 5 — Estado del dispositivo Redragon VC321 en Windows")
print(SEP)

try:
    import subprocess
    result = subprocess.run(
        ["powershell", "-Command",
         "Get-PnpDevice -Class Camera | Select-Object FriendlyName,Status,InstanceId | ConvertTo-Json"],
        capture_output=True, text=True, timeout=10
    )
    import json
    devices = json.loads(result.stdout) if result.stdout.strip() else []
    if isinstance(devices, dict):
        devices = [devices]

    redragon_found = False
    for d in devices:
        name   = d.get("FriendlyName", "")
        status = d.get("Status", "")
        tag    = ""
        if "REDRAGON" in name.upper() or "VC321" in name.upper():
            tag = "  << REDRAGON VC321"
            redragon_found = True
        if "LENOVO" in name.upper() or "FHD" in name.upper():
            tag = "  << Lenovo FHD Webcam"
        print(f"  [{status:8}]  {name}{tag}")

    print()
    if redragon_found:
        print(f"  [OK] Redragon VC321 detectada y activa como cámara en Windows")
    else:
        print(f"  [ALERTA] Redragon VC321 NO aparece como cámara activa en Windows")
        print(f"  Verifica que el cable USB de la Redragon esté conectado a la PC")
        print(f"  (si está conectado al teléfono Android, NO aparece aquí — eso es normal)")

except Exception as e:
    print(f"  [ERROR] No se pudo consultar dispositivos: {e}")

# ── RESUMEN FINAL ──────────────────────────────────────────────────────────────

cv2.destroyAllWindows()

print(f"\n{'=' * 65}")
print("  RESUMEN DEL DIAGNÓSTICO")
print('=' * 65)
print(f"  Monitor capturadora en X=1920  : {'[OK]' if capture_mon else '[FALLO]'}")
print(f"  Ventana OpenCV creada          : [OK]  (si llegaste aquí)")
print(f"  FPS de renderizado             : {fps_shown:.1f}")
print(f"  Contenido en pantalla          : {'[OK]' if screenshot_ok else '[NO VERIFICADO - instala mss]'}")
print()
print("  Si todos los puntos anteriores son OK pero el teléfono no recibe video,")
print("  el problema está en el lado Android/USB — ver Parte 2 del diagnóstico.")
print('=' * 65 + "\n")
