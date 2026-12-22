from fastapi import FastAPI, Request, Depends
from fastapi.responses import JSONResponse
from app.routers import accounts, buying_intents, ingestion, insights, outreach_briefs
from app.services.llm import LLMError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from app.db.database import engine
from app.core.security import require_api_key


app = FastAPI(title="SentinelGTM API", version="1.0")

app.include_router(accounts.router, dependencies=[Depends(require_api_key)])
app.include_router(buying_intents.router, dependencies=[Depends(require_api_key)])
app.include_router(outreach_briefs.router, dependencies=[Depends(require_api_key)])
app.include_router(insights.router, dependencies=[Depends(require_api_key)])
app.include_router(ingestion.router)


@app.exception_handler(LLMError)
def handle_llm_error(request: Request, error: LLMError):
    return JSONResponse(status_code=502, content={"detail": str(error)})


@app.get("/", tags=["Health"])
def root():
    return {"status": "SentinelGTM Engine Online"}

@app.get("/healthz", tags=["Health"])
def health():
    return {"status": "healthy"}


@app.get("/ready", tags=["Health"])
def readiness():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {"status": "ready"}

    except SQLAlchemyError:
        return JSONResponse(
            status_code=503,
            content={"status": "database unavailable"},
        )