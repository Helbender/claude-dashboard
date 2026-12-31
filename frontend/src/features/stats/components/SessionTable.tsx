import { Table, Text } from "@chakra-ui/react";
import { inputTokens } from "@/shared/utils/stats";
import type { SessionStats } from "@/features/stats/services";
import {
  folderName,
  formatCompact,
  formatDateTime,
  formatDuration,
  formatNumber,
  formatUsd,
} from "@/shared/utils/format";

const COLUMNS: { label: string; cell: (row: SessionStats) => string }[] = [
  { label: "Duração", cell: (row) => formatDuration(row.duration_seconds) },
  { label: "Prompts", cell: (row) => formatNumber(row.prompts) },
  { label: "Ferramentas", cell: (row) => formatNumber(row.tool_calls) },
  { label: "Erros", cell: (row) => formatNumber(row.tool_errors) },
  { label: "Entrada", cell: (row) => formatCompact(inputTokens(row)) },
  { label: "Saída", cell: (row) => formatCompact(row.output_tokens) },
  {
    label: "Contexto",
    cell: (row) =>
      row.context_tokens === null ? "–" : formatCompact(row.context_tokens),
  },
  {
    label: "Custo",
    cell: (row) => (row.cost_usd === null ? "–" : formatUsd(row.cost_usd)),
  },
];

export function SessionTable({ sessions }: { sessions: SessionStats[] }) {
  return (
    <Table.ScrollArea>
      <Table.Root size="sm" fontVariantNumeric="tabular-nums">
        <Table.Header>
          <Table.Row bg="transparent">
            <Table.ColumnHeader>Sessão</Table.ColumnHeader>
            {COLUMNS.map((column) => (
              <Table.ColumnHeader key={column.label} textAlign="end">
                {column.label}
              </Table.ColumnHeader>
            ))}
          </Table.Row>
        </Table.Header>
        <Table.Body>
          {sessions.map((row) => (
            <Table.Row key={row.id} bg="transparent">
              <Table.Cell whiteSpace="nowrap">
                {folderName(row.cwd)}
                <Text color="fg.subtle" textStyle="xs">
                  {formatDateTime(row.started_at)}
                  {row.model && `, ${row.model}`}
                </Text>
              </Table.Cell>
              {COLUMNS.map((column) => (
                <Table.Cell
                  key={column.label}
                  textAlign="end"
                  whiteSpace="nowrap"
                >
                  {column.cell(row)}
                </Table.Cell>
              ))}
            </Table.Row>
          ))}
        </Table.Body>
      </Table.Root>
    </Table.ScrollArea>
  );
}
