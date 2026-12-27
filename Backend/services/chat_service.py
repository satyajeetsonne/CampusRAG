"""Mock answer provider and transactional chat persistence."""

from datetime import date, datetime, timedelta, timezone
from typing import Protocol
from uuid import UUID

from fastapi import Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from database.models import ChatMessage, ChatSession, MessageSource
from schemas.chat import AnswerResult, ChatResponse, SourceResponse
from utils.responses import NO_ANSWER_RESPONSE
from utils.logger import get_logger

logger = get_logger(__name__)


class AnswerProvider(Protocol):
    def answer(self, question: str) -> AnswerResult: ...


class AnswerProviderError(RuntimeError):
    """Raised when the configured answer provider cannot serve a request."""


class SessionNotFoundError(LookupError):
    """Raised when a session is missing or belongs to another client."""


class MockAnswerProvider:
    def answer(self, question: str) -> AnswerResult:
        normalized_question = question.casefold()
        if any(
            phrase in normalized_question
            for phrase in ("hostel fee", "not found", "unknown question")
        ):
            return AnswerResult(
                answer=NO_ANSWER_RESPONSE,
                answer_found=False,
                sources=[],
            )

        return AnswerResult(
            answer=(
                "The academic calendar lists the term dates and related "
                "activities. Please check the cited college documents for details. [1]"
            ),
            answer_found=True,
            sources=[
                SourceResponse(
                    chunk_id="calendar_p1_c0",
                    document_id="doc_academic_calendar",
                    document_name="Academic Calendar",
                    page=1,
                    source_url="https://college.example/academic-calendar.pdf",
                    publish_date=date(2026, 6, 1),
                    snippet="The academic calendar lists term dates and activities.",
                    score=0.92,
                ),
                SourceResponse(
                    chunk_id="calendar_p2_c0",
                    document_id="doc_academic_calendar",
                    document_name="Academic Calendar",
                    page=2,
                    source_url="https://college.example/academic-calendar.pdf",
                    publish_date=date(2026, 6, 1),
                    snippet="Dates may change due to holidays and university guidelines.",
                    score=0.84,
                ),
                SourceResponse(
                    chunk_id="exam_rules_p3_c2",
                    document_id="doc_exam_rules",
                    document_name="Academic Rules and Regulations",
                    page=3,
                    source_url="https://college.example/rules.pdf",
                    publish_date=date(2025, 7, 1),
                    snippet="Students must follow the attendance requirements in the rules.",
                    score=0.78,
                ),
            ],
        )


class UnavailableAnswerProvider:
    def answer(self, question: str) -> AnswerResult:
        raise AnswerProviderError("The answer service is unavailable")


def create_answer_provider(use_mock_rag: bool) -> AnswerProvider:
    if use_mock_rag:
        return MockAnswerProvider()
    return UnavailableAnswerProvider()


def get_answer_provider(request: Request) -> AnswerProvider:
    return request.app.state.answer_provider


class ChatService:
    def __init__(self, answer_provider: AnswerProvider) -> None:
        self._answer_provider = answer_provider

    def send_message(
        self,
        session: Session,
        *,
        session_id: UUID,
        client_id: UUID,
        question: str,
    ) -> ChatResponse:
        with session.begin():
            chat_session = session.scalar(
                select(ChatSession).where(
                    ChatSession.id == session_id,
                    ChatSession.client_id == client_id,
                )
            )
            if chat_session is None:
                raise SessionNotFoundError

            try:
                result = self._answer_provider.answer(question)
            except Exception as exc:
                logger.warning("Answer provider failed (%s)", type(exc).__name__)
                raise AnswerProviderError from exc

            user_message = ChatMessage(
                session_id=session_id,
                role="user",
                content=question,
                created_at=datetime.now(timezone.utc),
            )
            assistant_message = ChatMessage(
                session_id=session_id,
                role="assistant",
                content=result.answer,
                answer_found=result.answer_found,
                created_at=user_message.created_at + timedelta(microseconds=1),
            )
            session.add_all([user_message, assistant_message])
            session.flush()

            for source in result.sources:
                session.add(
                    MessageSource(
                        message_id=assistant_message.id,
                        document_id=source.document_id,
                        document_name=source.document_name,
                        chunk_id=source.chunk_id,
                        page=source.page,
                        source_url=source.source_url,
                        publish_date=source.publish_date,
                        snippet=source.snippet[:300],
                        score=source.score,
                    )
                )
            session.flush()

            return ChatResponse(
                message_id=assistant_message.id,
                session_id=session_id,
                answer=result.answer,
                answer_found=result.answer_found,
                sources=result.sources,
            )
