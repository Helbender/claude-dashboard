import { QueryClient } from "@tanstack/react-query";
import { isNotFound } from "@/api/http";

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: (failures, error) => !isNotFound(error) && failures < 3,
    },
  },
});
