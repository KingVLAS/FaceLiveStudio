"""Face swap using InsightFace + inswapper_128.onnx."""
import cv2
import numpy as np
from pathlib import Path
from loguru import logger
from typing import Tuple

from .insightface_service import detect_faces, is_available as insightface_available


def _load_swapper(model_path: Path):
    if not insightface_available():
        raise RuntimeError("insightface no está instalado.")
    import insightface
    swapper = insightface.model_zoo.get_model(
        str(model_path),
        download=False,
        download_zip=False,
    )
    return swapper


def swap_faces(
    source_path: Path,
    target_path: Path,
    model_path: Path,
) -> Tuple[np.ndarray, int, int, list[str]]:
    """
    Returns (result_bgr, n_source_faces, n_target_faces, warnings).
    Raises ValueError with a clear message on any failure.
    """
    warnings: list[str] = []

    source_img = cv2.imread(str(source_path))
    target_img = cv2.imread(str(target_path))

    if source_img is None:
        raise ValueError(f"No se pudo leer la imagen source: {source_path}")
    if target_img is None:
        raise ValueError(f"No se pudo leer la imagen target: {target_path}")

    logger.info("Detectando rostros en source...")
    source_faces = detect_faces(source_img)
    if not source_faces:
        raise ValueError(
            "No se detectó ningún rostro en la imagen source. "
            "Usa una foto con el rostro visible, bien iluminado y frontal."
        )

    logger.info("Detectando rostros en target...")
    target_faces = detect_faces(target_img)
    if not target_faces:
        raise ValueError(
            "No se detectó ningún rostro en la imagen target. "
            "Usa una foto con el rostro visible, bien iluminado y frontal."
        )

    source_face = source_faces[0]

    # Use largest target face
    if len(target_faces) > 1:
        warnings.append(f"Se detectaron {len(target_faces)} rostros en target. Se usará el más grande.")
        target_face = max(target_faces, key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]))
    else:
        target_face = target_faces[0]

    logger.info("Cargando modelo inswapper_128.onnx...")
    swapper = _load_swapper(model_path)

    logger.info("Ejecutando face swap...")
    result = target_img.copy()
    result = swapper.get(result, target_face, source_face, paste_back=True)

    return result, len(source_faces), len(target_faces), warnings
