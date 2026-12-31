import {
  Box,
  Button,
  Center,
  Flex,
  Spinner,
  Stack,
  Text,
} from "@chakra-ui/react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { lazy, Suspense, useRef, useState, type ReactNode } from "react";
import type { TerminalHandle } from "@/features/terminal/components/TerminalView";
import {
  resumeSession,
  terminalQuery,
  type TerminalRead,
} from "@/features/terminal/services";

const TerminalView = lazy(
  () => import("@/features/terminal/components/TerminalView")
);

interface SessionTerminalProps {
  sessionId: string;
  /** Claude Code moved to another session in this terminal, e.g. on /clear. */
  onSession?: (sessionId: string) => void;
  autoFocus?: boolean;
}

/** The session's `claude`, or how to get it. Leaving the page does not end the process. */
export function SessionTerminal({
  sessionId,
  onSession,
  autoFocus = true,
}: SessionTerminalProps) {
  const queryClient = useQueryClient();
  const query = terminalQuery(sessionId);
  const { data: terminal, error } = useQuery(query);
  // Counts connections: the terminal on screen stays there after it ends, until the next one
  const [connection, setConnection] = useState(0);
  const [hasEnded, setHasEnded] = useState(false);

  const connect = () => {
    setHasEnded(false);
    setConnection((previous) => previous + 1);
  };
  const resume = useMutation({
    mutationFn: (force: boolean) => resumeSession(sessionId, force),
    onSuccess: (running) => {
      queryClient.setQueryData(query.queryKey, running);
      connect();
    },
    onError: () => queryClient.invalidateQueries({ queryKey: query.queryKey }),
  });
  const isRunning = terminal?.status === "running";
  const isEnded = terminal?.status === "ended";

  return (
    <Flex
      as="section"
      aria-label="Terminal"
      direction="column"
      h="full"
      borderWidth="1px"
      rounded="lg"
      overflow="hidden"
      bg="bg.subtle"
    >
      {(error ?? resume.error) && (
        <Text color="fg.error" textStyle="sm" role="alert" px="3" py="1">
          {(error ?? resume.error)?.message}
        </Text>
      )}
      {isRunning || (isEnded && hasEnded) ? (
        <AttachedTerminal
          key={connection}
          sessionId={sessionId}
          onSession={onSession}
          autoFocus={autoFocus}
          onEnd={() => setHasEnded(true)}
          // Still running: only the connection was lost
          reconnect={
            isRunning ? (
              <Button size="xs" colorPalette="brand" onClick={connect}>
                Voltar a ligar
              </Button>
            ) : (
              <Button
                size="xs"
                colorPalette="brand"
                loading={resume.isPending}
                onClick={() => resume.mutate(false)}
              >
                Retomar aqui
              </Button>
            )
          }
        />
      ) : terminal ? (
        <DetachedTerminal
          terminal={terminal}
          isResuming={resume.isPending}
          onResume={resume.mutate}
        />
      ) : (
        !error && <PanelSpinner />
      )}
    </Flex>
  );
}

interface AttachedTerminalProps extends SessionTerminalProps {
  onEnd: () => void;
  /** Button shown once it ends. */
  reconnect: ReactNode;
}

function AttachedTerminal(props: AttachedTerminalProps) {
  const { sessionId, onSession, autoFocus, onEnd, reconnect } = props;
  const view = useRef<TerminalHandle>(null);
  const [ended, setEnded] = useState<{ error: string | null }>();
  return (
    <>
      <Flex align="center" gap="3" px="3" py="1.5" borderBottomWidth="1px">
        <Text
          textStyle="sm"
          color={ended?.error ? "fg.error" : "fg.muted"}
          role="status"
        >
          {ended ? (ended.error ?? "O processo terminou") : "Terminal"}
        </Text>
        <Box ms="auto">
          {ended ? (
            reconnect
          ) : (
            <Button
              size="xs"
              variant="outline"
              colorPalette="red"
              onClick={() => view.current?.close()}
            >
              Fechar processo
            </Button>
          )}
        </Box>
      </Flex>
      <Box flex="1" minH="0">
        <Suspense fallback={<PanelSpinner />}>
          <TerminalView
            ref={view}
            sessionId={sessionId}
            onSession={onSession}
            autoFocus={autoFocus}
            onEnd={(error) => {
              setEnded({ error });
              onEnd();
            }}
          />
        </Suspense>
      </Box>
    </>
  );
}

interface DetachedTerminalProps {
  terminal: TerminalRead;
  isResuming: boolean;
  onResume: (force: boolean) => void;
}

function DetachedTerminal(props: DetachedTerminalProps) {
  const { terminal, isResuming, onResume } = props;
  if (terminal.status === "not_allowed") {
    return (
      <Message>
        <Text color="fg.muted" overflowWrap="anywhere">
          O terminal não pode abrir em {terminal.cwd}. Junta a pasta a
          TERMINAL_DIRS no .env.
        </Text>
      </Message>
    );
  }
  if (terminal.status === "elsewhere") {
    return (
      <Message>
        <Text>Esta sessão está aberta noutra janela</Text>
        <Text color="fg.muted" textStyle="sm">
          Os números e a atividade continuam ao vivo. Fecha-a lá antes de a
          retomares, para não perderes mensagens.
        </Text>
        <Button
          variant="outline"
          colorPalette="gray"
          loading={isResuming}
          onClick={() => onResume(true)}
        >
          Retomar mesmo assim
        </Button>
      </Message>
    );
  }
  return (
    <Message>
      <Text>Esta sessão terminou. A conversa continua de onde ficou.</Text>
      <Button
        colorPalette="brand"
        loading={isResuming}
        onClick={() => onResume(false)}
      >
        Retomar aqui
      </Button>
    </Message>
  );
}

function Message({ children }: { children: ReactNode }) {
  return (
    <Center flex="1" p="4">
      <Stack align="center" gap="3" textAlign="center" maxW="50ch">
        {children}
      </Stack>
    </Center>
  );
}

function PanelSpinner() {
  return (
    <Center h="full">
      <Spinner color="brand.solid" />
    </Center>
  );
}
