import type { InventoryItem } from "@/features/inventory/services";
import { formatNumber } from "@/shared/utils/format";

export const itemKey = ({ kind, name }: InventoryItem) => `${kind} ${name}`;

/** As it is written in Claude Code. */
export const itemLabel = ({ kind, name }: InventoryItem) =>
  kind === "command" ? `/${name}` : name;

export const formatUses = (uses: number) =>
  `${formatNumber(uses)} ${uses === 1 ? "uso" : "usos"}`;
