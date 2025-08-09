from typing import Optional
from fastapi import Header, Response, Request, FastAPI,HTTPException
from fastapi.responses import JSONResponse
from pydantic_settings import BaseSettings
from app.common.core import get_estimated_wait_time_logic
from app.common.config import get_settings

app = FastAPI(
    title="Microservice recherchePoint",
    description="Ce service permet de récupérer le temp d'attente estimé pour un file spécifique via une API PureCloud.",
    docs_url="/bus-ws-getEstimatedWaitTimeFlow/docs",
    redoc_url="/bus-ws-getEstimatedWaitTimeFlow/redoc",
    openapi_url="/bus-ws-getEstimatedWaitTimeFlow/openapi.json",
    version="2.0"
)
settings = get_settings()

print(f"lavaleur: {settings}")

@app.get("/getEstimatedWaitTime/{queueid}")
async def get_estimated_wait_time(queueid: str, x_correlation_id: Optional[str] = Header(None),
                                  x_code_parcours: Optional[str] = Header(default=None, alias='ApplicationCodeParcours')):
    try:
        estimated_wait_time = get_estimated_wait_time_logic(queueid, x_correlation_id, x_code_parcours)
        return estimated_wait_time
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/", responses={200: {}})
async def health():
    return JSONResponse(content={})
