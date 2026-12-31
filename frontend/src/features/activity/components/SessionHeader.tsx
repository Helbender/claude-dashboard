import { Heading, HStack, Stack, Text } from "@chakra-ui/react";
import { ActivityLine } from "@/features/activity/components/ActivityLine";
import { StateDot } from "@/features/activity/components/StateDot";
import type { SessionDetail } from "@/features/activity/services";
import {
  questionOf,
  sessionName,
  sessionState,
} from "@/features/activity/utils";
import { StatList } from "@/shared/components/StatList";
import {
  folderName,
  formatCompact,
  formatDuration,
  formatNumber,
  formatPercent,
  formatUsd,
} from "@/shared/utils/format";
import { inputTokens } from "@/shared/utils/stats";

function summarize({ session, stats }: SessionDetail): [string, string][] {
  const { tool_calls, tool_errors, context_tokens, cost_usd } = stats;
  return [
    ["Duração", formatDuration(stats.duration_seconds)],
    ["Prompts", formatNumber(stats.prompts)],
    ["Ferramentas", formatNumber(tool_calls)],
    [
      "Taxa de erro",
      tool_calls ? formatPercent(tool_errors / tool_calls) : "–",
    ],
    ["Entrada", formatCompact(inputTokens(stats))],
    ["Saída", formatCompact(stats.output_tokens)],
    ["Contexto", context_tokens === null ? "–" : formatCompact(context_tokens)],
    [
      "Custo",
      cost_usd !== null
        ? formatUsd(cost_usd)
        : session.is_active
          ? "Ao fechar"
          : "–",
    ],
  ];
}

export function SessionHeader({ detail }: { detail: SessionDetail }) {
  const { session } = detail;
  return (
    <Stack as="header" gap="3">
      <HStack gap="4" wrap="wrap">
        <Heading as="h1" size="xl" lineClamp={2} overflowWrap="anywhere">
          {sessionName(session)}
        </Heading>
        <Text color="fg.muted" textStyle="sm" title={session.cwd}>
          {[session.title && folderName(session.cwd), session.model]
            .filter(Boolean)
            .join(" · ")}
        </Text>
        <StateDot session={session}>
          <Text as="span" textStyle="sm">
            {sessionState(session).label}
          </Text>
        </StateDot>
      </HStack>
      {session.needs_answer && !questionOf(session) && (
        <ActivityLine session={session} />
      )}
      <StatList stats={summarize(detail)} />
    </Stack>
  );
}
