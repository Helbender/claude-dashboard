import { createFileRoute } from "@tanstack/react-router";
import {
  SessionPage,
  type SessionView,
} from "@/features/activity/pages/SessionPage";
import { SessionChanges } from "@/features/changes/components/SessionChanges";
import { SessionInventory } from "@/features/inventory/components/SessionInventory";
import { SessionTerminal } from "@/features/terminal/components/SessionTerminal";

export const Route = createFileRoute("/sessions/$id")({
  validateSearch: ({
    view,
  }: Record<string, unknown>): { view?: SessionView } =>
    view === "changes" ? { view } : {},
  component: SessionRoute,
});

function SessionRoute() {
  const { id } = Route.useParams();
  const navigate = Route.useNavigate();
  return (
    <SessionPage
      key={id}
      id={id}
      terminal={
        <SessionTerminal
          sessionId={id}
          onSession={(next) =>
            navigate({ params: { id: next }, search: true, replace: true })
          }
        />
      }
      changes={<SessionChanges sessionId={id} />}
      inventory={<SessionInventory sessionId={id} />}
    />
  );
}
