# FaceLive Studio Local

Aplicación de cámara virtual con efectos de IA, landmarks faciales y streaming.
Funciona completamente en local sobre Windows 10/11.

---

## Instalación desde computador limpio

> Sigue estos pasos si acabas de instalar Windows, VS Code y Claude Code
> y no tienes Python, Node, Git, FFmpeg ni OBS instalados.

### Requisitos mínimos

| Componente | Mínimo | Recomendado |
|---|---|---|
| Windows | 10 64-bit | 11 64-bit |
| RAM | 8 GB | 16 GB |
| Almacenamiento | 10 GB libres | 20 GB libres |
| GPU | Cualquiera (CPU mode) | NVIDIA GTX 1060+ |
| Cámara | USB o integrada | 1080p |

---

### Paso 1 — Instalar VS Code

Descarga desde [https://code.visualstudio.com](https://code.visualstudio.com) e instala normalmente.

---

### Paso 2 — Instalar Claude Code

Sigue las instrucciones en [https://claude.ai/code](https://claude.ai/code).

---

### Paso 3 — Abrir PowerShell como administrador

1. Presiona `Win + X`
2. Selecciona **Windows PowerShell (Administrador)** o **Terminal (Administrador)**

---

### Paso 4 — Ir a la carpeta del proyecto

```powershell
cd C:\Users\TuUsuario\Documents\FaceLiveStudio
```

Reemplaza `TuUsuario` con tu nombre de usuario de Windows.

---

### Paso 5 — Ejecutar el instalador principal

```powershell
powershell -ExecutionPolicy Bypass -File installer\install_windows.ps1
```

Este comando instalará automáticamente:
- Git
- Python 3.11
- Node.js LTS
- FFmpeg
- OBS Studio
- Visual C++ Redistributable
- Visual Studio Build Tools 2022
- Entorno virtual Python (`backend/.venv`)
- Todas las dependencias Python (`requirements.txt`)
- Todas las dependencias frontend (`npm install`)
- Carpetas locales (`local_data/`)
- Archivos `.env` desde `.env.example`

> **El proceso puede tardar entre 15 y 40 minutos** según tu conexión a internet.
> Si Windows pide permisos UAC durante la instalación, acepta.

---

### Paso 6 — Reiniciar la terminal si es necesario

Si después de la instalación Python o Node no se reconocen como comandos:

1. Cierra PowerShell
2. Ábrelo de nuevo
3. Verifica con:
   ```powershell
   python --version
   node --version
   ```

---

### Paso 7 — Verificar el sistema

```powershell
python installer\check_system.py
```

Deberías ver `[OK]` en los componentes críticos (Python, pip, Node, npm, ONNX Runtime).

---

### Paso 8 — Colocar las credenciales Firebase

Si usas Firebase, coloca tu archivo de credenciales en:

```
firebase\serviceAccountKey.json
```

> Si no tienes Firebase, la aplicación funcionará en **modo local** con una advertencia.
> Para obtener el archivo: Firebase Console → Configuración del proyecto →
> Cuentas de servicio → Generar nueva clave privada.

---

### Paso 9 — Configurar OBS Virtual Camera

1. Abre **OBS Studio** (instalado automáticamente)
2. Ve a **Tools → Virtual Camera**
3. Haz clic en **Start Virtual Camera**
4. Cierra OBS (la cámara queda registrada en el sistema)

Solo necesitas hacer esto una vez. Después FaceLive Studio controlará la cámara virtual directamente.

---

### Paso 10 — Iniciar la aplicación

Haz doble clic en:

```
START_APP.bat
```

O desde PowerShell:

```powershell
.\START_APP.bat
```

Esto abrirá:
- Una ventana con el **backend FastAPI** (puerto 8000)
- Una ventana con el **frontend Vite/React** (puerto 5173)
- El navegador en `http://localhost:5173`

---

### Paso 11 — Usar en Chrome / Google Meet / Zoom

1. Abre Chrome (o cualquier navegador/app)
2. Ve a la configuración de cámara
3. Selecciona **"OBS Virtual Camera"**

La cámara virtual mostrará el video procesado por FaceLive Studio.

---

## Scripts disponibles

| Script | Descripción |
|---|---|
| `installer\install_windows.ps1` | Instalador completo (todo en uno) |
| `installer\install_base_software.ps1` | Solo instala software con winget |
| `installer\setup_python_env.ps1` | Solo crea venv e instala dependencias Python |
| `installer\setup_frontend.ps1` | Solo ejecuta npm install |
| `installer\check_system.py` | Diagnóstico completo del sistema |
| `installer\check_virtual_camera.py` | Verifica OBS Virtual Camera |
| `installer\check_gpu.py` | Verifica GPU / NVIDIA / CUDA / ONNX |
| `START_APP.bat` | Inicia backend + frontend + abre navegador |

---

## Solución de problemas frecuentes

### winget no está disponible

```
winget : El término 'winget' no se reconoce...
```

**Solución:**
1. Abre Microsoft Store
2. Busca "App Installer"
3. Instala o actualiza
4. Reinicia PowerShell

---

### Python no se reconoce después de instalarlo

**Solución:** Cierra y abre la terminal de nuevo. Si persiste:
1. Busca "Editar las variables de entorno del sistema"
2. En PATH del usuario agrega: `C:\Users\TuUsuario\AppData\Local\Programs\Python\Python311`
3. Reinicia la terminal

---

### npm install falla

```
npm WARN ...
npm ERR! code ENOENT
```

**Solución:**
```powershell
cd frontend
npm cache clean --force
npm install
```

---

### pyvirtualcam no puede abrir la cámara virtual

```
RuntimeError: obs-virtualcam: no backend found
```

**Solución:**
1. Abre OBS Studio
2. Tools → Virtual Camera → Start Virtual Camera
3. Cierra OBS
4. Ejecuta de nuevo la aplicación

---

### ONNX Runtime GPU falla (no crítico)

```
CUDA error / provider not found
```

**Solución:** No es crítico. La aplicación usa automáticamente CPU.
Para habilitar GPU:
```powershell
backend\.venv\Scripts\activate
pip uninstall onnxruntime -y
pip install onnxruntime-gpu
```
Requiere NVIDIA GPU con drivers actualizados.

---

### Firebase no configurado (no crítico)

```
[WARN] Firebase no configurado — modo local activado
```

**No es un error.** La aplicación funciona en modo local sin Firebase.
Para habilitar Firebase coloca `firebase\serviceAccountKey.json`.

---

### Build Tools de Visual Studio necesarios

Si al instalar librerías Python aparece:
```
error: Microsoft Visual C++ 14.0 or greater is required
```

**Solución:**
1. Abre **Visual Studio Installer**
2. Modifica **Build Tools 2022**
3. Instala: **Desktop development with C++**
4. Reinicia la terminal
5. Vuelve a ejecutar `pip install -r backend/requirements.txt`

---

## Estructura del proyecto

```
FaceLiveStudio/
├── installer/
│   ├── install_windows.ps1        # Instalador completo
│   ├── install_base_software.ps1  # Solo software base
│   ├── setup_python_env.ps1       # Solo entorno Python
│   ├── setup_frontend.ps1         # Solo frontend npm
│   ├── check_system.py            # Diagnóstico completo
│   ├── check_virtual_camera.py    # Verifica cámara virtual
│   └── check_gpu.py               # Verifica GPU/CUDA
├── backend/
│   ├── app/
│   │   └── main.py                # FastAPI app principal
│   ├── .venv/                     # Entorno virtual Python (generado)
│   ├── .env                       # Configuración (generado)
│   ├── .env.example               # Plantilla de configuración
│   └── requirements.txt           # Dependencias Python
├── frontend/
│   ├── src/                       # Código React/TypeScript
│   ├── node_modules/              # Dependencias npm (generado)
│   ├── .env                       # Configuración (generado)
│   ├── .env.example               # Plantilla de configuración
│   └── package.json               # Dependencias npm
├── firebase/
│   └── serviceAccountKey.json     # Credenciales Firebase (tuyo)
├── local_data/                    # Datos locales (generado)
│   ├── projects/
│   ├── models/
│   ├── temp/
│   └── logs/
├── START_APP.bat                  # Iniciar la aplicación
└── README.md                      # Este archivo
```

---

## Rendimiento esperado

| Configuración | FPS estimado | Uso CPU |
|---|---|---|
| CPU Intel/AMD (sin GPU) | 15-25 fps | Alto |
| NVIDIA GTX 1060+ sin CUDA | 15-25 fps | Medio |
| NVIDIA GTX 1060+ con CUDA | 30+ fps | Bajo |
| NVIDIA RTX 3060+ con CUDA | 60+ fps | Muy bajo |

Para mejor rendimiento:
1. Instala drivers NVIDIA actualizados desde [nvidia.com/drivers](https://www.nvidia.com/drivers)
2. Activa `onnxruntime-gpu`: `pip install onnxruntime-gpu`
3. Cambia `ONNX_PROVIDER=cuda` en `backend/.env`

---

## Licencia

Uso privado / desarrollo personal.
