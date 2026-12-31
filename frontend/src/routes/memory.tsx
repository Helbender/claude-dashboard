import { createFileRoute } from "@tanstack/react-router";
import { MemoryPage } from "@/features/inventory/pages/MemoryPage";
import { memoryQuery } from "@/features/inventory/services";

export const Route = createFileRoute("/memory")({
  loaderDeps: ({ search: { cwd } }) => ({ cwd }),
  loader: ({ context, deps }) =>
    context.queryClient.ensureQueryData(memoryQuery(deps.cwd)),
  component: MemoryPage,
});
