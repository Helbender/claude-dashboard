import { createFileRoute } from "@tanstack/react-router";
import { StarterSelect } from "@/features/inventory/components/StarterSelect";
import { NewSessionPage } from "@/features/terminal/pages/NewSessionPage";
import { terminalDirsQuery } from "@/features/terminal/services";

export const Route = createFileRoute("/new")({
  loader: ({ context }) =>
    context.queryClient.ensureQueryData(terminalDirsQuery),
  component: () => (
    <NewSessionPage starter={(props) => <StarterSelect {...props} />} />
  ),
});
