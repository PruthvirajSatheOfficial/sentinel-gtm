from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.db.database import Base, engine
from app.routers import accounts, buying_intents, ingestion, insights, outreach_briefs
from app.services.llm import LLMError


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="SentinelGTM API", version="1.0", lifespan=lifespan)

app.include_router(accounts.router)
app.include_router(buying_intents.router)
app.include_router(outreach_briefs.router)
app.include_router(ingestion.router)
app.include_router(insights.router)


@app.exception_handler(LLMError)
def handle_llm_error(request: Request, error: LLMError):
    return JSONResponse(status_code=502, content={"detail": str(error)})


@app.get("/", tags=["Health"])
def root():
    return {"status": "SentinelGTM Engine Online"}