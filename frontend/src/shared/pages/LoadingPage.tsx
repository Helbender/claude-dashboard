import { Center, Spinner } from "@chakra-ui/react";

export function LoadingPage() {
  return (
    <Center py="20">
      <Spinner size="lg" color="brand.solid" />
    </Center>
  );
}
