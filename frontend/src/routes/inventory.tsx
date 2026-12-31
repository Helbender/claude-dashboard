import { createFileRoute } from "@tanstack/react-router";
import { InventoryPage } from "@/features/inventory/pages/InventoryPage";
import { inventoryQuery } from "@/features/inventory/services";

export const Route = createFileRoute("/inventory")({
  loaderDeps: ({ search: { cwd } }) => ({ cwd }),
  loader: ({ context, deps }) =>
    context.queryClient.ensureQueryData(inventoryQuery(deps.cwd)),
  component: InventoryPage,
});
