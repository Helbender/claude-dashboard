import { Container, Flex, Heading } from "@chakra-ui/react";
import { Outlet } from "@tanstack/react-router";
import { ColorModeButton } from "@/components/ui/color-mode";

export function Layout() {
  return (
    <Flex direction="column" minH="100dvh">
      <Flex
        as="header"
        align="center"
        justify="space-between"
        px="6"
        py="3"
        borderBottomWidth="1px"
      >
        <Heading size="md">App</Heading>
        <ColorModeButton />
      </Flex>
      <Container as="main" flex="1" py="8">
        <Outlet />
      </Container>
    </Flex>
  );
}
