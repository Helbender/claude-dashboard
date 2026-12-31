import { Code, Heading, SkeletonText, Text } from "@chakra-ui/react";
import { useQuery } from "@tanstack/react-query";
import { useMemo } from "react";
import { Timeline } from "@/features/activity/components/Timeline";
import { eventsQuery, type SessionDetail } from "@/features/activity/services";
import { buildTimeline } from "@/features/activity/utils";
import { BarList } from "@/shared/components/BarList";
import { toolBars } from "@/shared/utils/stats";

/** What Claude did in the session: tools used, then every step. */
export function SessionActivity({ detail }: { detail: SessionDetail }) {
  const { session, tools } = detail;
  const { data: events, error } = useQuery(eventsQuery(session.id));
  const isWorking = session.is_active && session.is_working;
  const steps = useMemo(
    () => buildTimeline(events ?? [], isWorking),
    [events, isWorking]
  );

  return (
    <>
      {tools.length > 0 && (
        <section>
          <Heading as="h2" size="sm" mb="2">
            Ferramentas
          </Heading>
          <BarList bars={toolBars(tools)} />
        </section>
      )}
      <section>
        <Heading as="h2" size="sm" mb="2">
          Linha temporal
        </Heading>
        {events?.length === 0 ? (
          <Text color="fg.muted" textStyle="sm">
            Ainda sem eventos. Se não chegarem depois de escreveres ao Claude,
            instala os hooks com <Code>make hooks</Code> e inicia outra sessão.
          </Text>
        ) : events ? (
          <Timeline steps={steps} />
        ) : error ? (
          <Text color="fg.error" textStyle="sm" role="alert">
            {error.message}
          </Text>
        ) : (
          <SkeletonText noOfLines={4} />
        )}
      </section>
    </>
  );
}
