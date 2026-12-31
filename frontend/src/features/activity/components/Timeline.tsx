import { Box, Grid, Icon, Spinner, Text } from "@chakra-ui/react";
import { memo } from "react";
import type { IconType } from "react-icons";
import {
  LuBot,
  LuCheck,
  LuCircleStop,
  LuLogIn,
  LuLogOut,
  LuMessageSquare,
  LuMinus,
  LuShieldAlert,
  LuSlash,
  LuSparkles,
  LuWrench,
  LuX,
} from "react-icons/lu";
import type { Event } from "@/features/activity/services";
import {
  describeEvent,
  type Step,
  type StepStatus,
} from "@/features/activity/utils";
import { formatDuration, formatTime } from "@/shared/utils/format";

const EVENTS: Record<string, { icon: IconType; label: string }> = {
  SessionStart: { icon: LuLogIn, label: "Sessão iniciada" },
  SessionEnd: { icon: LuLogOut, label: "Sessão terminada" },
  UserPromptSubmit: { icon: LuMessageSquare, label: "Prompt" },
  UserPromptExpansion: { icon: LuSlash, label: "Comando" },
  Stop: { icon: LuCircleStop, label: "Resposta concluída" },
  Interrupt: { icon: LuCircleStop, label: "Interrompido" },
  SubagentStart: { icon: LuBot, label: "Subagente" },
  SubagentStop: { icon: LuBot, label: "Subagente" },
};

function describe(event: Event) {
  if (event.tool_name === "Skill") {
    return { icon: LuSparkles, label: "Skill", detail: event.item };
  }
  const { tool, detail } = describeEvent(event);
  if (event.type === "PermissionRequest") {
    return {
      icon: LuShieldAlert,
      label: "Pedido de autorização",
      detail: detail ?? tool,
    };
  }
  if (tool) return { icon: LuWrench, label: tool, detail };
  const known = EVENTS[event.type] ?? { icon: LuMinus, label: event.type };
  const isSubagent = event.type.startsWith("Subagent");
  return {
    ...known,
    detail: isSubagent ? event.agent_type : detail,
  };
}

function StatusMark({ status }: { status: StepStatus }) {
  switch (status) {
    case "running":
      return <Spinner size="xs" color="brand.solid" aria-label="A correr" />;
    case "done":
      return (
        <Icon color="fg.success" aria-label="Concluído" role="img">
          <LuCheck />
        </Icon>
      );
    case "failed":
      return (
        <Icon color="fg.error" aria-label="Erro" role="img">
          <LuX />
        </Icon>
      );
    case "unknown":
      return (
        <Icon color="fg.subtle" aria-label="Sem resultado" role="img">
          <LuMinus />
        </Icon>
      );
  }
}

function TimelineRow({ step }: { step: Step }) {
  const { event, status, seconds, error } = step;
  const { icon, label, detail } = describe(event);
  const isPrompt = event.type === "UserPromptSubmit";
  return (
    <Grid
      as="li"
      templateColumns="1rem minmax(0, 1fr) auto"
      columnGap="3"
      alignItems="baseline"
      py="2"
      px="2"
      textStyle="sm"
      bg={isPrompt ? "bg.panel" : undefined}
      rounded="md"
      position="relative"
      // The line from this step's icon to the next one
      _before={{
        content: '""',
        position: "absolute",
        insetStart: "4",
        top: "8",
        bottom: "-1.5",
        borderStartWidth: "1px",
      }}
      _last={{ _before: { display: "none" } }}
    >
      <Icon color={isPrompt ? "brand.fg" : "fg.muted"} alignSelf="center">
        {icon({})}
      </Icon>
      <Text fontWeight="medium" truncate title={label}>
        {label}
        {event.agent_id && event.tool_name && (
          <Text as="span" color="fg.subtle" fontWeight="normal">
            {" "}
            ({event.agent_type ?? "subagente"})
          </Text>
        )}
      </Text>
      <Box gridColumn="2 / -1" gridRow="2" minW="0">
        {detail && (
          <Text
            color={isPrompt ? "fg" : "fg.muted"}
            fontFamily={event.tool_name ? "mono" : undefined}
            lineClamp={isPrompt ? 4 : 2}
            overflowWrap="anywhere"
          >
            {detail}
          </Text>
        )}
        {error && (
          <Text color="fg.error" lineClamp={3} overflowWrap="anywhere">
            {error}
          </Text>
        )}
      </Box>
      <Text
        as="span"
        display="inline-flex"
        alignItems="center"
        justifyContent="end"
        gap="2"
        color="fg.subtle"
        fontVariantNumeric="tabular-nums"
      >
        {seconds !== null && formatDuration(seconds)}
        {status && <StatusMark status={status} />}
        <time dateTime={event.created_at}>{formatTime(event.created_at)}</time>
      </Text>
    </Grid>
  );
}

/** Memoised: with hundreds of steps, drawing them again for nothing slows the terminal. */
export const Timeline = memo(function Timeline({ steps }: { steps: Step[] }) {
  return (
    <Box as="ol" listStyleType="none">
      {steps.map((step) => (
        <TimelineRow key={step.event.id} step={step} />
      ))}
    </Box>
  );
});
