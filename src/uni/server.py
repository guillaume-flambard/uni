"""
FastAPI HTTP Server - Enhanced YOLO Edition

REST API for UNI document processing with monitoring and CORS.
"""

import time
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, BackgroundTasks, Request, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from uni.engine import UniEngine
from uni.llm import LLMConfig
from uni.types import UniParseError, UniValidationError
from uni.observability import MetricsCollector, ExecutionMetrics, ExecutionHistory

# Initialize metrics
metrics_collector = MetricsCollector()
history = ExecutionHistory()

app = FastAPI(
    title="UNI API",
    description="Universal Neural Interface REST API - YOLO Edition",
    version="0.2.0-yolo",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request/Response Models
class UniDocumentRequest(BaseModel):
    """Request model for UNI document."""

    document: str
    api_key: Optional[str] = None
    validate_only: bool = False
    stream: bool = False


class UniDocumentResponse(BaseModel):
    """Response model for processed document."""

    success: bool
    document_id: Optional[str] = None
    result: Optional[Dict[str, Any]] = None
    constraints_report: Optional[List[Dict[str, str]]] = None
    confidence: Optional[str] = None
    error: Optional[str] = None
    metrics: Optional[Dict[str, Any]] = None
    processing_time_ms: Optional[float] = None


class ValidationResponse(BaseModel):
    """Response for validation endpoint."""

    valid: bool
    errors: List[str] = []
    warnings: List[str] = []
    processing_time_ms: Optional[float] = None


class BatchRequest(BaseModel):
    """Request for batch processing."""

    documents: List[str]
    api_key: Optional[str] = None


class BatchResponse(BaseModel):
    """Response for batch processing."""

    results: List[UniDocumentResponse]
    summary: Dict[str, int]
    total_processing_time_ms: Optional[float] = None


class MetricsResponse(BaseModel):
    """Response for metrics endpoint."""

    total_executions: int
    successful: int
    failed: int
    success_rate: float
    avg_latency_ms: float
    min_latency_ms: float
    max_latency_ms: float
    provider_breakdown: Dict[str, Dict[str, Any]]


# Exception handlers
@app.exception_handler(UniParseError)
async def parse_error_handler(request: Request, exc: UniParseError):
    return JSONResponse(
        status_code=400, content={"error": "Parse error", "detail": str(exc)}
    )


@app.exception_handler(UniValidationError)
async def validation_error_handler(request: Request, exc: UniValidationError):
    return JSONResponse(
        status_code=400, content={"error": "Validation error", "detail": str(exc)}
    )


# Endpoints
@app.get("/")
async def root():
    """API root."""
    return {
        "service": "UNI API",
        "version": "0.2.0-yolo",
        "status": "running",
        "endpoints": [
            "/validate",
            "/execute",
            "/batch",
            "/metrics",
            "/health",
            "/docs",
            "/ws/execute",
        ],
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "version": "0.2.0-yolo"}


@app.post("/validate", response_model=ValidationResponse)
async def validate_document(request: UniDocumentRequest):
    """Validate a UNI document."""
    start_time = time.time()
    engine = UniEngine()

    try:
        parsed = engine.parse_document(request.document)
        engine.validate_document(parsed)
        processing_time = (time.time() - start_time) * 1000

        return ValidationResponse(
            valid=True,
            errors=[],
            warnings=[],
            processing_time_ms=processing_time,
        )

    except (UniParseError, UniValidationError) as e:
        processing_time = (time.time() - start_time) * 1000
        return ValidationResponse(
            valid=False,
            errors=[str(e)],
            warnings=[],
            processing_time_ms=processing_time,
        )


@app.post("/execute", response_model=UniDocumentResponse)
async def execute_document(request: UniDocumentRequest):
    """Execute a UNI document."""
    start_time = time.time()
    api_key = request.api_key

    if not api_key:
        raise HTTPException(status_code=400, detail="API key required")

    llm_config = LLMConfig(api_key=api_key)
    engine = UniEngine(llm_config)

    try:
        parsed = engine.parse_document(request.document)
        engine.validate_document(parsed)

        if request.validate_only:
            processing_time = (time.time() - start_time) * 1000
            return UniDocumentResponse(
                success=True,
                document_id=parsed.meta.id,
                processing_time_ms=processing_time,
            )

        executed = engine.execute_document(parsed)
        processing_time = (time.time() - start_time) * 1000

        # Record metrics
        metrics = ExecutionMetrics(
            document_id=parsed.meta.id,
            start_time=start_time,
            end_time=time.time(),
            latency_ms=processing_time,
            constraints_total=len(executed.result.constraints_report)
            if executed.result
            else 0,
            constraints_passed=sum(
                1
                for r in (executed.result.constraints_report if executed.result else [])
                if r.status == "pass"
            ),
            success=True,
        )
        metrics_collector.record(metrics)

        return UniDocumentResponse(
            success=True,
            document_id=parsed.meta.id,
            result=executed.result.output if executed.result else None,
            constraints_report=[
                {
                    "id": r.id,
                    "status": r.status,
                    "evidence": r.evidence,
                }
                for r in (executed.result.constraints_report if executed.result else [])
            ],
            confidence=executed.result.confidence.value if executed.result else None,
            metrics={
                "constraints_total": len(executed.result.constraints_report)
                if executed.result
                else 0,
                "constraints_passed": sum(
                    1
                    for r in (
                        executed.result.constraints_report if executed.result else []
                    )
                    if r.status == "pass"
                ),
            },
            processing_time_ms=processing_time,
        )

    except Exception as e:
        processing_time = (time.time() - start_time) * 1000
        raise HTTPException(status_code=500, detail=f"Execution error: {str(e)}")


@app.post("/batch", response_model=BatchResponse)
async def batch_execute(request: BatchRequest):
    """Execute multiple documents in batch."""
    start_time = time.time()
    api_key = request.api_key

    if not api_key:
        raise HTTPException(status_code=400, detail="API key required")

    llm_config = LLMConfig(api_key=api_key)
    engine = UniEngine(llm_config)

    results = []
    success_count = 0
    error_count = 0

    for doc in request.documents:
        try:
            parsed = engine.parse_document(doc)
            engine.validate_document(parsed)
            executed = engine.execute_document(parsed)

            results.append(
                UniDocumentResponse(
                    success=True,
                    document_id=parsed.meta.id,
                    result=executed.result.output if executed.result else None,
                    confidence=executed.result.confidence.value
                    if executed.result
                    else None,
                )
            )
            success_count += 1

        except Exception as e:
            results.append(
                UniDocumentResponse(
                    success=False,
                    error=str(e),
                )
            )
            error_count += 1

    total_time = (time.time() - start_time) * 1000

    return BatchResponse(
        results=results,
        summary={
            "total": len(request.documents),
            "success": success_count,
            "error": error_count,
        },
        total_processing_time_ms=total_time,
    )


@app.get("/metrics", response_model=MetricsResponse)
async def get_metrics():
    """Get API metrics."""
    summary = metrics_collector.get_summary()
    provider_breakdown = metrics_collector.get_provider_breakdown()

    return MetricsResponse(
        total_executions=summary.get("total", 0),
        successful=summary.get("successful", 0),
        failed=summary.get("failed", 0),
        success_rate=summary.get("success_rate", 0.0),
        avg_latency_ms=summary.get("avg_latency_ms", 0.0),
        min_latency_ms=summary.get("min_latency_ms", 0.0),
        max_latency_ms=summary.get("max_latency_ms", 0.0),
        provider_breakdown=provider_breakdown,
    )


@app.get("/history")
async def get_history(limit: int = 10):
    """Get recent execution history."""
    recent = history.get_recent(limit)
    return {
        "executions": [
            {
                "id": rec.id,
                "timestamp": rec.timestamp,
                "document_id": rec.document_id,
                "success": rec.metrics.success,
                "latency_ms": rec.metrics.latency_ms,
            }
            for rec in recent
        ]
    }


class GenerateRequest(BaseModel):
    """Request for generating UNI document from prompt."""

    prompt: str
    api_key: Optional[str] = None
    execute: bool = False


class GenerateResponse(BaseModel):
    """Response for document generation."""

    success: bool
    prompt: str
    uni_document: Optional[str] = None
    execution_result: Optional[Dict[str, Any]] = None
    parse_error: Optional[str] = None
    validation_error: Optional[str] = None


@app.post("/generate", response_model=GenerateResponse)
async def generate_document(request: GenerateRequest):
    """Generate a UNI document from a simple prompt."""
    api_key = request.api_key

    if not api_key:
        raise HTTPException(status_code=400, detail="API key required")

    try:
        from uni.prompt_generator import AutoUNIExecutor
        from uni.llm import LLMConfig

        llm_config = LLMConfig(api_key=api_key)
        executor = AutoUNIExecutor(llm_config)

        result = executor.execute(request.prompt, execute=request.execute)

        return GenerateResponse(
            success=result["success"],
            prompt=result["user_prompt"],
            uni_document=result.get("uni_document"),
            execution_result=result.get("execution_result"),
            parse_error=result.get("parse_error"),
            validation_error=result.get("validation_error"),
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Generation error: {str(e)}")


# WebSocket endpoint for streaming
@app.websocket("/ws/execute")
async def websocket_execute(websocket: WebSocket):
    """WebSocket endpoint for streaming execution."""
    await websocket.accept()

    try:
        # Receive document
        data = await websocket.receive_json()
        document = data.get("document")
        api_key = data.get("api_key")

        if not api_key:
            await websocket.send_json({"error": "API key required"})
            await websocket.close()
            return

        # Send progress updates
        await websocket.send_json({"status": "parsing"})

        llm_config = LLMConfig(api_key=api_key)
        engine = UniEngine(llm_config)

        parsed = engine.parse_document(document)
        await websocket.send_json({"status": "validating"})

        engine.validate_document(parsed)
        await websocket.send_json({"status": "executing"})

        executed = engine.execute_document(parsed)

        await websocket.send_json(
            {
                "status": "complete",
                "result": executed.result.output if executed.result else None,
                "constraints_report": [
                    {
                        "id": r.id,
                        "status": r.status,
                        "evidence": r.evidence,
                    }
                    for r in (
                        executed.result.constraints_report if executed.result else []
                    )
                ],
            }
        )

        await websocket.close()

    except Exception as e:
        await websocket.send_json({"error": str(e)})
        await websocket.close()
