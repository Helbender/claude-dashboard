import { Field, NativeSelect } from "@chakra-ui/react";
import { useQuery } from "@tanstack/react-query";
import {
  inventoryQuery,
  type InventoryItem,
} from "@/features/inventory/services";
import { itemKey, itemLabel } from "@/features/inventory/utils";

interface StarterSelectProps {
  cwd: string;
  /** An `itemKey`; empty for none. */
  value: string;
  onChange: (value: string) => void;
}

/** Skill, command or agent to start a session with. */
export function StarterSelect({ cwd, value, onChange }: StarterSelectProps) {
  const { data, error } = useQuery(inventoryQuery(cwd));
  // The same item can exist in the project and in the user's folder
  const items = [
    ...new Map(data?.items.map((item) => [itemKey(item), item])).values(),
  ].toSorted((a, b) => b.uses - a.uses || a.name.localeCompare(b.name));
  return (
    <Field.Root invalid={!!error}>
      <Field.Label>Skill ou agente</Field.Label>
      <NativeSelect.Root>
        <NativeSelect.Field
          value={value}
          onChange={({ target }) => onChange(target.value)}
        >
          <option value="">Nenhum</option>
          <Options
            label="Skills e comandos"
            items={items.filter(({ kind }) => kind !== "agent")}
          />
          <Options
            label="Agentes"
            items={items.filter(({ kind }) => kind === "agent")}
          />
        </NativeSelect.Field>
        <NativeSelect.Indicator />
      </NativeSelect.Root>
      <Field.ErrorText>{error?.message}</Field.ErrorText>
    </Field.Root>
  );
}

function Options({ label, items }: { label: string; items: InventoryItem[] }) {
  if (items.length === 0) return null;
  return (
    <optgroup label={label}>
      {items.map((item) => (
        <option key={itemKey(item)} value={itemKey(item)}>
          {itemLabel(item)}
        </option>
      ))}
    </optgroup>
  );
}
