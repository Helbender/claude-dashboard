import { createFileRoute } from "@tanstack/react-router";
import { healthQuery } from "@/features/home/services";
import { HomePage } from "@/features/home/pages/HomePage";

// Routes stay thin: URL, loader, and the page from features/
export const Route = createFileRoute("/")({
  loader: ({ context }) => context.queryClient.ensureQueryData(healthQuery),
  component: HomePage,
});
