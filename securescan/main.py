import json
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .demo import sample
from .triage import normalize, MAX_BYTES

ROOT = Path(__file__).resolve().parents[1]
app = FastAPI(title="SecureScanGo API", version="1.0.0", description="Defensive normalization and triage of SAST alert metadata.")
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(ROOT / "static" / "index.html")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/demo")
def demo():
    return normalize(sample())


@app.post("/api/import")
async def ingest(request: Request):
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > MAX_BYTES:
            raise HTTPException(status_code=413, detail="Arquivo maior que 2 MB.")
        body.extend(chunk)
    try:
        payload = json.loads(body)
        return normalize(payload)
    except (json.JSONDecodeError, UnicodeDecodeError, RecursionError):
        raise HTTPException(status_code=400, detail="JSON inválido.") from None
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
