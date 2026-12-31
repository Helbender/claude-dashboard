import { Box, Grid, Text } from "@chakra-ui/react";
import { Tooltip } from "@/components/ui/tooltip";

export interface Bar {
  key: string;
  label: string;
  value: number;
  text: string;
  tooltip: string;
}

/** Horizontal bars, one series, value at the end of each. */
export function BarList({ bars }: { bars: Bar[] }) {
  const max = Math.max(...bars.map((bar) => bar.value), 0);
  return (
    <Box as="ul" listStyleType="none">
      {bars.map((bar) => (
        <Tooltip key={bar.key} content={bar.tooltip}>
          <Grid
            as="li"
            templateColumns="minmax(5rem, 9rem) minmax(0, 1fr)"
            gap="3"
            alignItems="center"
            py="1"
            textStyle="sm"
            rounded="sm"
            _hover={{ bg: "bg.muted" }}
          >
            <Text truncate color="fg.muted">
              {bar.label}
            </Text>
            <Box display="flex" alignItems="center" gap="2">
              <Box
                h="2"
                bg="chart"
                roundedRight="sm"
                // The value label keeps its own room at the end of the longest bar
                w={`calc((100% - 6rem) * ${max ? bar.value / max : 0})`}
                minW={bar.value > 0 ? "2px" : "0"}
              />
              <Text fontVariantNumeric="tabular-nums" whiteSpace="nowrap">
                {bar.text}
              </Text>
            </Box>
          </Grid>
        </Tooltip>
      ))}
    </Box>
  );
}
