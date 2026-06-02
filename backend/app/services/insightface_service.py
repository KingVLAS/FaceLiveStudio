"""InsightFace wrapper — buffalo_l con CUDA > DirectML > CPU."""
from loguru import logger

try:
    import insightface
    from insightface.app import FaceAnalysis
    INSIGHTFACE_AVAILABLE = True
except Exception:
    INSIGHTFACE_AVAILABLE = False

_face_app = None

# CUDA primero (RTX 4050), luego DirectML como fallback, luego CPU
# TensorRT = más rápido (compila el modelo para RTX 4050)
# CUDA = fallback rápido si TensorRT falla
# CPU = último recurso
_PROVIDERS = ["CUDAExecutionProvider", "CPUExecutionProvider"]


def is_available() -> bool:
    return INSIGHTFACE_AVAILABLE


def get_face_app():
    global _face_app
    if not INSIGHTFACE_AVAILABLE:
        raise RuntimeError("insightface no está instalado.")
    if _face_app is None:
        _log_available_providers()
        logger.info(f"Inicializando InsightFace (buffalo_l) con providers: {_PROVIDERS}")
        app = FaceAnalysis(name="buffalo_l", providers=_PROVIDERS)
        app.prepare(ctx_id=-1, det_size=(320, 320))  # -1 = usa providers onnxruntime
        _face_app = app
        logger.info("InsightFace listo")
    return _face_app


def reset():
    global _face_app
    _face_app = None


def detect_faces(img_bgr):
    return get_face_app().get(img_bgr)


def _log_available_providers():
    try:
        import onnxruntime as ort
        available = ort.get_available_providers()
        logger.info(f"ONNX Runtime providers disponibles: {available}")
        if "CUDAExecutionProvider" in available:
            logger.info("CUDA disponible — usando RTX 4050 via CUDA")
        elif "DmlExecutionProvider" in available:
            logger.warning("CUDA NO disponible — usando DirectML como fallback")
        else:
            logger.warning("Sin GPU — usando CPU (rendimiento bajo)")
    except Exception:
        pass
