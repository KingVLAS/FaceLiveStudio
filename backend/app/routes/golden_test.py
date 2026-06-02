"""Golden Test API routes."""
import time
import shutil
import cv2
import onnxruntime as ort
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse

from ..services import golden_test_service as svc
from ..services import insightface_service as isvc
from ..services.face_swap_service import swap_faces

router = APIRouter(prefix="/golden-test", tags=["golden-test"])


@router.get("/status")
def get_status():
    default_source = svc.find_default_source()
    model_ok = svc.model_exists()
    insightface_ok = isvc.is_available()

    try:
        import onnxruntime
        onnx_ok = True
        onnx_providers = ort.get_available_providers()
    except Exception:
        onnx_ok = False
        onnx_providers = []

    try:
        import mediapipe
        mp_ok = True
    except Exception:
        mp_ok = False

    missing = []
    if not default_source:
        missing.append("micara.jpg (o .png/.jpeg/.webp) en el Escritorio")
    if not model_ok:
        missing.append(f"inswapper_128.onnx en {svc.MODEL_PATH}")
    if not insightface_ok:
        missing.append("insightface (pip install insightface)")

    return {
        "source_default_exists": default_source is not None,
        "source_default_path": str(default_source) if default_source else None,
        "source_candidates_checked": svc.source_candidates_info(),
        "model_exists": model_ok,
        "model_path": str(svc.MODEL_PATH),
        "insightface_available": insightface_ok,
        "mediapipe_available": mp_ok,
        "onnxruntime_available": onnx_ok,
        "onnx_providers": onnx_providers,
        "ready": default_source is not None and model_ok and insightface_ok,
        "missing_requirements": missing,
    }


@router.get("/source-preview")
def source_preview():
    src = svc.find_default_source()
    if not src:
        raise HTTPException(
            status_code=404,
            detail="No se encontró micara.jpg (o .png/.jpeg/.webp) en el Escritorio.",
        )
    return FileResponse(str(src), media_type="image/jpeg")


@router.get("/result/{test_id}")
def get_result(test_id: str):
    # Sanitize test_id to prevent path traversal
    if "/" in test_id or "\\" in test_id or ".." in test_id:
        raise HTTPException(status_code=400, detail="test_id inválido")
    result = svc.get_result_path(test_id)
    if not result:
        raise HTTPException(status_code=404, detail="Resultado no encontrado")
    return FileResponse(str(result), media_type="image/jpeg")


@router.post("/run")
async def run_golden_test(
    target_image: UploadFile = File(...),
    source_image: Optional[UploadFile] = File(None),
    authorization_confirmed: bool = Form(...),
):
    if not authorization_confirmed:
        raise HTTPException(
            status_code=400,
            detail="Debes confirmar que tienes autorización para usar estas imágenes.",
        )

    if not svc.model_exists():
        raise HTTPException(
            status_code=422,
            detail=(
                f"Falta el modelo inswapper_128.onnx. "
                f"Colócalo en: {svc.MODEL_PATH}"
            ),
        )

    if not isvc.is_available():
        raise HTTPException(
            status_code=422,
            detail="insightface no está instalado. Ejecuta: pip install insightface",
        )

    test_id = str(int(time.time() * 1000))
    test_dir = svc.ensure_golden_dir(test_id)
    t0 = time.time()

    # --- Resolve source ---
    source_path: Optional[Path] = None
    if source_image and source_image.filename:
        source_path = test_dir / "source.jpg"
        content = await source_image.read()
        source_path.write_bytes(content)
    else:
        default = svc.find_default_source()
        if not default:
            raise HTTPException(
                status_code=422,
                detail=(
                    "No se encontró la imagen source. Coloca micara.jpg "
                    "(o .png/.jpeg/.webp) en el Escritorio, o sube una imagen source manualmente."
                ),
            )
        source_path = test_dir / "source.jpg"
        shutil.copy2(default, source_path)

    # --- Save target ---
    target_path = test_dir / "target.jpg"
    target_content = await target_image.read()
    target_path.write_bytes(target_content)

    # --- Run face swap ---
    try:
        result_img, n_src, n_tgt, warnings = swap_faces(
            source_path=source_path,
            target_path=target_path,
            model_path=svc.MODEL_PATH,
        )
    except ValueError as e:
        shutil.rmtree(test_dir, ignore_errors=True)
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        shutil.rmtree(test_dir, ignore_errors=True)
        raise HTTPException(
            status_code=500,
            detail=f"Error durante el face swap: {e}",
        )

    # --- Save result ---
    result_path = test_dir / "result.jpg"
    cv2.imwrite(str(result_path), result_img, [cv2.IMWRITE_JPEG_QUALITY, 95])

    elapsed_ms = int((time.time() - t0) * 1000)

    return {
        "success": True,
        "test_id": test_id,
        "result_url": f"/golden-test/result/{test_id}",
        "result_path": str(result_path),
        "source_path_used": str(source_path),
        "source_faces_detected": n_src,
        "target_faces_detected": n_tgt,
        "provider_used": ort.get_available_providers()[0],
        "processing_time_ms": elapsed_ms,
        "warnings": warnings,
    }
