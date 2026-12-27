import { Button, Heading, Stack, Text } from "@chakra-ui/react";
import { Link } from "@tanstack/react-router";

export function NotFoundPage() {
  return (
    <Stack gap="4" align="center" py="20" textAlign="center">
      <Heading size="2xl">Página não encontrada</Heading>
      <Text color="fg.muted">O endereço não existe ou foi movido.</Text>
      <Button asChild colorPalette="brand">
        <Link to="/">Voltar ao início</Link>
      </Button>
    </Stack>
  );
}
