from datetime import datetime

import pytest
from pydantic import ValidationError

from app.schemas.agent import AgentRequest, AgentResponse
from app.schemas.chat import ChatRequest
from app.schemas.market import QuoteResponse
from app.schemas.user import UserCreate


class TestUserCreateValid:
    def test_valid_user(self):
        user = UserCreate(
            email="trader@example.com",
            username="trader1",
            password="SecurePass123!",
            full_name="Test Trader",
        )
        assert user.email == "trader@example.com"
        assert user.username == "trader1"
        assert user.password == "SecurePass123!"

    def test_valid_user_without_full_name(self):
        user = UserCreate(
            email="user@example.com",
            username="user1",
            password="ValidPass123!",
        )
        assert user.full_name is None


class TestUserCreateInvalidEmail:
    def test_invalid_email_raises(self):
        with pytest.raises(ValidationError):
            UserCreate(
                email="not-an-email",
                username="trader1",
                password="SecurePass123!",
            )

    def test_empty_email_raises(self):
        with pytest.raises(ValidationError):
            UserCreate(
                email="",
                username="trader1",
                password="SecurePass123!",
            )


class TestChatRequestValid:
    def test_valid_chat_request(self):
        req = ChatRequest(
            message="What is the price of NIFTY?",
            session_id="session-123",
            stream=True,
        )
        assert req.message == "What is the price of NIFTY?"
        assert req.session_id == "session-123"
        assert req.stream is True

    def test_chat_request_default_stream(self):
        req = ChatRequest(
            message="Hello",
            session_id="session-456",
        )
        assert req.stream is True


class TestAgentRequestValid:
    def test_valid_agent_request(self):
        req = AgentRequest(
            session_id="session-789",
            message="Analyze RELIANCE",
            stream=False,
        )
        assert req.session_id == "session-789"
        assert req.message == "Analyze RELIANCE"

    def test_agent_request_with_context(self):
        req = AgentRequest(
            session_id="session-abc",
            message="Check risk",
            context={"capital": 100000},
        )
        assert req.context == {"capital": 100000}


class TestQuoteResponseValid:
    def test_valid_quote_response(self):
        quote = QuoteResponse(
            symbol="NIFTY",
            last_price=22350.75,
            change=125.50,
            change_percentage=0.56,
            open=22250.00,
            high=22400.00,
            low=22200.00,
            close=22225.25,
            volume=1250000,
            timestamp=datetime.now(),
        )
        assert quote.symbol == "NIFTY"
        assert quote.last_price == 22350.75
        assert quote.change_percentage == 0.56
