"""学生刷新打开空间时，恢复入口与写命令均使用原回合的资格。"""

from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

from deermind.foundation.system.public.errors import RequestError
from deermind.spaces.interaction.conversation import Conversation
from deermind.spaces.interaction.public import (
    HANDLE_INPUT,
    CurrentConversation,
    CurrentView,
    RetryableWork,
)
from deermind.spaces.interaction.turn_requests import TurnRequests


class StudentRetryProjectionTests(IsolatedAsyncioTestCase):
    async def test_refresh_exposes_original_key_only_to_idle_students(self) -> None:
        scope, actor, basis = uuid4(), uuid4(), uuid4()
        service = MagicMock(spec=Conversation)
        service.engine = MagicMock()
        service.engine.connect.return_value = AsyncMock()
        service.authorize = AsyncMock()
        service.authorize.return_value.adoption_ref.id = str(basis)
        account = MagicMock(account_id=actor, role="student")
        saved = RetryableWork(
            action="interaction.submit_answer", execution_ref=uuid4(), request_id="answer-3"
        )
        position = CurrentConversation(
            current_activity=None,
            path=[],
            active_input_id=None,
            allowed_actions=[],
            latest_message_seq=1,
        )

        async def read() -> CurrentView:
            view = await Conversation.read(
                service,
                account,
                scope,
                "current",
                activity=None,
                anchor=None,
                after=0,
                cursor=None,
                limit=50,
            )
            assert isinstance(view, CurrentView)
            return view

        with (
            patch("deermind.spaces.interaction.history.current", return_value=position) as current,
            patch("deermind.spaces.interaction.history.retryable_work", return_value=saved) as gate,
        ):
            view = await read()
            self.assertEqual(view.retryable_work, saved)
            self.assertNotIn("retryable_work", view.current.model_dump())
            gate.assert_awaited_once_with(
                service.engine.connect.return_value.__aenter__.return_value,
                scope,
                str(actor),
                str(basis),
            )
            account.role = "admin"
            self.assertIsNone((await read()).retryable_work)
            account.role = "student"
            current.return_value = position.model_copy(update={"active_input_id": uuid4()})
            self.assertIsNone((await read()).retryable_work)
            gate.assert_awaited_once()

    async def test_stale_recovery_never_claims_the_input_slot(self) -> None:
        service = TurnRequests(
            MagicMock(), AsyncMock(return_value=uuid4()), MagicMock(), "test", None
        )
        owner_check = service.registry.entries[HANDLE_INPUT].check
        db, work, grant = AsyncMock(), MagicMock(), MagicMock()
        work.input_ref.id = str(uuid4())
        work.scope_id, work.execution_id = uuid4(), uuid4()
        saved = RetryableWork(
            action="interaction.handle_input", execution_ref=work.execution_id, request_id="chat-1"
        )
        with (
            patch("deermind.spaces.interaction.history.retryable_work") as gate,
            patch("deermind.spaces.interaction.turn_requests.set_active_input") as claim,
        ):
            gate.return_value = None
            with self.assertRaises(RequestError):
                await owner_check(db, work, grant, "retry")
            claim.assert_not_awaited()
            gate.return_value = saved
            await owner_check(db, work, grant, "retry")
            claim.assert_awaited_once()
