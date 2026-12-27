import { Alert, Button, Stack } from "@chakra-ui/react";
import type { ErrorComponentProps } from "@tanstack/react-router";

export function ErrorPage({ error, reset }: ErrorComponentProps) {
  return (
    <Stack gap="4" align="start">
      <Alert.Root status="error">
        <Alert.Indicator />
        <Alert.Title>
          {error instanceof Error ? error.message : "Ocorreu um erro"}
        </Alert.Title>
      </Alert.Root>
      <Button variant="outline" onClick={reset}>
        Tentar de novo
      </Button>
    </Stack>
  );
}
