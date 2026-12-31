import { Badge, Box, Grid, HStack, Text } from "@chakra-ui/react";
import { InUseBadge } from "@/features/inventory/components/InUseBadge";
import type { InventoryItem } from "@/features/inventory/services";
import { formatUses, itemLabel } from "@/features/inventory/utils";
import { formatDateTime } from "@/shared/utils/format";

export function ItemRow({ item }: { item: InventoryItem }) {
  return (
    <Grid
      as="li"
      templateColumns={{
        base: "minmax(0, 1fr) auto",
        lg: "17rem minmax(0, 1fr) 11rem",
      }}
      columnGap="4"
      rowGap="1"
      alignItems="baseline"
      px="4"
      py="2.5"
      textStyle="sm"
      bg={item.in_use ? "bg.panel" : undefined}
      transition="background-color 200ms"
    >
      <HStack gap="2" minW="0" wrap="wrap">
        <Text fontFamily="mono" overflowWrap="anywhere">
          {itemLabel(item)}
        </Text>
        {item.kind === "agent" && <Badge colorPalette="gray">Agente</Badge>}
      </HStack>
      <Text
        color="fg.muted"
        lineClamp={{ base: 2, lg: 1 }}
        title={item.description ?? undefined}
        gridRow={{ base: "2", lg: "auto" }}
        gridColumn={{ base: "1 / -1", lg: "auto" }}
      >
        {item.description}
      </Text>
      <Box textAlign="end" fontVariantNumeric="tabular-nums">
        {item.in_use ? (
          <InUseBadge item={item} />
        ) : (
          <Text
            color={item.uses > 0 ? "fg" : "fg.subtle"}
            title={
              item.last_used_at
                ? `Último uso a ${formatDateTime(item.last_used_at)}`
                : undefined
            }
          >
            {item.uses > 0 ? formatUses(item.uses) : "Nunca usado"}
          </Text>
        )}
      </Box>
    </Grid>
  );
}
