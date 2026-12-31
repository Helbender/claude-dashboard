import { Badge } from "@chakra-ui/react";
import type { InventoryItem } from "@/features/inventory/services";

export function InUseBadge({ item }: { item: InventoryItem }) {
  return (
    <Badge colorPalette="brand" variant="subtle" flexShrink="0">
      {item.kind === "agent" ? "A correr agora" : "A usar agora"}
    </Badge>
  );
}
