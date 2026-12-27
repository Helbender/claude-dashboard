import { createRouter } from "@tanstack/react-router";
import { queryClient } from "@/lib/queryClient";
import { routeTree } from "@/routeTree.gen";
import { ErrorPage } from "@/shared/pages/ErrorPage";
import { LoadingPage } from "@/shared/pages/LoadingPage";
import { NotFoundPage } from "@/shared/pages/NotFoundPage";

export const router = createRouter({
  routeTree,
  context: { queryClient },
  defaultPreload: "intent",
  // Loaders read from the Query cache, so the router never holds stale data itself
  defaultPreloadStaleTime: 0,
  defaultPendingComponent: LoadingPage,
  defaultErrorComponent: ErrorPage,
  defaultNotFoundComponent: NotFoundPage,
});

declare module "@tanstack/react-router" {
  interface Register {
    router: typeof router;
  }
}
