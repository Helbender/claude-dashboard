import {
  Box,
  HStack,
  NativeSelect,
  SkeletonText,
  Stack,
  Text,
} from "@chakra-ui/react";
import { useQuery } from "@tanstack/react-query";
import {
  Link,
  useNavigate,
  useParams,
  useSearch,
} from "@tanstack/react-router";
import { TerminalMark } from "@/features/activity/components/SessionList";
import { StateDot } from "@/features/activity/components/StateDot";
import { sessionsQuery, type Session } from "@/features/activity/services";
import { listProjects } from "@/features/activity/utils";
import { folderName, formatDateTime } from "@/shared/utils/format";

const ALL = "Todos os projetos";

function useProjects() {
  const { id } = useParams({ strict: false });
  const { data, isPending, isError } = useQuery(sessionsQuery);
  return { projects: listProjects(data ?? [], id), isPending, isError };
}

/** The project filters the current page; a session's page has nothing to filter. */
function useProjectPage() {
  const { id } = useParams({ strict: false });
  return id ? "/" : ".";
}

const linkStyles = (isCurrent: boolean) => ({
  px: "3",
  py: "1.5",
  rounded: "md",
  textStyle: "sm",
  bg: isCurrent ? "bg.muted" : undefined,
  color: isCurrent ? "fg" : "fg.muted",
  _hover: { bg: "bg.muted", color: "fg" },
});

function ProjectLink({ project }: { project?: string }) {
  const { cwd } = useSearch({ from: "__root__" });
  const { id } = useParams({ strict: false });
  const to = useProjectPage();
  const isCurrent = !id && cwd === project;
  return (
    <HStack asChild fontWeight="medium" {...linkStyles(isCurrent)}>
      <Link
        to={to}
        search={(previous) => ({ ...previous, cwd: project })}
        aria-current={isCurrent ? "true" : undefined}
        title={project}
      >
        <Text truncate>{project ? folderName(project) : ALL}</Text>
      </Link>
    </HStack>
  );
}

function SessionLink({ session }: { session: Session }) {
  const { id } = useParams({ strict: false });
  return (
    <HStack asChild {...linkStyles(id === session.id)} ps="5">
      <Link
        to="/sessions/$id"
        params={{ id: session.id }}
        search={({ cwd }) => ({ cwd })}
      >
        <StateDot session={session} />
        <Text
          truncate
          fontVariantNumeric="tabular-nums"
          title={formatDateTime(session.started_at)}
        >
          {session.title ?? formatDateTime(session.started_at)}
        </Text>
        {session.has_terminal && <TerminalMark />}
      </Link>
    </HStack>
  );
}

export function ProjectList() {
  const { projects, isPending, isError } = useProjects();
  return (
    <Box
      as="nav"
      aria-label="Projetos e sessões"
      flex="1"
      minH="0"
      overflowY="auto"
    >
      <Stack as="ul" listStyleType="none" gap="1">
        <li>
          <ProjectLink />
        </li>
        {projects.map(({ cwd, sessions }) => (
          <li key={cwd}>
            <ProjectLink project={cwd} />
            <Stack as="ul" listStyleType="none" gap="0">
              {sessions.map((session) => (
                <li key={session.id}>
                  <SessionLink session={session} />
                </li>
              ))}
            </Stack>
          </li>
        ))}
      </Stack>
      {isPending && <SkeletonText noOfLines={3} px="3" py="2" gap="4" />}
      {isError && projects.length === 0 && (
        <Text px="3" py="2" textStyle="sm" color="fg.error">
          Não foi possível carregar os projetos.
        </Text>
      )}
    </Box>
  );
}

/** The list's stand-in on narrow screens. */
export function ProjectSelect() {
  const { projects, isPending } = useProjects();
  const { cwd } = useSearch({ from: "__root__" });
  const navigate = useNavigate();
  const to = useProjectPage();
  return (
    <NativeSelect.Root size="sm" disabled={isPending}>
      <NativeSelect.Field
        aria-label="Projeto"
        value={cwd ?? ""}
        onChange={({ target: { value } }) =>
          navigate({
            to,
            search: (previous) => ({
              ...previous,
              cwd: value || undefined,
            }),
          })
        }
      >
        <option value="">{ALL}</option>
        {projects.map((project) => (
          <option key={project.cwd} value={project.cwd}>
            {folderName(project.cwd)}
          </option>
        ))}
      </NativeSelect.Field>
      <NativeSelect.Indicator />
    </NativeSelect.Root>
  );
}
