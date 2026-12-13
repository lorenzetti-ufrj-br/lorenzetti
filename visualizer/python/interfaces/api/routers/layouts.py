"""Layout persistence endpoints."""

from fastapi import APIRouter, Request

from visualizer.domain.drawing import DrawingConfig

router = APIRouter()


@router.post("/layouts/{name}")
def save_layout(name: str, config: DrawingConfig, request: Request):
    path = request.app.state.drawing_service.save_layout(name, config)
    return {"saved": True, "path": str(path)}


@router.get("/layouts/{name}")
def load_layout(name: str, request: Request):
    return request.app.state.drawing_service.load_layout(name).model_dump()
