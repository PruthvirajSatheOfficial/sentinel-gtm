import csv
import hashlib
import hmac
import io
from fastapi import APIRouter, BackgroundTasks, Depends, File, Header, HTTPException, Request, UploadFile
from pydantic import ValidationError
from sqlalchemy.orm import Session
from app.core import config
from app.core.security import require_api_key
from app.db.database import get_db
from app.schemas.signal_schemas import IngestResult, SignalBatch, SignalIn
from app.services.ingestion import ingest_signals

router = APIRouter(prefix="/ingest", tags=["Ingestion"])
protected = [Depends(require_api_key)]
MAX_CSV_BYTES = 1_000_000
MAX_CSV_ROWS = 500
MAX_WEBHOOK_BYTES = 100_000

@router.post("/event", response_model=IngestResult, dependencies=protected)
def ingest_event(event: SignalIn, tasks: BackgroundTasks, db: Session = Depends(get_db)):
    return ingest_signals(db, [event], "api", tasks)


@router.post("/batch", response_model=IngestResult, dependencies=protected)
def ingest_batch(batch: SignalBatch, tasks: BackgroundTasks, db: Session = Depends(get_db)):
    return ingest_signals(db, batch.events, "batch", tasks)


@router.post("/csv", response_model=IngestResult, dependencies=protected)
def ingest_csv(tasks: BackgroundTasks, file: UploadFile = File(...), db: Session = Depends(get_db)):
    content = file.file.read(MAX_CSV_BYTES + 1)
    if len(content) > MAX_CSV_BYTES:
        raise HTTPException(status_code=413, detail="CSV file is too large")
    try:
        rows = list(csv.DictReader(io.StringIO(content.decode("utf-8-sig"))))
    except (UnicodeDecodeError, csv.Error):
        raise HTTPException(status_code=400, detail="File must be a valid UTF-8 CSV")

    if len(rows) > MAX_CSV_ROWS:
         raise HTTPException(
        status_code=413,
        detail="CSV exceeds maximum row limit"
    )

    events, errors = [], []
    for number, row in enumerate(rows, start=2):
        try:
            events.append(
                SignalIn.model_validate(
                    {key: value for key, value in row.items() if key and value}
                    )
                )
        except ValidationError as error:
            errors.append(f"Row {number}: {error.errors()[0]['loc']} {error.errors()[0]['msg']}")

    result = ingest_signals(db, events, "csv", tasks)
    result.errors = errors
    return result


@router.post("/webhook/{source}", response_model=IngestResult)
async def ingest_webhook(
    source: str,
    request: Request,
    tasks: BackgroundTasks,
    x_signature_sha256: str = Header(""),
    db: Session = Depends(get_db),
):
    buffer = bytearray()

    async for chunk in request.stream():
        if len(buffer) + len(chunk) > MAX_WEBHOOK_BYTES:
            raise HTTPException(
              status_code=413,
                detail="Webhook payload is too large"
                )
        buffer.extend(chunk)

    body = bytes(buffer)
    secret = config.INBOUND_WEBHOOK_SECRET
    expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    if not secret or not hmac.compare_digest(expected.encode(), x_signature_sha256.encode()):
        raise HTTPException(status_code=401, detail="Invalid signature")
    try:
        event = SignalIn.model_validate_json(body)
    except ValidationError:
        raise HTTPException(status_code=422, detail="Invalid event payload")
    return ingest_signals(db, [event], f"webhook:{source}", tasks)