import { useQuery } from "@tanstack/react-query";
import { useNavigate } from "@tanstack/react-router";
import { useEffect, useRef } from "react";
import { sessionsQuery, type Session } from "@/features/activity/services";
import {
  describeEvent,
  questionOf,
  sessionName,
  sessionState,
} from "@/features/activity/utils";

const TITLE = "Claude Dashboard";

/** Tells the user outside the page: a count in the tab's title and browser notifications. */
export function useAttention() {
  const { data: sessions } = useQuery(sessionsQuery);
  const navigate = useNavigate();
  const known = useRef<Map<string, string> | null>(null);

  useEffect(() => {
    if (!sessions) return;
    const waiting = sessions.filter((session) =>
      ["blocked", "waiting"].includes(sessionState(session).state)
    );
    document.title = waiting.length ? `(${waiting.length}) ${TITLE}` : TITLE;

    const before = known.current;
    known.current = new Map(sessions.map((s) => [s.id, situation(s)]));
    // What was already waiting when the page opened is not news
    if (!before || document.hasFocus() || !canNotify()) return;
    for (const session of waiting) {
      const previous = before.get(session.id);
      const isNews = session.needs_answer
        ? previous !== situation(session)
        : previous !== undefined && previous !== "waiting";
      if (!isNews) continue;
      const notification = new Notification(sessionName(session), {
        body: describe(session),
        icon: "/favicon.svg",
      });
      notification.onclick = () => {
        window.focus();
        notification.close();
        void navigate({ to: "/sessions/$id", params: { id: session.id } });
      };
    }
  }, [sessions, navigate]);
}

const canNotify = () =>
  "Notification" in window && Notification.permission === "granted";

/** Two requests in a row are two situations, even with no update in between. */
function situation(session: Session) {
  const { state } = sessionState(session);
  return state === "blocked" ? `${state} ${session.activity?.id}` : state;
}

function describe(session: Session) {
  const { label } = sessionState(session);
  if (!session.needs_answer || !session.activity || questionOf(session))
    return label;
  const { tool, detail } = describeEvent(session.activity);
  return [label, tool, detail].filter(Boolean).join(" · ");
}
