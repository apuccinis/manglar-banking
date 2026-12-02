from fastapi import APIRouter

router = APIRouter(tags=["Sistema"])


@router.get("/health", summary="Chequeo de vida del servicio")
def health() -> dict[str, str]:
    return {"estado": "ok", "servicio": "Manglar"}
