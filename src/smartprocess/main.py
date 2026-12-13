from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from smartprocess.config import get_settings
from smartprocess.db import get_session

from smartprocess.knowledge_routes import router as knowledge_router
from smartprocess.routes import router as inquiry_router

app = FastAPI(title="SmartProcess AI", version="0.1.0")
app.include_router(inquiry_router)
app.include_router(knowledge_router)


@app.exception_handler(OperationalError)
async def database_unavailable(request: Request, error: OperationalError) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": "Die Datenbank ist vorübergehend nicht erreichbar."})


@app.get("/health")
def health(session: Session = Depends(get_session)) -> dict[str, str]:
    session.execute(text("SELECT 1"))
    return {"status": "ok"}


@app.get("/runtime")
def runtime() -> dict[str, str | None]:
    settings = get_settings()
    return {"provider": settings.provider, "model": settings.ollama_model if settings.provider == "ollama" else None}
