import { EmptyState as ChakraEmptyState } from "@chakra-ui/react";
import type { ReactNode } from "react";

interface EmptyStateProps {
  icon: ReactNode;
  title: string;
  children: ReactNode;
}

export function EmptyState({ icon, title, children }: EmptyStateProps) {
  return (
    <ChakraEmptyState.Root>
      <ChakraEmptyState.Content>
        <ChakraEmptyState.Indicator>{icon}</ChakraEmptyState.Indicator>
        <ChakraEmptyState.Title>{title}</ChakraEmptyState.Title>
        <ChakraEmptyState.Description textAlign="center" maxW="60ch">
          {children}
        </ChakraEmptyState.Description>
      </ChakraEmptyState.Content>
    </ChakraEmptyState.Root>
  );
}
