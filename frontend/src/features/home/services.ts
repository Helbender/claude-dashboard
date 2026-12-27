import { queryOptions } from "@tanstack/react-query";
import { http } from "@/api/http";
import type { components } from "@/api/schema";

// One file per backend feature: fetch functions + queryOptions, typed from the OpenAPI schema
type Health = components["schemas"]["Health"];

export const healthQuery = queryOptions({
  queryKey: ["health"],
  queryFn: () => http<Health>("/health"),
});
