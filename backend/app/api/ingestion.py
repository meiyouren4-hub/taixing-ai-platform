"""Ingestion API endpoint."""
import logging, io, json
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from ingestion.pipeline import run_pipeline
from app.schemas.models import IngestionRequest, IngestionResponse
logger = logging.getLogger(__name__)
router = APIRouter(prefix="/ingestion", tags=["ingestion"])


@router.post("/upload")
async def upload_file(file: UploadFile = File(...), save_to_db: bool = Form(True), save_to_graph: bool = Form(True)):
    """Upload a TXT, CSV, or JSON file and run the ingestion pipeline."""
    if file.filename is None:
        raise HTTPException(400, "No filename provided")
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in ("txt", "csv", "json"):
        raise HTTPException(400, f"Unsupported file type: .{ext}. Use .txt, .csv, or .json")
    content_bytes = await file.read()
    content = content_bytes.decode("utf-8")
    if ext == "txt":
        result = run_pipeline(source_lines=iter(content.splitlines()), save_to_db=save_to_db, save_to_graph=save_to_graph)
    elif ext == "csv":
        from ingestion.parser.csv_parser import parse_csv_stream
        parsed = parse_csv_stream(io.StringIO(content))
        result = run_pipeline(data=parsed, save_to_db=save_to_db, save_to_graph=save_to_graph)
    else:
        data = json.loads(content)
        result = run_pipeline(data=data, save_to_db=save_to_db, save_to_graph=save_to_graph)
    if result["status"] == "error":
        raise HTTPException(500, detail=f"Ingestion errors: {result["errors"]}")
    return {"status": result["status"], "steps": result["steps"], "total_entities": result.get("total_entities", {})}


@router.post("/json")
async def ingest_json(body: IngestionRequest):
    """Ingest JSON data directly."""
    result = run_pipeline(data=body.data, save_to_db=body.save_to_db, save_to_graph=body.save_to_graph)
    if result["status"] == "error":
        raise HTTPException(500, detail=f"Ingestion errors: {result["errors"]}")
    return {"status": result["status"], "steps": result["steps"], "total_entities": result.get("total_entities", {})}


@router.get("/formats")
async def supported_formats():
    """List supported input formats."""
    return {"formats": [
        {"type": "txt", "description": "Structured text with [Character], [Faction], [Event], [Relation], [Location], [Lore] sections"},
        {"type": "csv", "description": "CSV with type column identifying entity type"},
        {"type": "json", "description": "JSON object with entity type keys"},
    ]}
