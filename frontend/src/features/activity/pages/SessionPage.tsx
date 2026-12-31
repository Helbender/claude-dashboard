import {
  Box,
  Button,
  Flex,
  Grid,
  SkeletonText,
  Stack,
  Text,
} from "@chakra-ui/react";
import { useQuery } from "@tanstack/react-query";
import { Link, useSearch } from "@tanstack/react-router";
import type { ReactNode } from "react";
import { LuActivity } from "react-icons/lu";
import { isNotFound } from "@/api/http";
import { SessionActivity } from "@/features/activity/components/SessionActivity";
import { SessionHeader } from "@/features/activity/components/SessionHeader";
import { sessionQuery } from "@/features/activity/services";
import { EmptyState } from "@/shared/components/EmptyState";

/** What covers the terminal. */
export type SessionView = "changes";

const VIEWS: { view?: SessionView; label: string }[] = [
  { view: undefined, label: "Terminal" },
  { view: "changes", label: "Alterações" },
];

interface SessionPageProps {
  id: string;
  // From other features; the route puts them together
  terminal: ReactNode;
  changes: ReactNode;
  inventory: ReactNode;
}

/** Everything about one session on one screen. */
export function SessionPage(props: SessionPageProps) {
  const { id, terminal, changes, inventory } = props;
  const { view } = useSearch({ from: "/sessions/$id" });
  const { data: detail, error } = useQuery(sessionQuery(id));
  if (isNotFound(error)) {
    return (
      <EmptyState icon={<LuActivity />} title="Esta sessão não existe">
        Pode ter sido apagada por estar há muito tempo sem atividade.
      </EmptyState>
    );
  }
  return (
    <Grid
      templateColumns={{ base: "minmax(0, 1fr)", lg: "minmax(0, 1fr) 21rem" }}
      gap="6"
      h={{ lg: "full" }}
    >
      <Flex direction="column" gap="4" minH="0">
        {detail ? (
          <SessionHeader detail={detail} />
        ) : error ? (
          <Text color="fg.error" role="alert">
            {error.message}
          </Text>
        ) : (
          <SkeletonText noOfLines={3} />
        )}
        <ViewLinks current={view} />
        <Box
          flex="1"
          h={{ base: "60dvh", lg: "auto" }}
          minH={{ base: "60dvh", lg: "0" }}
          position="relative"
        >
          {/* Covered, not hidden: without a size it would resize Claude's screen */}
          <Box h="full" inert={view === "changes"}>
            {terminal}
          </Box>
          {view === "changes" && (
            <Box position="absolute" inset="0" bg="bg" overflowY="auto">
              {changes}
            </Box>
          )}
        </Box>
      </Flex>
      {detail && (
        <Stack
          as="aside"
          aria-label="Atividade da sessão"
          gap="5"
          minH="0"
          overflowY={{ lg: "auto" }}
          pe={{ lg: "2" }}
          css={{ "& > section + section": { borderTopWidth: "1px", pt: "5" } }}
        >
          {inventory}
          <SessionActivity detail={detail} />
        </Stack>
      )}
    </Grid>
  );
}

function ViewLinks({ current }: { current?: SessionView }) {
  return (
    <Flex as="nav" aria-label="Vista da sessão" gap="1">
      {VIEWS.map(({ view, label }) => (
        <Button
          key={label}
          asChild
          size="xs"
          variant="ghost"
          bg={view === current ? "bg.muted" : undefined}
          colorPalette="gray"
        >
          <Link
            from="/sessions/$id"
            to="."
            search={({ cwd }) => ({ cwd, view })}
            replace
            aria-current={view === current ? "true" : undefined}
          >
            {label}
          </Link>
        </Button>
      ))}
    </Flex>
  );
}
