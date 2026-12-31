import { queryOptions } from "@tanstack/react-query";
import { http } from "@/api/http";
import type { components } from "@/api/schema";
import { LIVE_KEY } from "@/shared/hooks/useLiveUpdates";

export type Session = components["schemas"]["SessionRead"];
export type SessionDetail = components["schemas"]["SessionDetail"];
export type Event = components["schemas"]["EventRead"];

export const sessionsQuery = queryOptions({
  queryKey: [LIVE_KEY, "sessions"],
  queryFn: () => http<Session[]>("/events/sessions"),
  // A session with no events for a while stops being active without any event saying so
  refetchInterval: 60_000,
});

export const sessionQuery = (id: string) =>
  queryOptions({
    queryKey: [LIVE_KEY, "sessions", id],
    queryFn: () => http<SessionDetail>(`/events/sessions/${id}`),
    refetchInterval: 60_000,
  });

export const eventsQuery = (sessionId: string) =>
  queryOptions({
    queryKey: [LIVE_KEY, "events", sessionId],
    queryFn: () => http<Event[]>(`/events?session_id=${sessionId}`),
  });
