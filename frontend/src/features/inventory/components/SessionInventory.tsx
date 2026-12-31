import { Box, Heading, HStack, SkeletonText, Text } from "@chakra-ui/react";
import { useQuery } from "@tanstack/react-query";
import type { ReactNode } from "react";
import { InUseBadge } from "@/features/inventory/components/InUseBadge";
import {
  sessionInventoryQuery,
  type InventoryItem,
} from "@/features/inventory/services";
import { formatUses, itemKey, itemLabel } from "@/features/inventory/utils";
import { formatNumber } from "@/shared/utils/format";

/** Skills, commands, agents and plugins, with the uses in one session. */
export function SessionInventory({ sessionId }: { sessionId: string }) {
  const { data, error } = useQuery(sessionInventoryQuery(sessionId));
  if (error && !data) {
    return (
      <Text color="fg.error" textStyle="sm" role="alert">
        {error.message}
      </Text>
    );
  }
  if (!data) return <SkeletonText noOfLines={4} />;

  // The same item can exist in the project and in the user's folder
  const items = [
    ...new Map(data.items.map((item) => [itemKey(item), item])).values(),
  ];
  const plugins = data.plugins
    .filter((plugin) => plugin.is_enabled)
    .toSorted((a, b) => b.uses - a.uses);
  return (
    <>
      <ItemSection
        title="Skills e comandos"
        items={items.filter((item) => item.kind !== "agent")}
      />
      <ItemSection
        title="Agentes"
        items={items.filter((item) => item.kind === "agent")}
      />
      {plugins.length > 0 && (
        <section>
          <Heading as="h2" size="sm" mb="2">
            Plugins
          </Heading>
          <Box as="ul" listStyleType="none">
            {plugins.map(({ name, uses }) => (
              <Row key={name} name={name}>
                <Uses uses={uses} />
              </Row>
            ))}
          </Box>
        </section>
      )}
    </>
  );
}

interface ItemSectionProps {
  title: string;
  items: InventoryItem[];
}

/** The ones in use, then the ones used, and the rest folded. */
function ItemSection({ title, items }: ItemSectionProps) {
  if (items.length === 0) return null;
  const used = items
    .filter((item) => item.uses > 0)
    .toSorted((a, b) => Number(b.in_use) - Number(a.in_use) || b.uses - a.uses);
  const unused = items.filter((item) => item.uses === 0);
  return (
    <section>
      <Heading as="h2" size="sm" mb="2">
        {title}
      </Heading>
      {used.length > 0 ? (
        <Box as="ul" listStyleType="none">
          {used.map((item) => (
            <Row key={itemKey(item)} name={itemLabel(item)}>
              {item.in_use ? (
                <InUseBadge item={item} />
              ) : (
                <Uses uses={item.uses} />
              )}
            </Row>
          ))}
        </Box>
      ) : (
        <Text color="fg.muted" textStyle="sm">
          Nenhum usado nesta sessão.
        </Text>
      )}
      {unused.length > 0 && (
        <Box as="details" mt="1" textStyle="sm">
          <Box as="summary" color="fg.muted" cursor="pointer" py="1">
            {used.length > 0 ? "Mais " : ""}
            {formatNumber(unused.length)} disponíveis
          </Box>
          <Box as="ul" listStyleType="none">
            {unused.map((item) => (
              <Row key={itemKey(item)} name={itemLabel(item)} />
            ))}
          </Box>
        </Box>
      )}
    </section>
  );
}

function Row({ name, children }: { name: string; children?: ReactNode }) {
  return (
    <HStack as="li" py="1" textStyle="sm" justify="space-between" gap="3">
      <Text fontFamily="mono" truncate title={name}>
        {name}
      </Text>
      {children}
    </HStack>
  );
}

function Uses({ uses }: { uses: number }) {
  return (
    <Text color="fg.muted" flexShrink="0">
      {uses > 0 ? formatUses(uses) : "Sem usos"}
    </Text>
  );
}
