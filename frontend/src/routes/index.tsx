import { createFileRoute } from "@tanstack/react-router";
import { SessionsPage } from "@/features/activity/pages/SessionsPage";
import { sessionsQuery } from "@/features/activity/services";
import { NewSession } from "@/features/terminal/components/NewSession";

export const Route = createFileRoute("/")({
  loader: ({ context }) => context.queryClient.ensureQueryData(sessionsQuery),
  component: () => <SessionsPage newSession={<NewSession />} />,
});
