import { createFileRoute } from "@tanstack/react-router";
import { isMetricId, type MetricId } from "@/features/stats/metrics";
import { StatsPage } from "@/features/stats/pages/StatsPage";
import { statsQuery } from "@/features/stats/services";

export const Route = createFileRoute("/stats")({
  validateSearch: ({
    metric,
  }: Record<string, unknown>): { metric?: MetricId } =>
    isMetricId(metric) ? { metric } : {},
  loaderDeps: ({ search: { cwd } }) => ({ cwd }),
  loader: ({ context, deps }) =>
    context.queryClient.ensureQueryData(statsQuery(deps.cwd)),
  component: StatsPage,
});
