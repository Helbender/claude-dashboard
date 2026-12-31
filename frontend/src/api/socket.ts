import { env } from "@/config/env";

/** WebSocket on the same base URL as `http()`. */
export function openSocket(path: string): WebSocket {
  const url = new URL(`${env.apiUrl}${path}`, window.location.href);
  url.protocol = url.protocol === "https:" ? "wss:" : "ws:";
  return new WebSocket(url);
}
