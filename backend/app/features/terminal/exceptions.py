from app.core.exceptions import AppError, NotFoundError, PermissionDeniedError


class TerminalForbidden(PermissionDeniedError):
    message = "O terminal só pode ser aberto a partir do dashboard, nesta máquina"


class FolderNotAllowed(PermissionDeniedError):
    message = "Pasta fora da lista permitida (TERMINAL_DIRS no .env)"


class FolderNotFound(NotFoundError):
    message = "A pasta já não existe"


class CommandNotFound(AppError):
    message = "Comando do Claude Code não encontrado (CLAUDE_COMMAND no .env)"


class PromptNotSupported(AppError):
    message = (
        "Só é possível começar com uma tarefa se CLAUDE_COMMAND for o claude.exe, "
        "e não um ficheiro .cmd ou .bat"
    )


class TerminalNotFound(NotFoundError):
    message = "Esta sessão não tem um terminal aberto"


class SessionOpenElsewhere(AppError):
    status_code = 409
    message = "Esta sessão parece estar aberta noutra janela"
