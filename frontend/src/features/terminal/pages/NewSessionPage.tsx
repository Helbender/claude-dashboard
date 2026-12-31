import {
  Button,
  Code,
  Field,
  Heading,
  NativeSelect,
  Stack,
  Text,
  Textarea,
} from "@chakra-ui/react";
import { useMutation, useSuspenseQuery } from "@tanstack/react-query";
import { useNavigate, useSearch } from "@tanstack/react-router";
import { useState, type KeyboardEvent, type ReactNode } from "react";
import { startSession, terminalDirsQuery } from "@/features/terminal/services";
import { folderName } from "@/shared/utils/format";

export interface StarterProps {
  cwd: string;
  /** Kind and name, e.g. "agent review"; empty for none. */
  value: string;
  onChange: (value: string) => void;
}

interface NewSessionPageProps {
  /** Choice of a skill or agent, from another feature. */
  starter: (props: StarterProps) => ReactNode;
}

/** An agent runs the whole session; a skill or command goes in front of the first message. */
function toTask(starter: string, prompt: string) {
  const [kind, name] = starter.split(" ");
  if (!name) return { prompt };
  if (kind === "agent") return { prompt, agent: name };
  return { prompt: `/${name} ${prompt}` };
}

export function NewSessionPage({
  starter: renderStarter,
}: NewSessionPageProps) {
  const { cwd: project } = useSearch({ from: "/new" });
  const navigate = useNavigate();
  const { data: dirs } = useSuspenseQuery(terminalDirsQuery);
  const [cwd, setCwd] = useState(
    project && dirs.includes(project) ? project : (dirs[0] ?? "")
  );
  const [starter, setStarter] = useState("");
  const [prompt, setPrompt] = useState("");
  const start = useMutation({
    mutationFn: () => startSession({ cwd, ...toTask(starter, prompt) }),
    onSuccess: ({ session_id }) =>
      navigate({
        to: "/sessions/$id",
        params: { id: session_id },
        search: { cwd: project },
      }),
  });
  const submitWithKeys = (event: KeyboardEvent) => {
    if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
      event.preventDefault();
      if (!start.isPending) start.mutate();
    }
  };

  if (!cwd) {
    return (
      <Text>
        Indica em <Code>TERMINAL_DIRS</Code>, no <Code>.env</Code>, as pastas
        onde o terminal pode abrir.
      </Text>
    );
  }
  return (
    <Stack asChild gap="5" maxW="42rem">
      <form
        onSubmit={(event) => {
          event.preventDefault();
          start.mutate();
        }}
      >
        <Heading as="h1" size="xl">
          Nova sessão
        </Heading>
        <Field.Root>
          <Field.Label>Projeto</Field.Label>
          <NativeSelect.Root>
            <NativeSelect.Field
              value={cwd}
              onChange={({ target }) => {
                setCwd(target.value);
                // Its skills and agents may not exist in the other project
                setStarter("");
              }}
            >
              {dirs.map((path) => (
                <option key={path} value={path} title={path}>
                  {folderName(path)}
                </option>
              ))}
            </NativeSelect.Field>
            <NativeSelect.Indicator />
          </NativeSelect.Root>
        </Field.Root>
        {renderStarter({ cwd, value: starter, onChange: setStarter })}
        <Field.Root>
          <Field.Label>Tarefa</Field.Label>
          <Textarea
            autoFocus
            rows={6}
            maxLength={7000}
            value={prompt}
            onChange={({ target }) => setPrompt(target.value)}
            onKeyDown={submitWithKeys}
          />
          <Field.HelperText>
            Opcional: sem tarefa, o terminal abre à espera. Ctrl+Enter começa.
          </Field.HelperText>
        </Field.Root>
        {start.error && (
          <Text color="fg.error" textStyle="sm" role="alert">
            {start.error.message}
          </Text>
        )}
        <Button
          type="submit"
          colorPalette="brand"
          alignSelf="start"
          loading={start.isPending}
        >
          Começar
        </Button>
      </form>
    </Stack>
  );
}
