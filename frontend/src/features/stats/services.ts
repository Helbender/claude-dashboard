import { queryOptions } from "@tanstack/react-query";
import { http } from "@/api/http";
import type { components } from "@/api/schema";

export type Stats = components["schemas"]["Stats"];
export type SessionStats = components["schemas"]["SessionStats"];
export type ProjectStats = components["schemas"]["ProjectStats"];

export const statsQuery = (cwd?: string) =>
  queryOptions({
    // Not live: totals over many days do not need a refetch per event
    queryKey: ["stats", { cwd }],
    refetchInterval: 10_000,
    queryFn: () =>
      http<Stats>(
        `/events/stats?${new URLSearchParams(cwd ? { cwd } : undefined)}`
      ),
  });
