"""
Live face swap — arquitectura dual-thread para fluidez máxima.

Thread display  (30fps): lee webcam → muestra último resultado disponible.
Thread swap    (~15fps): corre detect+swap+blend en GPU → almacena resultado.

El usuario ve 30fps suaves. La cara se actualiza cada vez que el swap termina.
"""
import queue
import threading
import time
import cv2
import numpy as np
from pathlib import Path
from loguru import logger
from typing import Optional

from .insightface_service import detect_faces, is_available as insightface_available
from .golden_test_service import MODEL_PATH


# ── Estado global ──────────────────────────────────────────────────────────────
_lock = threading.Lock()
_state = {
    "running": False,
    "source_path": None,
    "source_face": None,
    "swapper": None,
    "latest_frame": None,   # JPEG bytes para el stream MJPEG
    "last_processed": None, # último frame swap completo (numpy BGR)
    "fps": 0.0,             # FPS del display
    "swap_fps": 0.0,        # FPS del pipeline swap
    "active_provider": "—", # CUDA / DirectML / CPU
    "faces_detected": 0,
    "swap_active": False,
    "virtual_cam_active": False,
    "error": None,
    "cam_index": 0,
    "width": 1280,
    "height": 720,
}
_thread: Optional[threading.Thread] = None
_stop_event = threading.Event()

# Cola de 1 slot: el swap worker siempre procesa el frame MÁS RECIENTE
_frame_queue: queue.Queue = queue.Queue(maxsize=1)

_GPU_PROVIDERS = ["CUDAExecutionProvider", "CPUExecutionProvider"]
_DETECT_EVERY_N = 5  # detectar cada 5 frames procesados (~3fps detección, suficiente)

# ── Ventana de salida hacia la capturadora de hardware ─────────────────────
# La capturadora (Redragon VC321) está configurada como segunda pantalla
# en modo "Extender" a la derecha del monitor principal (X=1920, Y=0).
# OpenCV renderiza aquí en pantalla completa → el hardware HDMI lleva la señal.
_WINDOW_NAME = "FaceLiveStudio_Output"
_CAPTURE_X   = 1920   # Coordenada X donde inicia el monitor de la capturadora
_CAPTURE_Y   = 0      # Coordenada Y (borde superior)
_CAPTURE_W   = 1920   # Resolución horizontal del monitor de la capturadora
_CAPTURE_H   = 1080   # Resolución vertical del monitor de la capturadora


# ── Pipeline de calidad ────────────────────────────────────────────────────────

def _blend_swapped(original: np.ndarray, swapped: np.ndarray, face) -> np.ndarray:
    """
    Blend rápido: opera solo sobre el bounding box de la cara (no el frame completo).
    Un frame 1280x720 completo = 921k pixels. Una cara de 300x300 = 90k pixels → 10x más rápido.
    """
    h, w = original.shape[:2]
    bbox = face.bbox.astype(int)
    face_w = bbox[2] - bbox[0]
    face_h = bbox[3] - bbox[1]

    # Expandir el bbox para incluir la zona de transición
    pad = int(max(face_w, face_h) * 0.35)
    x1 = max(0, bbox[0] - pad)
    y1 = max(0, bbox[1] - pad)
    x2 = min(w, bbox[2] + pad)
    y2 = min(h, bbox[3] + pad)
    if x2 <= x1 or y2 <= y1:
        return swapped

    rw, rh = x2 - x1, y2 - y1
    orig_r  = original[y1:y2, x1:x2]
    swap_r  = swapped [y1:y2, x1:x2]

    # Mask con landmarks (106pt) o bbox fallback — solo sobre la región
    lm = getattr(face, "landmark_2d_106", None)
    if lm is not None and len(lm) >= 4:
        pts = np.clip((lm.astype(np.int32) - [x1, y1]),
                      [0, 0], [rw - 1, rh - 1])
    else:
        pts = np.array([[bbox[0]-x1, bbox[1]-y1],
                        [bbox[2]-x1, bbox[1]-y1],
                        [bbox[2]-x1, bbox[3]-y1],
                        [bbox[0]-x1, bbox[3]-y1]])

    mask = np.zeros((rh, rw), dtype=np.uint8)
    cv2.fillConvexPoly(mask, cv2.convexHull(pts), 255)

    # Erosión + blur solo sobre la región pequeña → muy rápido
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))
    mask = cv2.erode(mask, k, iterations=1)
    mask = cv2.GaussianBlur(mask, (21, 21), 8)

    alpha = mask[:, :, np.newaxis].astype(np.float32) / 255.0
    blended = (swap_r.astype(np.float32) * alpha +
               orig_r.astype(np.float32) * (1.0 - alpha)).astype(np.uint8)

    result = swapped.copy()
    result[y1:y2, x1:x2] = blended
    return result


# ── Public API ─────────────────────────────────────────────────────────────────

