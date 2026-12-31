import { Box, Code, Heading, HStack, Stack, Text } from "@chakra-ui/react";
import { useSuspenseQuery } from "@tanstack/react-query";
import { useSearch } from "@tanstack/react-router";
import { LuBrain } from "react-icons/lu";
import { memoryQuery, type MemoryFile } from "@/features/inventory/services";
import { EmptyState } from "@/shared/components/EmptyState";
import { formatNumber } from "@/shared/utils/format";

const SOURCES: Record<MemoryFile["source"], string> = {
  project: "Instruções deste projeto",
  claude: "Notas que o Claude guardou sobre o projeto",
  user: "Tuas, em todos os projetos",
};

/** Read only: what Claude knows before the first message. */
export function MemoryPage() {
  const { cwd } = useSearch({ from: "/memory" });
  const { data } = useSuspenseQuery(memoryQuery(cwd));
  return (
    <Stack gap="8">
      <Box>
        <Heading as="h1" size="xl" mb="1">
          Memória
        </Heading>
        {!cwd && (
          <Text color="fg.muted" textStyle="sm">
            Escolhe um projeto para veres também as instruções e as notas dele.
          </Text>
        )}
      </Box>
      {[...Map.groupBy(data, ({ source }) => source)].map(([source, files]) => (
        <section key={source}>
          <Heading as="h2" size="sm" mb="3">
            {SOURCES[source]}
          </Heading>
          <Box borderWidth="1px" rounded="lg" overflow="hidden" divideY="1px">
            {files.map((file) => (
              <MemoryRow key={file.path} file={file} />
            ))}
          </Box>
        </section>
      ))}
      {data.length === 0 && (
        <EmptyState icon={<LuBrain />} title="Ainda não há memória">
          Escreve instruções num <Code>CLAUDE.md</Code>, ou cria um com{" "}
          <Code>/init</Code> no Claude Code.
        </EmptyState>
      )}
    </Stack>
  );
}

function MemoryRow({ file }: { file: MemoryFile }) {
  return (
    <details>
      <HStack
        as="summary"
        px="4"
        py="2.5"
        gap="3"
        cursor="pointer"
        textStyle="sm"
        _hover={{ bg: "bg.muted" }}
      >
        <Text fontFamily="mono" truncate title={file.path}>
          {file.path}
        </Text>
        <Text color="fg.muted" ms="auto" flexShrink="0">
          {formatNumber(file.text.split("\n").length)} linhas
        </Text>
      </HStack>
      <Box
        px="4"
        py="3"
        bg="bg.subtle"
        whiteSpace="pre-wrap"
        overflowWrap="anywhere"
        fontFamily="mono"
        textStyle="xs"
      >
        {file.text}
        {file.is_cut && "\n… cortado"}
      </Box>
    </details>
  );
}
