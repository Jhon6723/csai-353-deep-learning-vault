"""API v1 — /analyze endpoint.

Accepts an Albion Online in-game screenshot and an optional question,
runs guardrails on the question, then calls GPT-4o vision for analysis.

Supported image formats: JPEG, PNG, WEBP, GIF (static).
Maximum file size: 5 MB.
"""

from fastapi import APIRouter, Form, HTTPException, UploadFile

from app.guardrails.engine import check_guardrails
from app.core.services.vision_service import analyze_image
from app.core.domain.models import VisionResponse

router = APIRouter(prefix="/analyze", tags=["Vision"])

_MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB
_ALLOWED_MEDIA_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}


@router.post("", response_model=VisionResponse)  # type: ignore[misc]
async def analyze_screenshot(
    file: UploadFile,
    question: str | None = Form(default=None),
    session_id: str | None = Form(default=None),
) -> VisionResponse:
    """Analyze an Albion Online screenshot with GPT-4o vision.

    - **file**: image file (JPEG, PNG, WEBP or GIF, max 5 MB).
    - **question**: optional question about the screenshot.
    - **session_id**: optional session ID to continue an existing conversation.

    Returns a VisionResponse with the analysis and the session_id to use
    in subsequent requests.
    """
    question = question.strip() or None if question is not None else None
    session_id = session_id.strip() or None if session_id is not None else None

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

    if question and question.strip():
        guardrails_result = await check_guardrails(question.strip())
        if not guardrails_result.allowed:
            raise HTTPException(
                status_code=422,
                detail=guardrails_result.refusal_message
                or "Query rejected by domain guardrails.",
            )

    return await analyze_image(
        image_bytes=image_bytes,
        media_type=file.content_type,
        question=question,
        session_id=session_id,
    )