def get_status() -> dict:
    with _lock:
        return {
            "running": _state["running"],
            "swap_active": _state["swap_active"],
            "virtual_cam_active": _state["virtual_cam_active"],
            "fps": round(_state["fps"], 1),
            "swap_fps": round(_state["swap_fps"], 1),
            "active_provider": _state["active_provider"],
            "faces_detected": _state["faces_detected"],
            "source_loaded": _state["source_face"] is not None,
            "source_path": str(_state["source_path"]) if _state["source_path"] else None,
            "model_exists": MODEL_PATH.exists(),
            "insightface_available": insightface_available(),
            "error": _state["error"],
            "cam_index": _state["cam_index"],
            "resolution": f"{_state['width']}x{_state['height']}",
        }


def load_source_face(image_path: Path) -> dict:
    if not insightface_available():
        return {"ok": False, "error": "insightface no está instalado"}
    img = cv2.imread(str(image_path))
    if img is None:
        return {"ok": False, "error": f"No se pudo leer: {image_path}"}
    try:
        faces = detect_faces(img)
    except Exception as e:
        return {"ok": False, "error": f"Error detectando cara: {e}"}
    if not faces:
        return {"ok": False, "error": "No se detectó ningún rostro. Usa una foto frontal con buena iluminación."}
    with _lock:
        _state["source_face"] = faces[0]
        _state["source_path"] = image_path
        _state["swap_active"] = _state["running"]
        _state["last_processed"] = None  # fuerza refresh con nueva cara
    logger.info(f"Source face cargada: {image_path}")
    return {"ok": True, "faces_found": len(faces)}


def _load_swapper():
    if not MODEL_PATH.exists():
        return None
    try:
        import onnxruntime
        import insightface
        swapper = insightface.model_zoo.get_model(
            str(MODEL_PATH), download=False, download_zip=False
        )
        try:
            opts = onnxruntime.SessionOptions()
            opts.graph_optimization_level = onnxruntime.GraphOptimizationLevel.ORT_ENABLE_ALL
            gpu_sess = onnxruntime.InferenceSession(
                str(MODEL_PATH), sess_options=opts, providers=_GPU_PROVIDERS
            )
            active = gpu_sess.get_providers()
            logger.info(f"inswapper providers activos: {active}")
            if hasattr(swapper, "session"):
                swapper.session = gpu_sess

            # Guardar el provider real para mostrarlo en el UI
            if "TensorrtExecutionProvider" in active:
                provider_label = "TensorRT"
                logger.info("inswapper corriendo en TensorRT (RTX 4050) — maximo rendimiento")
            elif "CUDAExecutionProvider" in active:
                provider_label = "CUDA"
                logger.info("inswapper corriendo en CUDA (RTX 4050)")
            elif "DmlExecutionProvider" in active:
                provider_label = "DirectML"
                logger.warning("inswapper en DirectML")
            else:
                provider_label = "CPU"
                logger.warning("inswapper en CPU (sin GPU)")
            with _lock:
                _state["active_provider"] = provider_label
        except Exception as e:
            logger.warning(f"GPU para inswapper no disponible: {e}")
        return swapper
    except Exception as e:
        logger.error(f"Error cargando swapper: {e}")
        return None


def start(cam_index: int = 0) -> dict:
    global _thread, _stop_event
    with _lock:
        if _state["running"]:
            return {"ok": False, "error": "Ya está corriendo"}
        _state["cam_index"] = cam_index
        _state["error"] = None
        _state["last_processed"] = None
    _stop_event = threading.Event()
    _thread = threading.Thread(target=_loop, daemon=True)
    _thread.start()
    time.sleep(0.5)
    with _lock:
        return {"ok": _state["running"], "error": _state["error"]}


def stop() -> dict:
    global _thread
    _stop_event.set()
    if _thread:
        _thread.join(timeout=3.0)
    with _lock:
        _state["running"] = False
        _state["swap_active"] = False
        _state["virtual_cam_active"] = False
        _state["latest_frame"] = None
        _state["last_processed"] = None
    return {"ok": True}


def get_latest_frame() -> Optional[bytes]:
    with _lock:
        return _state["latest_frame"]


# ── Thread de swap (pesado, corre en paralelo) ─────────────────────────────────

def _swap_worker(swapper) -> None:
    """Consume frames de la cola, corre el pipeline completo y almacena resultado."""
    detect_counter = 0
    cached_faces = []
    sfps_counter = 0
    sfps_time = time.time()

    while not _stop_event.is_set():
        try:
            frame = _frame_queue.get(timeout=0.05)
        except queue.Empty:
            continue

        with _lock:
            src_face = _state["source_face"]
            swap_ok = _state["swap_active"] and swapper is not None and src_face is not None

        if not swap_ok:
            with _lock:
                _state["last_processed"] = frame
            continue

        try:
            detect_counter += 1
            if detect_counter % _DETECT_EVERY_N == 0 or not cached_faces:
                cached_faces = detect_faces(frame)

            if cached_faces:
                tgt = max(cached_faces,
                          key=lambda f: (f.bbox[2]-f.bbox[0])*(f.bbox[3]-f.bbox[1]))
                raw = swapper.get(frame.copy(), tgt, src_face, paste_back=True)
                result = _blend_swapped(frame, raw, tgt)
                with _lock:
                    _state["faces_detected"] = len(cached_faces)
                    _state["last_processed"] = result
            else:
                with _lock:
                    _state["faces_detected"] = 0
                    _state["last_processed"] = frame

        except Exception as e:
            logger.warning(f"Swap error: {e}")
            with _lock:
                _state["last_processed"] = frame

        sfps_counter += 1
        now = time.time()
        if now - sfps_time >= 1.0:
            with _lock:
                _state["swap_fps"] = sfps_counter / (now - sfps_time)
            sfps_counter = 0
            sfps_time = now


