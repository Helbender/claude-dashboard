ACTIVE_WINDOW_MINUTES = 30

# Hook events the dashboard listens to. Claude Code ignores `async` on Interrupt, and may exit
# before a background SessionEnd hook finishes: both run in the foreground, with a short limit
# because Claude Code waits for them.
BACKGROUND_EVENTS = (
    "SessionStart",
    "UserPromptSubmit",
    "UserPromptExpansion",
    "PreToolUse",
    "PostToolUse",
    "PostToolUseFailure",
    "PostToolBatch",
    "PermissionRequest",
    "PermissionDenied",
    "SubagentStart",
    "SubagentStop",
    "Stop",
)
FOREGROUND_EVENTS = ("Interrupt", "SessionEnd")
