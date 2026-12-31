import type { components } from "@/api/schema";
import type { Bar } from "@/shared/components/BarList";
import { formatNumber } from "@/shared/utils/format";

type TokenCounts = Pick<
  components["schemas"]["SessionStats"],
  "input_tokens" | "cache_read_tokens" | "cache_write_tokens"
>;

/** Everything the model read: new input plus what came from or went to the cache. */
export const inputTokens = (row: TokenCounts) =>
  row.input_tokens + row.cache_read_tokens + row.cache_write_tokens;

export function toolBars(tools: components["schemas"]["ToolStats"][]): Bar[] {
  return tools.map(({ name, calls, errors }) => ({
    key: name,
    label: name,
    value: calls,
    text: formatNumber(calls),
    tooltip: `${name}: ${formatNumber(calls)} usos, ${formatNumber(errors)} erros`,
  }));
}
