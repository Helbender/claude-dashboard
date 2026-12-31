import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { openSocket } from "@/api/socket";

/** Prefix of every query that changes when Claude Code does something. */
export const LIVE_KEY = "live";

const RETRY_MS = 2000;
// Claude can fire many events at once: refetch at most this often
const REFETCH_MS = 250;

/** Refetches live queries when the API reports an event. Returns whether it is connected. */
export function useLiveUpdates(): boolean {
  const queryClient = useQueryClient();
  const [isConnected, setIsConnected] = useState(false);

  useEffect(() => {
    let socket: WebSocket;
    let retry: ReturnType<typeof setTimeout>;
    let refetch: ReturnType<typeof setTimeout> | undefined;

    const scheduleRefetch = () => {
      refetch ??= setTimeout(() => {
        refetch = undefined;
        void queryClient.invalidateQueries({ queryKey: [LIVE_KEY] });
      }, REFETCH_MS);
    };
    const connect = () => {
      socket = openSocket("/ws/events");
      socket.onopen = () => {
        setIsConnected(true);
        // Catch up on what happened while disconnected
        scheduleRefetch();
      };
      socket.onmessage = scheduleRefetch;
      socket.onclose = () => {
        setIsConnected(false);
        retry = setTimeout(connect, RETRY_MS);
      };
    };
    connect();

    return () => {
      socket.onclose = null;
      socket.close();
      clearTimeout(retry);
      clearTimeout(refetch);
    };
  }, [queryClient]);

  return isConnected;
}
