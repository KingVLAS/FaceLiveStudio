"""FaceLive Studio Local - Backend FastAPI"""
import os
import sys
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from loguru import logger

load_dotenv(Path(__file__).parent.parent / ".env")

# Registrar DLLs de NVIDIA (cuda, cublas, cudnn) al PATH del proceso
# Debe hacerse ANTES de cualquier import de onnxruntime/insightface
def _setup_nvidia_dlls():
    venv_site = os.path.join(sys.prefix, "Lib", "site-packages")
    nvidia_dir = os.path.join(venv_site, "nvidia")
    if not os.path.isdir(nvidia_dir):
        return
    dirs = []
    for pkg in os.listdir(nvidia_dir):
        if pkg.startswith("_"):
            continue
        bin_dir = os.path.join(nvidia_dir, pkg, "bin")
        if os.path.isdir(bin_dir):
            dirs.append(bin_dir)
    if dirs:
        os.environ["PATH"] = os.pathsep.join(dirs) + os.pathsep + os.environ.get("PATH", "")

_setup_nvidia_dlls()

CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
LOCAL_MODE = os.getenv("LOCAL_MODE", "true").lower() == "true"
FIREBASE_KEY_PATH = Path(os.getenv("FIREBASE_SERVICE_ACCOUNT_PATH", "../firebase/serviceAccountKey.json"))

# ── Firebase (opcional) ───────────────────────────────────────────────────────
firebase_app = None

def _try_init_firebase():
    key = FIREBASE_KEY_PATH if FIREBASE_KEY_PATH.is_absolute() else \
          (Path(__file__).parent.parent / FIREBASE_KEY_PATH)
    if not key.exists():
        logger.warning(f"Firebase key not found at {key} — running in local mode")
        return None
    try:
        import firebase_admin
        from firebase_admin import credentials
        cred = credentials.Certificate(str(key))
        app = firebase_admin.initialize_app(cred)
        logger.info("Firebase initialized successfully")
        return app
    except Exception as exc:
        logger.warning(f"Firebase init failed ({exc}) — running in local mode")
        return None


if not LOCAL_MODE:
    firebase_app = _try_init_firebase()

FIREBASE_ENABLED = firebase_app is not None

# ── FastAPI app ───────────────────────────────────────────────────────────────
app = FastAPI(
    title="FaceLive Studio Local",
    description="Backend API para procesamiento de video con IA",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────────────────────
from .routes.golden_test import router as golden_test_router
from .routes.live_swap import router as live_swap_router
app.include_router(golden_test_router)
app.include_router(live_swap_router)


@app.get("/")
def root():
    return {
        "status": "ok",
        "app": "FaceLive Studio Local",
        "version": "1.0.0",
        "mode": "local" if not FIREBASE_ENABLED else "firebase",
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "firebase": FIREBASE_ENABLED,
        "local_mode": LOCAL_MODE or not FIREBASE_ENABLED,
    }
