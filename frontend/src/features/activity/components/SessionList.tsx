import { Box, HStack, Icon, Stack, Text } from "@chakra-ui/react";
import { Link } from "@tanstack/react-router";
import { LuTerminal } from "react-icons/lu";
import { ActivityLine } from "@/features/activity/components/ActivityLine";
import { StateDot } from "@/features/activity/components/StateDot";
import type { Session } from "@/features/activity/services";
import { sessionName } from "@/features/activity/utils";
import { folderName, formatDateTime } from "@/shared/utils/format";

export function SessionList({ sessions }: { sessions: Session[] }) {
  return (
    <Box
      as="ul"
      listStyleType="none"
      borderWidth="1px"
      rounded="lg"
      overflow="hidden"
      divideY="1px"
    >
      {sessions.map((session) => (
        <li key={session.id}>
          <HStack
            asChild
            gap="3"
            px="4"
            py={session.is_active ? "3.5" : "2.5"}
            bg={session.is_active ? "bg.panel" : undefined}
            textStyle="sm"
            transition="background-color 120ms"
            _hover={{ bg: "bg.muted" }}
            _focusVisible={{ outlineOffset: "-2px" }}
          >
            <Link
              to="/sessions/$id"
              params={{ id: session.id }}
              search={({ cwd }) => ({ cwd })}
            >
              <StateDot session={session} />
              <Stack gap="0.5" minW="0">
                <HStack gap="2">
                  <Text
                    fontWeight="medium"
                    truncate
                    title={session.title ?? undefined}
                  >
                    {sessionName(session)}
                  </Text>
                  {session.has_terminal && <TerminalMark />}
                </HStack>
                <ActivityLine session={session} />
              </Stack>
              {session.title && (
                <Text
                  color="fg.muted"
                  ms="auto"
                  flexShrink="0"
                  maxW="12rem"
                  truncate
                  hideBelow="md"
                  title={session.cwd}
                >
                  {folderName(session.cwd)}
                </Text>
              )}
              <Text
                color="fg.muted"
                ms={{ base: "auto", md: session.title ? "0" : "auto" }}
                flexShrink="0"
                fontVariantNumeric="tabular-nums"
              >
                {formatDateTime(session.last_event_at)}
              </Text>
            </Link>
          </HStack>
        </li>
      ))}
    </Box>
  );
}

export function TerminalMark() {
  return (
    <Icon
      role="img"
      aria-label="Terminal aberto"
      color="fg.muted"
      flexShrink="0"
    >
      <LuTerminal />
    </Icon>
  );
}
