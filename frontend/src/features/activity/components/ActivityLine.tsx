import { Text } from "@chakra-ui/react";
import type { ReactNode } from "react";
import type { Session } from "@/features/activity/services";
import { describeEvent, questionOf } from "@/features/activity/utils";

/** What the session does now, or what it needs an answer to. */
export function ActivityLine({ session }: { session: Session }) {
  if (!session.activity) return null;
  const question = questionOf(session);
  if (question) return <Line>{question}</Line>;
  const { tool, detail } = describeEvent(session.activity);
  // The latest event is the prompt: no tool yet
  if (!tool) return <Line>A pensar…</Line>;
  return (
    <Line>
      {session.needs_answer ? `Autorizar ${tool}` : tool}
      {detail && (
        <Text as="span" fontFamily="mono" textStyle="xs">
          {" "}
          {detail}
        </Text>
      )}
    </Line>
  );
}

function Line({ children }: { children: ReactNode }) {
  return (
    <Text color="fg.muted" textStyle="sm" truncate>
      {children}
    </Text>
  );
}
