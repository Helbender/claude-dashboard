import { Box, Code, Heading, HStack, Stack, Text } from "@chakra-ui/react";
import { useSuspenseQuery } from "@tanstack/react-query";
import { useSearch } from "@tanstack/react-router";
import type { ReactNode } from "react";
import { LuActivity } from "react-icons/lu";
import { SessionList } from "@/features/activity/components/SessionList";
import { sessionsQuery } from "@/features/activity/services";
import { groupByState } from "@/features/activity/utils";
import { EmptyState } from "@/shared/components/EmptyState";

/** `newSession` is the button that starts one. */
export function SessionsPage({ newSession }: { newSession: ReactNode }) {
  const { cwd } = useSearch({ from: "/" });
  const { data } = useSuspenseQuery(sessionsQuery);
  const sessions = data.filter((session) => !cwd || session.cwd === cwd);

  return (
    <Stack gap="8">
      <HStack justify="space-between">
        <Heading as="h1" size="xl">
          Sessões
        </Heading>
        <Box hideFrom="md">{newSession}</Box>
      </HStack>
      {sessions.length > 0 ? (
        groupByState(sessions).map((group) => (
          <section key={group.title}>
            <Heading as="h2" size="sm" mb="2">
              {group.title}{" "}
              <Text as="span" color="fg.subtle" fontWeight="normal">
                {group.sessions.length}
              </Text>
            </Heading>
            <SessionList sessions={group.sessions} />
          </section>
        ))
      ) : (
        <EmptyState icon={<LuActivity />} title="Ainda não há sessões">
          Instala os hooks com <Code>make hooks</Code> e inicia uma sessão aqui
          ou noutro terminal. O que o Claude fizer aparece aqui.
        </EmptyState>
      )}
    </Stack>
  );
}
