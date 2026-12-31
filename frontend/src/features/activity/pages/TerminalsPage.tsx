import { Box, Flex, Grid, Heading, Text } from "@chakra-ui/react";
import { useSuspenseQuery } from "@tanstack/react-query";
import { Link, useSearch } from "@tanstack/react-router";
import type { ReactNode } from "react";
import { LuTerminal } from "react-icons/lu";
import { StateDot } from "@/features/activity/components/StateDot";
import { sessionsQuery } from "@/features/activity/services";
import { sessionName } from "@/features/activity/utils";
import { EmptyState } from "@/shared/components/EmptyState";

interface TerminalsPageProps {
  /** Terminal of a session, from another feature. */
  terminal: (sessionId: string) => ReactNode;
}

/** Every open terminal at once. */
export function TerminalsPage({ terminal }: TerminalsPageProps) {
  const { cwd } = useSearch({ from: "/terminals" });
  const { data } = useSuspenseQuery(sessionsQuery);
  const sessions = data
    .filter((session) => session.has_terminal && (!cwd || session.cwd === cwd))
    // The API's order changes with every event, and the terminals would trade places
    .toSorted((a, b) => a.started_at.localeCompare(b.started_at));

  return (
    <Flex direction="column" gap="4" h="full">
      <Heading as="h1" size="xl">
        Terminais
      </Heading>
      {sessions.length === 0 ? (
        <EmptyState icon={<LuTerminal />} title="Nenhum terminal aberto">
          Começa uma sessão nova ou retoma uma na sua página.
        </EmptyState>
      ) : (
        <Grid
          flex="1"
          minH="0"
          gap="4"
          templateColumns="repeat(auto-fit, minmax(min(100%, 30rem), 1fr))"
          autoRows="minmax(20rem, 1fr)"
        >
          {sessions.map((session) => (
            <Flex key={session.id} direction="column" gap="2" minW="0" minH="0">
              <Flex align="center" gap="2" textStyle="sm">
                <StateDot session={session} />
                <Text asChild fontWeight="medium" truncate>
                  <Link
                    to="/sessions/$id"
                    params={{ id: session.id }}
                    search={{ cwd }}
                  >
                    {sessionName(session)}
                  </Link>
                </Text>
              </Flex>
              <Box flex="1" minH="0">
                {terminal(session.id)}
              </Box>
            </Flex>
          ))}
        </Grid>
      )}
    </Flex>
  );
}
