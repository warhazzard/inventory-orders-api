from fastapi import FastAPI
from scalar_fastapi import get_scalar_api_reference

app = FastAPI(title="Inventory and Order Management API")


@app.get("/api/v1/health/live")
async def health_check():
    return {"status": "ok"}


@app.get("/api/v1/scalar", include_in_schema=False)
async def get_scalar_docs():
    return get_scalar_api_reference(
        openapi_url=app.openapi_url, title="Inventory and Order Management API"
    )
