import {
  useEffect,
  useMemo,
  useState,
  type FC,
  type FormEvent,
} from "react";
import {
  useUser,
  useVideoCall,
} from "@api/tandem/v1/dating_rbt_react";
import css from "./App.module.css";

type CallPhaseProps = {
  callId: string;
  onFinishedFeedback: () => void;
};

const splitTags = (s: string): string[] =>
  s
    .split(/[\n,]/)
    .map((t) => t.trim())
    .filter((t) => t.length > 0);

const CallPhase: FC<CallPhaseProps> = ({ callId, onFinishedFeedback }) => {
  const user = useUser();
  const call = useVideoCall({ id: callId });
  const { response: callResp, isLoading } = call.useGet();

  const ended = callResp?.ended ?? false;
  const roomUrl = callResp?.roomUrl ?? "";

  const [showFeedback, setShowFeedback] = useState(false);
  const [liked, setLiked] = useState("");
  const [disliked, setDisliked] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [leaving, setLeaving] = useState(false);

  // If the other participant ended the call, flip to feedback automatically.
  useEffect(() => {
    if (ended) setShowFeedback(true);
  }, [ended]);

  const handleLeave = async () => {
    if (leaving) return;
    setLeaving(true);
    try {
      if (!ended) await call.endCall();
    } finally {
      setLeaving(false);
      setShowFeedback(true);
    }
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (submitting) return;
    setSubmitting(true);
    try {
      await user.submitFeedback({
        callId,
        liked: splitTags(liked),
        disliked: splitTags(disliked),
      });
      onFinishedFeedback();
    } finally {
      setSubmitting(false);
    }
  };

  if (isLoading && callResp === undefined) {
    return <div className={css.loading}>connecting…</div>;
  }

  if (showFeedback || ended) {
    return (
      <form className={css.feedbackForm} onSubmit={handleSubmit}>
        <div className={css.title}>How was your call?</div>
        <label className={css.field}>
          <span className={css.fieldLabel}>What did you like?</span>
          <textarea
            className={css.textarea}
            value={liked}
            onChange={(e) => setLiked(e.target.value)}
            placeholder="comma-separated, e.g. humor, hiking, dogs"
            rows={2}
            autoFocus
          />
        </label>
        <label className={css.field}>
          <span className={css.fieldLabel}>What didn't you like?</span>
          <textarea
            className={css.textarea}
            value={disliked}
            onChange={(e) => setDisliked(e.target.value)}
            placeholder="comma-separated"
            rows={2}
          />
        </label>
        <button
          className={css.primaryButton}
          type="submit"
          disabled={submitting}
        >
          {submitting ? "saving…" : "submit feedback"}
        </button>
      </form>
    );
  }

  return (
    <div className={css.callPhase}>
      <iframe
        className={css.video}
        src={roomUrl}
        allow="camera; microphone; fullscreen; speaker; display-capture; autoplay"
        title="Video call"
      />
      <button
        className={css.leaveButton}
        onClick={handleLeave}
        disabled={leaving}
      >
        {leaving ? "leaving…" : "Leave & Give Feedback"}
      </button>
    </div>
  );
};

export const ShowAppApp: FC = () => {
  const user = useUser();
  const { response: userResp, isLoading } = user.useGet();

  const callId = userResp?.currentCallId ?? "";
  const isOnline = userResp?.isOnline ?? false;

  const [thanks, setThanks] = useState(false);
  const [matching, setMatching] = useState(false);
  const [cancelling, setCancelling] = useState(false);

  // Auto-clear the "thanks" banner.
  useEffect(() => {
    if (!thanks) return;
    const t = setTimeout(() => setThanks(false), 2000);
    return () => clearTimeout(t);
  }, [thanks]);

  const handleFindMatch = async () => {
    if (matching) return;
    setMatching(true);
    try {
      await user.findMatch();
    } finally {
      setMatching(false);
    }
  };

  const handleCancel = async () => {
    if (cancelling) return;
    setCancelling(true);
    try {
      await user.cancelSearch();
    } finally {
      setCancelling(false);
    }
  };

  const phase = useMemo(() => {
    if (callId !== "") return "call";
    if (isOnline) return "matching";
    return "idle";
  }, [callId, isOnline]);

  if (isLoading && userResp === undefined) {
    return (
      <div className={css.container}>
        <div className={css.loading}>loading…</div>
      </div>
    );
  }

  return (
    <div className={css.container}>
      <div className={css.brand}>tandem</div>

      {phase === "idle" && (
        <div className={css.idle}>
          {thanks && (
            <div className={css.thanks}>thanks — profile updated</div>
          )}
          <div className={css.subtitle}>ready for a match?</div>
          <button
            className={css.primaryButton}
            onClick={handleFindMatch}
            disabled={matching}
          >
            {matching ? "finding…" : "Find Match"}
          </button>
        </div>
      )}

      {phase === "matching" && (
        <div className={css.matching}>
          <div className={css.spinner} />
          <div className={css.subtitle}>
            looking for someone for you…
          </div>
          <button
            className={css.secondaryButton}
            onClick={handleCancel}
            disabled={cancelling}
          >
            {cancelling ? "cancelling…" : "Cancel"}
          </button>
        </div>
      )}

      {phase === "call" && (
        <CallPhase
          callId={callId}
          onFinishedFeedback={() => setThanks(true)}
        />
      )}
    </div>
  );
};
