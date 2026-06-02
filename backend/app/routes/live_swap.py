"""Live face swap API routes."""
import shutil
import tempfile
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, HTTPException, Query
from fastapi.responses import StreamingResponse, JSONResponse

from ..services import live_swap_service as svc
from ..services.golden_test_service import find_default_source

router = APIRouter(prefix="/live-swap", tags=["live-swap"])


@router.get("/status")
def get_status():
    return svc.get_status()


@router.post("/start")
def start(cam_index: int = Query(default=1, ge=0, le=9)):
    # Si no hay source cargada, intentar micara automáticamente
    status = svc.get_status()
    if not status["source_loaded"]:
        src = find_default_source()
        if src:
            svc.load_source_face(src)

    result = svc.start(cam_index=cam_index)
    if not result["ok"]:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.post("/stop")
def stop():
    return svc.stop()


@router.post("/source")
async def upload_source(source_image: UploadFile = File(...)):
    """Upload a source face image to use for face swap."""
    suffix = Path(source_image.filename or "src.jpg").suffix or ".jpg"
    tmp = Path(tempfile.mktemp(suffix=suffix))
    try:
        content = await source_image.read()
        tmp.write_bytes(content)
        result = svc.load_source_face(tmp)
        if not result["ok"]:
            raise HTTPException(status_code=422, detail=result["error"])
        return result
    finally:
        tmp.unlink(missing_ok=True)


@router.post("/source/default")
def use_default_source():
    """Load the default source face from Desktop (micara.*)."""
    src = find_default_source()
    if not src:
        raise HTTPException(
            status_code=404,
            detail="No se encontró micara.jpg (o .png/.jpeg/.webp) en el Escritorio.",
        )
    result = svc.load_source_face(src)
    if not result["ok"]:
        raise HTTPException(status_code=422, detail=result["error"])
    return {**result, "source_path": str(src)}


@router.get("/stream")
def mjpeg_stream():
    """MJPEG stream for browser preview."""
    def generate():
        import time
        while True:
            frame = svc.get_latest_frame()
            if frame:
                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n\r\n" + frame + b"\r\n"
                )
            else:
                time.sleep(0.05)

    return StreamingResponse(
        generate(),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )
