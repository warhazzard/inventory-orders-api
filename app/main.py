import asyncio
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, status
from fastapi.responses import JSONResponse
from scalar_fastapi import get_scalar_api_reference
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.session import create_engine, create_session_factory, get_db_session


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    settings = get_settings()
    engine = create_engine(settings.database_url.get_secret_value())
    app.state.engine = engine
    app.state.session_factory = create_session_factory(engine)
    try:
        yield
    finally:
        await engine.dispose()


app = FastAPI(
    title="Inventory and Order Management API",
    lifespan=lifespan,
)


@app.get("/api/v1/health/live")
async def health_check():
    return {"status": "ok"}


@app.get("/api/v1/health/ready")
async def health_ready(session: AsyncSession = Depends(get_db_session)):
    try:
        await asyncio.wait_for(session.execute(text("SELECT 1")), timeout=2.0)
        return {"status": "ready"}
    except Exception:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"code": "database_unavailable", "detail": "Database is not ready"},
        )


@app.get("/api/v1/scalar", include_in_schema=False)
async def get_scalar_docs():
    return get_scalar_api_reference(
        openapi_url=app.openapi_url, title="Inventory and Order Management API"
    )
