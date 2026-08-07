from fastapi import APIRouter

from app.models.root import Message

router = APIRouter()


@router.get("/", response_model=Message)
async def root() -> Message:
    return Message(message="Hello World")
