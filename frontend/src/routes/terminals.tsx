import { createFileRoute } from "@tanstack/react-router";
import { TerminalsPage } from "@/features/activity/pages/TerminalsPage";
import { sessionsQuery } from "@/features/activity/services";
import { SessionTerminal } from "@/features/terminal/components/SessionTerminal";

export const Route = createFileRoute("/terminals")({
  loader: ({ context }) => context.queryClient.ensureQueryData(sessionsQuery),
  component: () => (
    <TerminalsPage
      terminal={(id) => <SessionTerminal sessionId={id} autoFocus={false} />}
    />
  ),
});
