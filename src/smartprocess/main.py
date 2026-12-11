from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from smartprocess.db import get_session

app = FastAPI(title="SmartProcess AI", version="0.1.0")


@app.get("/health")
def health(session: Session = Depends(get_session)) -> dict[str, str]:
    session.execute(text("SELECT 1"))
    return {"status": "ok"}
