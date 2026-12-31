import { queryOptions } from "@tanstack/react-query";
import { http } from "@/api/http";
import type { components } from "@/api/schema";
import { LIVE_KEY } from "@/shared/hooks/useLiveUpdates";

export type Inventory = components["schemas"]["Inventory"];
export type InventoryItem = components["schemas"]["InventoryItem"];

export type MemoryFile = components["schemas"]["MemoryFile"];

export const memoryQuery = (cwd?: string) =>
  queryOptions({
    queryKey: ["memory", { cwd }],
    queryFn: () =>
      http<MemoryFile[]>(
        `/inventory/memory?${new URLSearchParams(cwd ? { cwd } : undefined)}`
      ),
  });

export const inventoryQuery = (cwd?: string) =>
  queryOptions({
    queryKey: [LIVE_KEY, "inventory", { cwd }],
    queryFn: () =>
      http<Inventory>(
        `/inventory?${new URLSearchParams(cwd ? { cwd } : undefined)}`
      ),
  });

export const sessionInventoryQuery = (sessionId: string) =>
  queryOptions({
    queryKey: [LIVE_KEY, "inventory", { sessionId }],
    queryFn: () => http<Inventory>(`/inventory?session_id=${sessionId}`),
  });
