import type { QueryClient } from "@tanstack/react-query";
import { createRootRouteWithContext } from "@tanstack/react-router";
import { Toaster } from "@/components/ui/toaster";
import { Layout } from "@/layout/Layout";

interface RootSearch {
  /** Selected project; none means all of them. */
  cwd?: string;
}

export const Route = createRootRouteWithContext<{ queryClient: QueryClient }>()(
  {
    validateSearch: ({ cwd }: Record<string, unknown>): RootSearch =>
      typeof cwd === "string" ? { cwd } : {},
    component: () => (
      <>
        <Layout />
        <Toaster />
      </>
    ),
  }
);
