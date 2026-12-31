import { queryOptions } from "@tanstack/react-query";
import { http } from "@/api/http";
import type { components } from "@/api/schema";

export type Changes = components["schemas"]["Changes"];
export type FileChange = components["schemas"]["FileChange"];

export const changesQuery = (sessionId: string) =>
  queryOptions({
    queryKey: ["changes", sessionId],
    queryFn: () => http<Changes>(`/changes/${sessionId}`),
    // Not with every event: each read runs git
    refetchInterval: 5_000,
    staleTime: 0,
  });
