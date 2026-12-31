import {
  Badge,
  Box,
  Code,
  Heading,
  HStack,
  Stack,
  Text,
  Wrap,
} from "@chakra-ui/react";
import { useSuspenseQuery } from "@tanstack/react-query";
import { useSearch } from "@tanstack/react-router";
import { LuSparkles } from "react-icons/lu";
import { ItemRow } from "@/features/inventory/components/ItemRow";
import {
  inventoryQuery,
  type InventoryItem,
} from "@/features/inventory/services";
import { itemKey } from "@/features/inventory/utils";
import { EmptyState } from "@/shared/components/EmptyState";

const SOURCES: Record<string, string> = {
  project: "Deste projeto",
  user: "Teus, em todos os projetos",
  other: "Usados, mas não encontrados no disco",
};

/** Groups in the API's order; inside each, the most used first. */
function groupBySource(items: InventoryItem[]) {
  return [...Map.groupBy(items, (item) => item.source)].map(
    ([source, group]) => ({
      source,
      items: group.toSorted((a, b) => b.uses - a.uses),
    })
  );
}

export function InventoryPage() {
  const { cwd } = useSearch({ from: "/inventory" });
  const { data } = useSuspenseQuery(inventoryQuery(cwd));

  return (
    <Stack gap="8">
      <Box as="section">
        <Heading as="h1" size="xl" mb="1">
          Skills, comandos, agentes e plugins
        </Heading>
        {!cwd && (
          <Text color="fg.muted" textStyle="sm">
            Escolhe um projeto para veres também os que só existem nele.
          </Text>
        )}
        {data.plugins.length > 0 && (
          <Wrap mt="4" gap="2" as="ul" listStyleType="none">
            {data.plugins.map((plugin) => (
              <HStack
                as="li"
                key={plugin.name}
                gap="2"
                px="3"
                py="1.5"
                rounded="md"
                bg="bg.panel"
                textStyle="sm"
              >
                <Text fontWeight="medium">{plugin.name}</Text>
                <Text color="fg.subtle">{plugin.version}</Text>
                <Badge colorPalette={plugin.is_enabled ? "green" : "gray"}>
                  {plugin.is_enabled ? "Ativo" : "Inativo"}
                </Badge>
              </HStack>
            ))}
          </Wrap>
        )}
      </Box>
      {groupBySource(data.items).map(({ source, items }) => (
        <Box as="section" key={source}>
          <Heading as="h2" size="sm" mb="3">
            {SOURCES[source] ?? `Plugin ${source}`}
          </Heading>
          <Box
            as="ul"
            listStyleType="none"
            borderWidth="1px"
            rounded="lg"
            overflow="hidden"
            divideY="1px"
          >
            {items.map((item) => (
              <ItemRow key={itemKey(item)} item={item} />
            ))}
          </Box>
        </Box>
      ))}
      {data.items.length === 0 && (
        <EmptyState
          icon={<LuSparkles />}
          title="Nenhuma skill, comando ou agente"
        >
          Cria uma em <Code>.claude/skills/nome/SKILL.md</Code> ou instala um
          plugin com <Code>/plugin</Code> no Claude Code.
        </EmptyState>
      )}
    </Stack>
  );
}
