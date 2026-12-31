import type { ProjectStats, SessionStats } from "@/features/stats/services";
import {
  formatCompact,
  formatDuration,
  formatNumber,
  formatUsd,
} from "@/shared/utils/format";

type Row = ProjectStats | SessionStats;

interface Metric {
  label: string;
  value: (row: Row) => number | null;
  format: (value: number) => string;
}

export const METRICS = {
  tools: {
    label: "Ferramentas",
    value: (row) => row.tool_calls,
    format: formatNumber,
  },
  prompts: {
    label: "Prompts",
    value: (row) => row.prompts,
    format: formatNumber,
  },
  duration: {
    label: "Duração",
    value: (row) => row.duration_seconds,
    format: formatDuration,
  },
  output: {
    label: "Tokens de saída",
    value: (row) => row.output_tokens,
    format: formatCompact,
  },
  cost: { label: "Custo", value: (row) => row.cost_usd, format: formatUsd },
} satisfies Record<string, Metric>;

export type MetricId = keyof typeof METRICS;

export const isMetricId = (value: unknown): value is MetricId =>
  typeof value === "string" && Object.hasOwn(METRICS, value);
