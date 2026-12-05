from fastapi import APIRouter

from backend.app.schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> HealthResponse:
    """Liveness check, used to confirm the Vercel deploy works."""
    return HealthResponse(status="ok")
