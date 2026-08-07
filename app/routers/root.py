from fastapi import APIRouter

from app.schemas.root import Message

router = APIRouter()


@router.get("/", response_model=Message)
async def root() -> Message:
    return Message(message="Hello World")
