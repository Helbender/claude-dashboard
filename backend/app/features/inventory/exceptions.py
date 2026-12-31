from app.core.exceptions import NotFoundError


class ProjectNotFound(NotFoundError):
    message = "Projeto desconhecido"
