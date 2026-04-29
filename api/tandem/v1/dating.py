from reboot.api import (
    API,
    UI,
    Field,
    Methods,
    Model,
    Reader,
    Tool,
    Transaction,
    Type,
    Writer,
)


# -- User models. --


class UserState(Model):
    likes: list[str] = Field(tag=1, default_factory=list)
    dislikes: list[str] = Field(tag=2, default_factory=list)
    is_online: bool = Field(tag=3, default=False)
    current_call_id: str = Field(tag=4, default="")


class UserView(Model):
    likes: list[str] = Field(tag=1, default_factory=list)
    dislikes: list[str] = Field(tag=2, default_factory=list)
    is_online: bool = Field(tag=3, default=False)
    current_call_id: str = Field(tag=4, default="")


class FindMatchResponse(Model):
    matched: bool = Field(tag=1, default=False)
    call_id: str = Field(tag=2, default="")


class SubmitFeedbackRequest(Model):
    call_id: str = Field(tag=1)
    liked: list[str] = Field(tag=2, default_factory=list)
    disliked: list[str] = Field(tag=3, default_factory=list)


class SetCallRequest(Model):
    call_id: str = Field(tag=1)


# -- Lobby models. --


class LobbyState(Model):
    waiting_user_ids: list[str] = Field(tag=1, default_factory=list)


class LobbyView(Model):
    waiting_user_ids: list[str] = Field(tag=1, default_factory=list)


class LobbyUserRequest(Model):
    user_id: str = Field(tag=1)


# -- VideoCall models. --


class CallState(Model):
    user_a_id: str = Field(tag=1, default="")
    user_b_id: str = Field(tag=2, default="")
    room_url: str = Field(tag=3, default="")
    host_room_url: str = Field(tag=4, default="")
    ended: bool = Field(tag=5, default=False)
    feedback_a_submitted: bool = Field(tag=6, default=False)
    feedback_b_submitted: bool = Field(tag=7, default=False)


class CallView(Model):
    user_a_id: str = Field(tag=1, default="")
    user_b_id: str = Field(tag=2, default="")
    room_url: str = Field(tag=3, default="")
    ended: bool = Field(tag=4, default=False)
    feedback_a_submitted: bool = Field(tag=5, default=False)
    feedback_b_submitted: bool = Field(tag=6, default=False)


class CreateCallRequest(Model):
    user_a_id: str = Field(tag=1)
    user_b_id: str = Field(tag=2)
    room_url: str = Field(tag=3)
    host_room_url: str = Field(tag=4)


class MarkFeedbackRequest(Model):
    user_id: str = Field(tag=1)


api = API(
    User=Type(
        state=UserState,
        methods=Methods(
            show_app=UI(
                request=None,
                path="web/ui/app",
                title="Tandem",
                description="Open the dating app: find a match, talk, and "
                "leave feedback. Always open this UI right after calling "
                "find_match so the user can see who they are connected with.",
            ),
            find_match=Transaction(
                request=None,
                response=FindMatchResponse,
                description="Match the current user with another online "
                "user. Returns matched=True with a call_id when a match is "
                "found, or matched=False (queued) if nobody else is "
                "available. After calling, ALWAYS open the show_app UI so "
                "the user can see the call or the searching state.",
                mcp=Tool(),
            ),
            submit_feedback=Transaction(
                request=SubmitFeedbackRequest,
                response=None,
                description="Record what the user liked and disliked about "
                "their most recent call. The lists are short tags or "
                "phrases (for example ['humor', 'nature']). This silently "
                "updates their hidden profile and ends the call from their "
                "side.",
                mcp=Tool(),
            ),
            cancel_search=Transaction(
                request=None,
                response=None,
                description="Stop waiting for a match. Removes the user "
                "from the lobby.",
                mcp=Tool(),
            ),
            get=Reader(
                request=None,
                response=UserView,
                mcp=None,
            ),
            set_call=Writer(
                request=SetCallRequest,
                response=None,
                mcp=None,
            ),
        ),
    ),
    Lobby=Type(
        state=LobbyState,
        methods=Methods(
            create=Writer(
                request=None,
                response=None,
                factory=True,
                mcp=None,
            ),
            get=Reader(
                request=None,
                response=LobbyView,
                mcp=None,
            ),
            add_user=Writer(
                request=LobbyUserRequest,
                response=None,
                mcp=None,
            ),
            remove_user=Writer(
                request=LobbyUserRequest,
                response=None,
                mcp=None,
            ),
        ),
    ),
    VideoCall=Type(
        state=CallState,
        methods=Methods(
            create=Writer(
                request=CreateCallRequest,
                response=None,
                factory=True,
                mcp=None,
            ),
            get=Reader(
                request=None,
                response=CallView,
                mcp=None,
            ),
            mark_feedback=Writer(
                request=MarkFeedbackRequest,
                response=None,
                mcp=None,
            ),
            end_call=Writer(
                request=None,
                response=None,
                mcp=None,
            ),
        ),
    ),
)
