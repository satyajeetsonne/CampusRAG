from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from database.connection import get_db
from schemas.chat import ChatRequest, ChatResponse
from services.chat_service import (
    AnswerProvider,
    AnswerProviderError,
    ChatService,
    SessionNotFoundError,
    get_answer_provider,
)

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    client_id: Annotated[UUID, Header(alias="X-Client-ID")],
    database: Annotated[Session, Depends(get_db)],
    answer_provider: Annotated[AnswerProvider, Depends(get_answer_provider)],
) -> ChatResponse:
    try:
        return ChatService(answer_provider).send_message(
            database,
            session_id=request.session_id,
            client_id=client_id,
            question=request.question,
        )
    except SessionNotFoundError:
        raise HTTPException(status_code=404, detail="Session not found") from None
    except AnswerProviderError:
        raise HTTPException(
            status_code=503,
            detail="The answer service is temporarily unavailable",
        ) from None
