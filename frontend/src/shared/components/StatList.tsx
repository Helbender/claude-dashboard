import { Box, Flex, Text } from "@chakra-ui/react";

/** Headline numbers, side by side. */
export function StatList({
  stats,
}: {
  stats: [label: string, value: string][];
}) {
  return (
    <Flex
      as="dl"
      wrap="wrap"
      columnGap="8"
      rowGap="3"
      px="4"
      py="3"
      bg="bg.panel"
      rounded="lg"
    >
      {stats.map(([label, value]) => (
        <Box key={label}>
          <Text as="dt" color="fg.muted" textStyle="xs">
            {label}
          </Text>
          <Text
            as="dd"
            textStyle="md"
            fontWeight="semibold"
            fontVariantNumeric="tabular-nums"
          >
            {value}
          </Text>
        </Box>
      ))}
    </Flex>
  );
}