# ── Thread de display (rápido, 30fps) ─────────────────────────────────────────

def _loop() -> None:
    cam_idx = _state["cam_index"]
    logger.info(f"Abriendo cámara {cam_idx}...")
    cap = cv2.VideoCapture(cam_idx, cv2.CAP_DSHOW)
    if not cap.isOpened():
        with _lock:
            _state["error"] = f"No se pudo abrir la cámara {cam_idx}."
        return

    # Forzar MJPEG en la cámara para conseguir 30fps en USB (YUV2 limita a ~10fps)
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    cap.set(cv2.CAP_PROP_FPS, 30)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    with _lock:
        _state["running"] = True
        _state["width"] = w
        _state["height"] = h
        _state["swap_active"] = _state["source_face"] is not None
        swapper = _state["swapper"]

    if swapper is None:
        swapper = _load_swapper()
        with _lock:
            _state["swapper"] = swapper

    # ── Inicializar ventana OpenCV en el monitor de la capturadora ────────────
    # Secuencia crítica en Windows:
    #  1. WINDOW_NORMAL permite mover/redimensionar antes de fullscreen
    #  2. imshow + waitKey(1) fuerza la creación real del HWND en el OS
    #  3. moveWindow lo ubica en X=1920 (pantalla de la capturadora)
    #  4. WND_PROP_FULLSCREEN lo expande al tamaño completo de ese monitor
    cv2.namedWindow(_WINDOW_NAME, cv2.WINDOW_NORMAL)
    blank = np.zeros((h, w, 3), dtype=np.uint8)
    cv2.imshow(_WINDOW_NAME, blank)
    cv2.waitKey(1)
    cv2.moveWindow(_WINDOW_NAME, _CAPTURE_X, _CAPTURE_Y)
    cv2.waitKey(1)
    cv2.setWindowProperty(_WINDOW_NAME, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
    cv2.waitKey(1)
    with _lock:
        _state["virtual_cam_active"] = True
    logger.info(f"Ventana de salida activa en ({_CAPTURE_X},{_CAPTURE_Y}) — capturadora Redragon VC321")

    # Arrancar el thread de swap
    swap_t = threading.Thread(target=_swap_worker, args=(swapper,), daemon=True)
    swap_t.start()

    fps_counter = 0
    fps_time = time.time()

    logger.info(f"Display loop iniciado {w}x{h} — swap pipeline en thread paralelo")
    try:
        while not _stop_event.is_set():
            ok, frame = cap.read()
            if not ok:
                time.sleep(0.01)
                continue

            # Enviar frame al worker (sin bloquear — siempre el más reciente)
            try:
                _frame_queue.put_nowait(frame.copy())
            except queue.Full:
                try:
                    _frame_queue.get_nowait()
                except queue.Empty:
                    pass
                try:
                    _frame_queue.put_nowait(frame.copy())
                except queue.Full:
                    pass

            # Mostrar: último swap disponible, o frame crudo si no hay aún
            with _lock:
                display = _state["last_processed"]
            output = display if display is not None else frame

            # MJPEG para el navegador
            _, jpeg = cv2.imencode(".jpg", output, [cv2.IMWRITE_JPEG_QUALITY, 90])
            with _lock:
                _state["latest_frame"] = jpeg.tobytes()

            # ── Renderizar en la ventana de la capturadora de hardware ──────────
            # INTER_NEAREST es 3x más rápido que INTER_LINEAR para upscale 16:9.
            # La calidad visual es igual dado que la Redragon recomprime a MJPEG de todas formas.
            display_out = cv2.resize(output, (_CAPTURE_W, _CAPTURE_H),
                                     interpolation=cv2.INTER_NEAREST)
            cv2.imshow(_WINDOW_NAME, display_out)
            cv2.waitKey(1)

            fps_counter += 1
            now = time.time()
            if now - fps_time >= 1.0:
                with _lock:
                    _state["fps"] = fps_counter / (now - fps_time)
                fps_counter = 0
                fps_time = now

    finally:
        _stop_event.set()
        swap_t.join(timeout=2.0)
        cap.release()
        cv2.destroyWindow(_WINDOW_NAME)
        with _lock:
            _state["running"] = False
            _state["virtual_cam_active"] = False
            _state["swap_active"] = False
        logger.info("Loop detenido — ventana de capturadora cerrada")
