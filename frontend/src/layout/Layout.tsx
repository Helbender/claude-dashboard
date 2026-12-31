import { Box, Button, Flex, Image, Status, Text } from "@chakra-ui/react";
import { Link, Outlet } from "@tanstack/react-router";
import {
  LuActivity,
  LuBrain,
  LuChartBar,
  LuSparkles,
  LuTerminal,
} from "react-icons/lu";
import { useAttention } from "@/features/activity/hooks/useAttention";
import { NotificationSwitch } from "@/layout/NotificationSwitch";
import { ProjectList, ProjectSelect } from "@/layout/ProjectNav";
import { NewSession } from "@/features/terminal/components/NewSession";
import { useLiveUpdates } from "@/shared/hooks/useLiveUpdates";

const PAGES = [
  { to: "/", label: "Sessões", icon: LuActivity },
  { to: "/terminals", label: "Terminais", icon: LuTerminal },
  { to: "/inventory", label: "Skills e agentes", icon: LuSparkles },
  { to: "/memory", label: "Memória", icon: LuBrain },
  { to: "/stats", label: "Estatísticas", icon: LuChartBar },
] as const;

/** Navigation on the left, the page as a panel on top of the frame. */
export function Layout() {
  const isConnected = useLiveUpdates();
  useAttention();
  return (
    <Flex direction={{ base: "column", md: "row" }} h="100dvh" bg="bg.subtle">
      <Flex
        as="header"
        hideFrom="md"
        direction="column"
        gap="2"
        px="3"
        py="2"
        borderBottomWidth="1px"
      >
        <Flex justify="space-between" align="center">
          <Brand />
          <LiveStatus isConnected={isConnected} />
        </Flex>
        <PageNav />
        <ProjectSelect />
      </Flex>
      <Flex
        as="aside"
        hideBelow="md"
        direction="column"
        gap="4"
        w="16rem"
        flexShrink="0"
        px="3"
        py="4"
      >
        <Box px="3">
          <Brand />
        </Box>
        <PageNav />
        <NewSession />
        <ProjectList />
        <NotificationSwitch />
        <Box px="3">
          <LiveStatus isConnected={isConnected} />
        </Box>
      </Flex>
      <Box
        as="main"
        flex="1"
        minW="0"
        minH="0"
        overflowY="auto"
        bg="bg"
        my={{ md: "2" }}
        me={{ md: "2" }}
        rounded={{ md: "xl" }}
        borderWidth={{ md: "1px" }}
        px={{ base: "3", md: "6" }}
        py={{ base: "4", md: "5" }}
      >
        <Outlet />
      </Box>
    </Flex>
  );
}

function Brand() {
  return (
    <Flex align="center" gap="2.5">
      <Image src="/favicon.svg" alt="" boxSize="5" />
      <Text fontWeight="semibold">Claude Dashboard</Text>
    </Flex>
  );
}

function PageNav() {
  return (
    <Flex
      as="nav"
      aria-label="Páginas"
      direction={{ base: "row", md: "column" }}
      gap="0.5"
      overflowX={{ base: "auto", md: "visible" }}
    >
      {PAGES.map(({ to, label, icon: PageIcon }) => (
        <Button
          key={to}
          asChild
          size="sm"
          variant="ghost"
          colorPalette="gray"
          color="fg.muted"
          justifyContent="start"
          px={{ base: "2", md: "3" }}
          _hover={{ bg: "bg.muted", color: "fg" }}
          _currentPage={{
            bg: "bg.muted",
            color: "fg",
            "& svg": { color: "brand.fg" },
          }}
        >
          <Link
            to={to}
            search={({ cwd }) => ({ cwd })}
            activeOptions={{ exact: true, includeSearch: false }}
          >
            <PageIcon />
            {label}
          </Link>
        </Button>
      ))}
    </Flex>
  );
}

function LiveStatus({ isConnected }: { isConnected: boolean }) {
  return (
    <Status.Root
      colorPalette={isConnected ? "green" : "red"}
      textStyle="xs"
      color="fg.muted"
      role="status"
    >
      <Status.Indicator />
      {isConnected ? "Ao vivo" : "Sem ligação à API"}
    </Status.Root>
  );
}
