from fastapi import FastAPI

from app.api.routes.documents import router as documents_router
from app.core.config import get_settings
from app.core.database import Base, engine

settings = get_settings()
Base.metadata.create_all(bind=engine)

app = FastAPI(title=settings.app_name)
app.include_router(documents_router)


@app.get("/", tags=["health"])
def read_root():
    return {"status": "ok", "app": settings.app_name}
