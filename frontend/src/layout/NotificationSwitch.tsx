import { Button, Text } from "@chakra-ui/react";
import { useState } from "react";
import { LuBell } from "react-icons/lu";

/** Asks the browser to allow notifications. Once allowed, the browser is where to stop them. */
export function NotificationSwitch() {
  const [permission, setPermission] = useState(() =>
    "Notification" in window ? Notification.permission : null
  );
  if (permission === "denied") {
    return (
      <Text px="3" textStyle="xs" color="fg.muted">
        Avisos bloqueados nas definições do browser
      </Text>
    );
  }
  if (permission !== "default") return null;
  return (
    <Button
      size="sm"
      variant="ghost"
      colorPalette="gray"
      color="fg.muted"
      justifyContent="start"
      onClick={async () =>
        setPermission(await Notification.requestPermission())
      }
    >
      <LuBell />
      Ativar avisos
    </Button>
  );
}
