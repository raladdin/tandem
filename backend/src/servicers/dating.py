from reboot.aio.aborted import Aborted
from reboot.aio.contexts import (
    ReaderContext,
    TransactionContext,
    WriterContext,
)

from tandem.v1.dating_rbt import Lobby, User, VideoCall
from whereby import create_room

LOBBY_ID = "global"


def _score(my_likes, my_dislikes, their_likes, their_dislikes) -> int:
    """Interest-overlap score between two users."""
    return len(set(my_likes) & set(their_likes)) + len(
        set(my_dislikes) & set(their_dislikes)
    )


class UserServicer(User.Servicer):

    async def find_match(
        self, context: TransactionContext
    ) -> User.FindMatchResponse:
        me = context.state_id

        # Lobby is bootstrapped by main.py's `initialize`.
        lobby = await Lobby.ref(LOBBY_ID).get(context)
        waiting = [u for u in lobby.waiting_user_ids if u != me]

        if not waiting:
            await Lobby.ref(LOBBY_ID).add_user(context, user_id=me)
            self.state.is_online = True
            return User.FindMatchResponse(matched=False, call_id="")

        # Pick highest-overlap waiter; FIFO ties.
        my_likes = self.state.likes
        my_dislikes = self.state.dislikes
        best_id = waiting[0]
        best_score = -1
        for uid in waiting:
            their = await User.ref(uid).get(context)
            score = _score(
                my_likes, my_dislikes, their.likes, their.dislikes
            )
            if score > best_score:
                best_score = score
                best_id = uid

        await Lobby.ref(LOBBY_ID).remove_user(context, user_id=best_id)

        # NOTE: HTTP call inline in a Transaction. See whereby.create_room.
        room_url, host_room_url = await create_room()

        call, _ = await VideoCall.create(
            context,
            user_a_id=me,
            user_b_id=best_id,
            room_url=room_url,
            host_room_url=host_room_url,
        )

        self.state.is_online = False
        self.state.current_call_id = call.state_id
        await User.ref(best_id).set_call(context, call_id=call.state_id)

        return User.FindMatchResponse(matched=True, call_id=call.state_id)

    async def submit_feedback(
        self,
        context: TransactionContext,
        request: User.SubmitFeedbackRequest,
    ) -> None:
        me = context.state_id
        await VideoCall.ref(request.call_id).mark_feedback(
            context, user_id=me
        )

        merged_likes = list(set(self.state.likes) | set(
            t.strip() for t in request.liked if t.strip()
        ))
        merged_dislikes = list(set(self.state.dislikes) | set(
            t.strip() for t in request.disliked if t.strip()
        ))
        self.state.likes = merged_likes
        self.state.dislikes = merged_dislikes
        self.state.current_call_id = ""

    async def cancel_search(self, context: TransactionContext) -> None:
        # Best-effort: lobby may not have us, that's fine.
        try:
            await Lobby.ref(LOBBY_ID).remove_user(
                context, user_id=context.state_id
            )
        except Aborted:
            pass
        self.state.is_online = False

    async def get(self, context: ReaderContext) -> User.GetResponse:
        return User.GetResponse(
            likes=list(self.state.likes),
            dislikes=list(self.state.dislikes),
            is_online=self.state.is_online,
            current_call_id=self.state.current_call_id,
        )

    async def set_call(
        self, context: WriterContext, request: User.SetCallRequest
    ) -> None:
        self.state.current_call_id = request.call_id
        self.state.is_online = False


class LobbyServicer(Lobby.Servicer):

    async def create(self, context: WriterContext) -> None:
        # Defaults are fine; nothing to do.
        pass

    async def get(self, context: ReaderContext) -> Lobby.GetResponse:
        return Lobby.GetResponse(
            waiting_user_ids=list(self.state.waiting_user_ids)
        )

    async def add_user(
        self, context: WriterContext, request: Lobby.AddUserRequest
    ) -> None:
        if request.user_id not in self.state.waiting_user_ids:
            self.state.waiting_user_ids = list(
                self.state.waiting_user_ids
            ) + [request.user_id]

    async def remove_user(
        self, context: WriterContext, request: Lobby.RemoveUserRequest
    ) -> None:
        self.state.waiting_user_ids = [
            u for u in self.state.waiting_user_ids if u != request.user_id
        ]


class VideoCallServicer(VideoCall.Servicer):

    async def create(
        self,
        context: WriterContext,
        request: VideoCall.CreateRequest,
    ) -> None:
        self.state.user_a_id = request.user_a_id
        self.state.user_b_id = request.user_b_id
        self.state.room_url = request.room_url
        self.state.host_room_url = request.host_room_url

    async def get(self, context: ReaderContext) -> VideoCall.GetResponse:
        return VideoCall.GetResponse(
            user_a_id=self.state.user_a_id,
            user_b_id=self.state.user_b_id,
            room_url=self.state.room_url,
            ended=self.state.ended,
            feedback_a_submitted=self.state.feedback_a_submitted,
            feedback_b_submitted=self.state.feedback_b_submitted,
        )

    async def mark_feedback(
        self,
        context: WriterContext,
        request: VideoCall.MarkFeedbackRequest,
    ) -> None:
        if request.user_id == self.state.user_a_id:
            self.state.feedback_a_submitted = True
        elif request.user_id == self.state.user_b_id:
            self.state.feedback_b_submitted = True

    async def end_call(self, context: WriterContext) -> None:
        self.state.ended = True
