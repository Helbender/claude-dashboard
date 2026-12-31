import type { Event, Session } from "@/features/activity/services";
import { folderName } from "@/shared/utils/format";

export type StepStatus = "running" | "done" | "failed" | "unknown";

/** One line of the timeline: a tool call or subagent (start and end joined), or a single event. */
export interface Step {
  event: Event;
  status: StepStatus | null;
  seconds: number | null;
  error: string | null;
}

const STARTS = new Set(["PreToolUse", "SubagentStart"]);
const ENDS = new Set(["PostToolUse", "PostToolUseFailure", "SubagentStop"]);

const pairKey = (event: Event) =>
  event.tool_use_id ??
  (event.type.startsWith("Subagent") ? event.agent_id : null);

/** `events` come newest first, and so do the steps. */
export function buildTimeline(events: Event[], isWorking: boolean): Step[] {
  const ends = new Map<string, Event>();
  const started = new Set<string>();
  for (const event of events) {
    const key = pairKey(event);
    if (!key) continue;
    if (ENDS.has(event.type)) ends.set(key, event);
    if (STARTS.has(event.type)) started.add(key);
  }

  const steps: Step[] = [];
  for (const event of events) {
    const key = pairKey(event);
    if (STARTS.has(event.type)) {
      const end = key ? ends.get(key) : undefined;
      steps.push({
        event,
        status: stepStatus(end, isWorking),
        seconds: end
          ? (Date.parse(end.created_at) - Date.parse(event.created_at)) / 1000
          : null,
        error: errorOf(end),
      });
    } else if (!ENDS.has(event.type)) {
      steps.push({ event, status: null, seconds: null, error: null });
    } else if (!key || !started.has(key)) {
      // Its start is older than the events we have
      steps.push({
        event,
        status: stepStatus(event, false),
        seconds: null,
        error: errorOf(event),
      });
    }
  }
  return steps;
}

const errorOf = (end: Event | undefined) =>
  end?.type === "PostToolUseFailure" ? end.summary : null;

function stepStatus(end: Event | undefined, isWorking: boolean): StepStatus {
  if (end) return end.type === "PostToolUseFailure" ? "failed" : "done";
  // No end and the turn is over: denied, or interrupted
  return isWorking ? "running" : "unknown";
}

/** Tool (null for a prompt) and what it works on. */
export function describeEvent(event: Event) {
  return {
    // mcp__server__tool
    tool:
      event.tool_name?.replace(/^mcp__/, "").replaceAll("__", " · ") ?? null,
    detail: event.item ?? event.summary,
  };
}

// Tools that ask the user something, rather than ones that need permission
const QUESTIONS: Record<string, string> = {
  AskUserQuestion: "Tem uma pergunta para ti",
  ExitPlanMode: "Tem um plano para aprovares",
};

/** What the session asks, unless it is permission to use a tool. */
export const questionOf = ({ needs_answer, activity }: Session) =>
  needs_answer ? QUESTIONS[activity?.tool_name ?? ""] : undefined;

const STATES = {
  blocked: { label: "Precisa de autorização", palette: "yellow" },
  waiting: { label: "À espera de ti", palette: "green" },
  working: { label: "A trabalhar", palette: "brand" },
  ended: { label: "Terminada", palette: "gray" },
};

export type SessionState = keyof typeof STATES;

export function sessionState(session: Session) {
  const state = stateOf(session);
  const { label, palette } = STATES[state];
  return { state, palette, label: questionOf(session) ?? label };
}

function stateOf(session: Session): SessionState {
  if (!session.is_active) return "ended";
  if (session.needs_answer) return "blocked";
  return session.is_working ? "working" : "waiting";
}

export const sessionName = ({ title, cwd }: Session) =>
  title ?? folderName(cwd);

const GROUPS: { title: string; state: SessionState }[] = [
  { title: "Precisam de resposta", state: "blocked" },
  { title: "À espera de ti", state: "waiting" },
  { title: "A trabalhar", state: "working" },
  { title: "Terminadas", state: "ended" },
];

/** What needs the user comes first. Empty groups are left out. */
export function groupByState(sessions: Session[]) {
  const byState = Map.groupBy(sessions, stateOf);
  return GROUPS.map(({ title, state }) => ({
    title,
    sessions: byState.get(state) ?? [],
  })).filter((group) => group.sessions.length > 0);
}

const RECENT_ENDED = 3;

export interface Project {
  cwd: string;
  sessions: Session[];
}

/** Projects in order of their latest activity, each with its active and latest sessions. */
export function listProjects(
  sessions: Session[],
  currentSession?: string
): Project[] {
  return [...Map.groupBy(sessions, ({ cwd }) => cwd)].map(([cwd, all]) => {
    const ended = all.filter(({ is_active }) => !is_active);
    const shown = new Set(ended.slice(0, RECENT_ENDED));
    return {
      cwd,
      sessions: all.filter(
        (session) =>
          session.is_active ||
          shown.has(session) ||
          session.id === currentSession
      ),
    };
  });
}
