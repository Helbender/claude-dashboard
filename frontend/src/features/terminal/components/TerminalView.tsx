import { Box } from "@chakra-ui/react";
import { FitAddon } from "@xterm/addon-fit";
import { Terminal } from "@xterm/xterm";
import "@xterm/xterm/css/xterm.css";
import { useEffect, useEffectEvent, useRef, type Ref } from "react";
import { useImperativeHandle } from "react";
import {
  connectTerminal,
  type TerminalConnection,
} from "@/features/terminal/services";

export interface TerminalHandle {
  close: () => void;
}

interface TerminalViewProps {
  sessionId: string;
  onSession?: (sessionId: string) => void;
  autoFocus?: boolean;
  onEnd: (error: string | null) => void;
  ref?: Ref<TerminalHandle>;
}

/** xterm draws on a canvas-like surface of its own: it needs colours, not CSS variables. */
function themeColors(element: HTMLElement) {
  const styles = getComputedStyle(element);
  const color = (token: string) =>
    styles.getPropertyValue(`--chakra-colors-${token}`).trim();
  return {
    background: color("bg-subtle"),
    foreground: color("fg"),
    cursor: color("brand-solid"),
    selectionBackground: color("brand-muted"),
  };
}

/** Loaded on demand: xterm is heavy. */
export default function TerminalView({
  sessionId,
  onSession,
  autoFocus,
  onEnd,
  ref,
}: TerminalViewProps) {
  const container = useRef<HTMLDivElement>(null);
  const connection = useRef<TerminalConnection>(null);
  const handleSession = useEffectEvent((id: string) => onSession?.(id));
  const handleEnd = useEffectEvent(onEnd);
  const focusFirst = useEffectEvent((terminal: Terminal) => {
    if (autoFocus) terminal.focus();
  });
  useImperativeHandle(ref, () => ({
    close: () => connection.current?.close(),
  }));

  useEffect(() => {
    const element = container.current!;
    const terminal = new Terminal({
      cursorBlink: true,
      fontSize: 13,
      fontFamily: "Cascadia Mono, Menlo, Consolas, monospace",
      theme: themeColors(element),
    });
    const fit = new FitAddon();
    terminal.loadAddon(fit);
    terminal.open(element);
    fit.fit();
    focusFirst(terminal);

    const current = connectTerminal({
      sessionId,
      cols: terminal.cols,
      rows: terminal.rows,
      onOutput: (data) => terminal.write(data),
      onSession: (id) => handleSession(id),
      onEnd: (error) => handleEnd(error),
    });
    connection.current = current;
    terminal.onData(current.write);
    terminal.onResize(({ cols, rows }) => current.resize(cols, rows));
    const observer = new ResizeObserver(() => fit.fit());
    observer.observe(element);

    return () => {
      observer.disconnect();
      current.disconnect();
      terminal.dispose();
    };
  }, [sessionId]);

  return <Box ref={container} h="full" px="3" py="2" />;
}
