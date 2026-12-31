from app.core.exceptions import NotFoundError, PermissionDeniedError


class InvalidHookToken(PermissionDeniedError):
    status_code = 401
    message = "Token do hook em falta ou inválido"


class SessionNotFound(NotFoundError):
    message = "Esta sessão não existe"
