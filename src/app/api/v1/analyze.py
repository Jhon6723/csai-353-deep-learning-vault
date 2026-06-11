"""API v1 — /analyze and /analyze/build endpoints.

Two vision endpoints backed by different pipelines:
  - POST /analyze       — GPT-4o-mini pure vision, general screenshot analysis.
  - POST /analyze/build — GPT-4o Multimodal RAG, identifies items and fetches
                          live market prices before generating a build evaluation.

Supported image formats: JPEG, PNG, WEBP, GIF (static).
Maximum file size: 5 MB.
"""

from fastapi import APIRouter, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

from app.guardrails.engine import check_guardrails
from app.core.services.vision_service import analyze_image, stream_analyze_image
from app.core.services.build_analysis_service import analyze_build, stream_analyze_build
from app.core.domain.models import VisionResponse

router = APIRouter(prefix="/analyze", tags=["Vision"])

_MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB
_ALLOWED_MEDIA_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}


async def _validate_upload(
    file: UploadFile,
    question: str | None,
) -> tuple[bytes, str | None]:
    """Shared validation for image uploads: type, size, and guardrails check.

    Returns the raw image bytes and the sanitised question (or None).
    """
    if file.content_type not in _ALLOWED_MEDIA_TYPES:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported image type '{file.content_type}'. "
            f"Allowed: {', '.join(sorted(_ALLOWED_MEDIA_TYPES))}.",
        )

    image_bytes = await file.read()
    if len(image_bytes) > _MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Image exceeds the 5 MB size limit.",
        )

    clean_question = question.strip() or None if question is not None else None
    if clean_question:
        guardrails_result = await check_guardrails(clean_question)
        if not guardrails_result.allowed:
            raise HTTPException(
                status_code=422,
                detail=guardrails_result.refusal_message
                or "Query rejected by domain guardrails.",
            )

    return image_bytes, clean_question


@router.post("", response_model=VisionResponse)  # type: ignore[misc]
async def analyze_screenshot(
    file: UploadFile,
    question: str | None = Form(default=None),
    session_id: str | None = Form(default=None),
    temperature: float | None = Form(default=None, ge=0.0, le=1.0),
    system_prompt: str | None = Form(default=None, max_length=4000),
) -> VisionResponse:
    """Analyze an Albion Online screenshot with GPT-4o-mini vision (pure).

    - **file**: image file (JPEG, PNG, WEBP or GIF, max 5 MB).
    - **question**: optional question about the screenshot.
    - **session_id**: optional session ID to continue an existing conversation.
    - **temperature**: optional LLM temperature override (0.0–2.0).
    - **system_prompt**: optional additional system prompt instructions.

    Returns a VisionResponse with the analysis and the session_id to use
    in subsequent requests.
    """
    session_id = session_id.strip() or None if session_id is not None else None
    image_bytes, clean_question = await _validate_upload(file, question)
    media_type = file.content_type
    assert media_type is not None  # validated in _validate_upload

    return await analyze_image(
        image_bytes=image_bytes,
        media_type=media_type,
        question=clean_question,
        session_id=session_id,
        temperature=temperature,
        system_prompt=system_prompt,
    )


@router.post("/build", response_model=VisionResponse)  # type: ignore[misc]
async def analyze_build_screenshot(
    file: UploadFile,
    question: str | None = Form(default=None),
    session_id: str | None = Form(default=None),
    temperature: float | None = Form(default=None, ge=0.0, le=1.0),
    system_prompt: str | None = Form(default=None, max_length=4000),
) -> VisionResponse:
    """Analyze an Albion Online build screenshot with Multimodal RAG.

    Two-step pipeline:
    1. GPT-4o identifies visible equipment items from the image.
    2. Live market prices and wiki context are fetched for the detected items,
       then GPT-4o generates an enriched build evaluation.

    - **file**: build screenshot (JPEG, PNG, WEBP or GIF, max 5 MB).
    - **question**: optional question about the build (e.g. cost-efficiency, PvP viability).
    - **session_id**: optional session ID to continue an existing conversation.
    - **temperature**: optional LLM temperature override (0.0–2.0).
    - **system_prompt**: optional additional system prompt instructions for the analysis step.

    Returns a VisionResponse with the analysis, wiki sources, and session_id.
    """
    session_id = session_id.strip() or None if session_id is not None else None
    image_bytes, clean_question = await _validate_upload(file, question)
    media_type = file.content_type
    assert media_type is not None  # validated in _validate_upload

    return await analyze_build(
        image_bytes=image_bytes,
        media_type=media_type,
        question=clean_question,
        session_id=session_id,
        temperature=temperature,
        system_prompt=system_prompt,
    )


@router.post("/stream")  # type: ignore[misc]
async def analyze_screenshot_stream(
    file: UploadFile,
    question: str | None = Form(default=None),
    session_id: str | None = Form(default=None),
    temperature: float | None = Form(default=None, ge=0.0, le=1.0),
    system_prompt: str | None = Form(default=None, max_length=4000),
) -> StreamingResponse:
    """Stream an Albion Online screenshot analysis as SSE events.

    Same as POST /analyze but streams the response token by token.
    """
    session_id = session_id.strip() or None if session_id is not None else None
    image_bytes, clean_question = await _validate_upload(file, question)
    media_type = file.content_type
    assert media_type is not None  # validated in _validate_upload

    return StreamingResponse(
        stream_analyze_image(
            image_bytes=image_bytes,
            media_type=media_type,
            question=clean_question,
            session_id=session_id,
            temperature=temperature,
            system_prompt=system_prompt,
        ),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/build/stream")  # type: ignore[misc]
async def analyze_build_screenshot_stream(
    file: UploadFile,
    question: str | None = Form(default=None),
    session_id: str | None = Form(default=None),
    temperature: float | None = Form(default=None, ge=0.0, le=1.0),
    system_prompt: str | None = Form(default=None, max_length=4000),
) -> StreamingResponse:
    """Stream a build analysis as SSE events.

    Same as POST /analyze/build but streams the final analysis token by token.
    Steps 1–2 (extraction + enrichment) complete before streaming begins.
    """
    session_id = session_id.strip() or None if session_id is not None else None
    image_bytes, clean_question = await _validate_upload(file, question)
    media_type = file.content_type
    assert media_type is not None  # validated in _validate_upload

    return StreamingResponse(
        stream_analyze_build(
            image_bytes=image_bytes,
            media_type=media_type,
            question=clean_question,
            session_id=session_id,
            temperature=temperature,
            system_prompt=system_prompt,
        ),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
