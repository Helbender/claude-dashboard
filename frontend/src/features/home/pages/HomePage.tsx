import { Badge, Heading, Stack, Text } from "@chakra-ui/react";
import { useSuspenseQuery } from "@tanstack/react-query";
import { healthQuery } from "@/features/home/services";

// Example page showing the loader + query pattern: replace with the real home
export function HomePage() {
  const { data } = useSuspenseQuery(healthQuery);
  return (
    <Stack gap="4" align="start">
      <Heading size="2xl">web-starter</Heading>
      <Text color="fg.muted">
        API <Badge colorPalette="green">{data.status}</Badge>
      </Text>
    </Stack>
  );
}
