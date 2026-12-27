from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Response
from sqlalchemy.orm import Session

from database.connection import get_db
from database.repositories import (
    create_session,
    delete_session,
    get_messages,
    get_session_for_client,
    list_sessions_for_client,
)
from schemas.chat import ChatMessageResponse, SourceResponse
from schemas.sessions import SessionHistoryResponse, SessionResponse

router = APIRouter()


@router.post("/sessions", response_model=SessionResponse, status_code=201)
def create_chat_session(
    client_id: Annotated[UUID, Header(alias="X-Client-ID")],
    database: Annotated[Session, Depends(get_db)],
) -> SessionResponse:
    chat_session = create_session(database, client_id)
    return SessionResponse(
        session_id=chat_session.id,
        created_at=chat_session.created_at,
    )


@router.get("/sessions", response_model=list[SessionResponse])
def list_chat_sessions(
    client_id: Annotated[UUID, Header(alias="X-Client-ID")],
    database: Annotated[Session, Depends(get_db)],
) -> list[SessionResponse]:
    return [
        SessionResponse(session_id=item.id, created_at=item.created_at)
        for item in list_sessions_for_client(database, client_id)
    ]


@router.get(
    "/sessions/{session_id}/messages",
    response_model=SessionHistoryResponse,
)
def get_session_messages(
    session_id: UUID,
    client_id: Annotated[UUID, Header(alias="X-Client-ID")],
    database: Annotated[Session, Depends(get_db)],
) -> SessionHistoryResponse:
    chat_session = get_session_for_client(database, session_id, client_id)
    if chat_session is None:
        raise HTTPException(status_code=404, detail="Session not found")

    messages = []
    for message in get_messages(database, session_id):
        messages.append(
            ChatMessageResponse(
                message_id=message.id,
                session_id=message.session_id,
                role=message.role,
                content=message.content,
                answer_found=message.answer_found,
                created_at=message.created_at,
                sources=[
                    SourceResponse.model_validate(source)
                    for source in message.sources
                ],
            )
        )
    return SessionHistoryResponse(session_id=session_id, messages=messages)


@router.delete("/sessions/{session_id}", status_code=204)
def delete_chat_session(
    session_id: UUID,
    client_id: Annotated[UUID, Header(alias="X-Client-ID")],
    database: Annotated[Session, Depends(get_db)],
) -> Response:
    chat_session = get_session_for_client(database, session_id, client_id)
    if chat_session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    delete_session(database, session_id)
    return Response(status_code=204)
