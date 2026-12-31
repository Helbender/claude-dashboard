import { Status } from "@chakra-ui/react";
import type { ReactNode } from "react";
import type { Session } from "@/features/activity/services";
import { sessionState } from "@/features/activity/utils";

interface StateDotProps {
  session: Session;
  /** Next to the dot. Without it the state is only read out. */
  children?: ReactNode;
}

export function StateDot({ session, children }: StateDotProps) {
  const { state, label, palette } = sessionState(session);
  return (
    <Status.Root colorPalette={palette} flexShrink="0">
      <Status.Indicator
        bg={session.is_active ? undefined : "fg.subtle"}
        animation={state === "working" ? "pulse" : undefined}
        role={children ? undefined : "img"}
        aria-label={children ? undefined : label}
        title={label}
      />
      {children}
    </Status.Root>
  );
}
