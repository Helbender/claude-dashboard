import {
  Box,
  Field,
  Heading,
  NativeSelect,
  SimpleGrid,
  Stack,
  Text,
} from "@chakra-ui/react";
import { useSuspenseQuery } from "@tanstack/react-query";
import { useNavigate, useSearch } from "@tanstack/react-router";
import { LuChartBar } from "react-icons/lu";
import { SessionTable } from "@/features/stats/components/SessionTable";
import { isMetricId, METRICS, type MetricId } from "@/features/stats/metrics";
import {
  statsQuery,
  type ProjectStats,
  type SessionStats,
} from "@/features/stats/services";
import { BarList, type Bar } from "@/shared/components/BarList";
import { EmptyState } from "@/shared/components/EmptyState";
import { StatList } from "@/shared/components/StatList";
import {
  folderName,
  formatCompact,
  formatDateTime,
  formatDuration,
  formatNumber,
  formatPercent,
  formatUsd,
} from "@/shared/utils/format";
import { inputTokens, toolBars } from "@/shared/utils/stats";

const MAX_BARS = 10;

function summarize(projects: ProjectStats[]): [string, string][] {
  const sum = (value: (row: ProjectStats) => number) =>
    projects.reduce((total, row) => total + value(row), 0);
  const calls = sum((row) => row.tool_calls);
  const errors = sum((row) => row.tool_errors);
  const hasCost = projects.some((row) => row.cost_usd !== null);
  return [
    ["Sessões", formatNumber(sum((row) => row.sessions))],
    ["Duração", formatDuration(sum((row) => row.duration_seconds))],
    ["Prompts", formatNumber(sum((row) => row.prompts))],
    ["Ferramentas", formatNumber(calls)],
    ["Taxa de erro", calls ? formatPercent(errors / calls) : "–"],
    ["Tokens de entrada", formatCompact(sum(inputTokens))],
    ["Tokens de saída", formatCompact(sum((row) => row.output_tokens))],
    ["Custo", hasCost ? formatUsd(sum((row) => row.cost_usd ?? 0)) : "–"],
  ];
}

function metricBars<Row extends ProjectStats | SessionStats>(
  rows: Row[],
  metricId: MetricId,
  describe: (row: Row) => Pick<Bar, "key" | "label"> & { name: string }
): Bar[] {
  const metric = METRICS[metricId];
  return rows.slice(0, MAX_BARS).map((row) => {
    const { key, label, name } = describe(row);
    const value = metric.value(row);
    const text = value === null ? "–" : metric.format(value);
    const tooltip = `${name}: ${text}`;
    return { key, label, value: value ?? 0, text, tooltip };
  });
}

export function StatsPage() {
  const { cwd, metric = "tools" } = useSearch({ from: "/stats" });
  const navigate = useNavigate({ from: "/stats" });
  const { data } = useSuspenseQuery(statsQuery(cwd));

  if (data.sessions.length === 0) {
    return (
      <EmptyState icon={<LuChartBar />} title="Ainda não há números">
        As estatísticas aparecem com a primeira sessão registada.
      </EmptyState>
    );
  }
  return (
    <Stack gap="10">
      <Box as="section">
        <Heading as="h1" size="xl" mb="1">
          Estatísticas
        </Heading>
        <Text color="fg.muted" textStyle="sm" maxW="75ch">
          Sessões com atividade nos últimos {data.retention_days} dias. O custo
          só é conhecido depois de a sessão fechar.
        </Text>
        <Box mt="5">
          <StatList stats={summarize(data.projects)} />
        </Box>
      </Box>

      <Box as="section">
        <Field.Root maxW="14rem" mb="5">
          <Field.Label>Comparar por</Field.Label>
          <NativeSelect.Root size="sm">
            <NativeSelect.Field
              value={metric}
              onChange={({ target: { value } }) => {
                if (!isMetricId(value)) return;
                void navigate({ search: (old) => ({ ...old, metric: value }) });
              }}
            >
              {Object.entries(METRICS).map(([id, { label }]) => (
                <option key={id} value={id}>
                  {label}
                </option>
              ))}
            </NativeSelect.Field>
            <NativeSelect.Indicator />
          </NativeSelect.Root>
        </Field.Root>
        <SimpleGrid columns={{ base: 1, lg: 2 }} gap="10">
          <Box>
            <Heading as="h2" size="sm" mb="2">
              Por projeto
            </Heading>
            <BarList
              bars={metricBars(data.projects, metric, (row) => ({
                key: row.cwd,
                label: folderName(row.cwd),
                name: row.cwd,
              }))}
            />
          </Box>
          <Box>
            <Heading as="h2" size="sm" mb="2">
              Por sessão, das mais recentes
            </Heading>
            <BarList
              bars={metricBars(data.sessions, metric, (row) => ({
                key: row.id,
                label: formatDateTime(row.started_at),
                name: `${folderName(row.cwd)}, ${formatDateTime(row.started_at)}`,
              }))}
            />
          </Box>
        </SimpleGrid>
      </Box>

      {data.tools.length > 0 && (
        <Box as="section">
          <Heading as="h2" size="sm" mb="2">
            Ferramentas mais usadas
          </Heading>
          <BarList bars={toolBars(data.tools)} />
        </Box>
      )}

      <Box as="section">
        <Heading as="h2" size="sm" mb="2">
          Sessões em detalhe
        </Heading>
        <SessionTable sessions={data.sessions} />
      </Box>
    </Stack>
  );
}
