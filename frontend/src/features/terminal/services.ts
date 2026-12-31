import { queryOptions } from "@tanstack/react-query";
import { http } from "@/api/http";
import type { components } from "@/api/schema";
import { openSocket } from "@/api/socket";
import { LIVE_KEY } from "@/shared/hooks/useLiveUpdates";

export type TerminalRead = components["schemas"]["TerminalRead"];
type TerminalStart = components["schemas"]["TerminalStart"];
type Ticket = components["schemas"]["Ticket"];
// WebSocket messages are not in the OpenAPI spec. Mirror of the backend's ServerMessage
type ServerMessage =
  | { type: "output"; data: string }
  | { type: "session"; session_id: string }
  | { type: "exit" }
  | { type: "error"; message: string };

export const terminalDirsQuery = queryOptions({
  queryKey: ["terminal", "dirs"],
  queryFn: () => http<string[]>("/terminal/dirs"),
});

export const terminalQuery = (sessionId: string) =>
  queryOptions({
    queryKey: [LIVE_KEY, "terminal", sessionId],
    queryFn: () => http<TerminalRead>(`/terminal/sessions/${sessionId}`),
  });

/** Runs `claude` in a folder, in a new session, with an optional first message. */
export const startSession = (task: TerminalStart) =>
  http<TerminalRead>("/terminal/sessions", {
    method: "POST",
    body: JSON.stringify(task),
  });

/** `force`: even if it seems open in another window. */
export const resumeSession = (sessionId: string, force: boolean) =>
  http<TerminalRead>(`/terminal/sessions/${sessionId}/resume`, {
    method: "POST",
    body: JSON.stringify({ force }),
  });

export interface TerminalConnection {
  write: (data: string) => void;
  resize: (cols: number, rows: number) => void;
  /** Ends the process. `disconnect` leaves it running. */
  close: () => void;
  disconnect: () => void;
}

interface ConnectOptions {
  sessionId: string;
  cols: number;
  rows: number;
  onOutput: (data: string) => void;
  /** Claude Code moved to another session, e.g. on /clear. */
  onSession: (sessionId: string) => void;
  /** The process ended (null), or why the connection failed. */
  onEnd: (error: string | null) => void;
}

/** Joins the terminal of a session. */
export function connectTerminal(options: ConnectOptions): TerminalConnection {
  const { sessionId, cols, rows, onOutput, onSession, onEnd } = options;
  let socket: WebSocket | undefined;
  let isDone = false;
  const end = (error: string | null) => {
    if (isDone) return;
    isDone = true;
    socket?.close();
    onEnd(error);
  };
  const send = (message: object) => {
    if (socket?.readyState === WebSocket.OPEN) {
      socket.send(JSON.stringify(message));
    }
  };

  http<Ticket>("/terminal/tickets", { method: "POST" })
    .then(({ ticket }) => {
      if (isDone) return;
      socket = openSocket("/ws/terminal");
      socket.onopen = () =>
        send({ type: "start", ticket, session_id: sessionId, cols, rows });
      socket.onmessage = ({ data }: MessageEvent<string>) => {
        const message = JSON.parse(data) as ServerMessage;
        if (message.type === "output") onOutput(message.data);
        else if (message.type === "session") onSession(message.session_id);
        else end(message.type === "error" ? message.message : null);
      };
      socket.onclose = () => end("Ligação ao terminal perdida");
    })
    .catch((error: Error) => end(error.message));

  return {
    write: (data) => send({ type: "input", data }),
    resize: (newCols, newRows) =>
      send({ type: "resize", cols: newCols, rows: newRows }),
    close: () => send({ type: "close" }),
    disconnect: () => {
      isDone = true;
      socket?.close();
    },
  };
}
