"""Domínio: a tarefa e a lista que garante as regras (R2, R3)."""
from dataclasses import asdict, dataclass

MAX_TITLE = 120


class InvalidTask(ValueError):
    """Pedido de tarefa que viola uma regra do domínio. `code` vai para a resposta."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class Task:
    id: int
    title: str
    done: bool = False

    def to_dict(self):
        return asdict(self)


class TaskList:
    def __init__(self):
        self._tasks = []

    def add(self, title):
        if not isinstance(title, str) or not title.strip():
            raise InvalidTask("title_required")
        title = title.strip()
        if len(title) > MAX_TITLE:
            raise InvalidTask("title_too_long")
        task = Task(id=len(self._tasks) + 1, title=title)
        self._tasks.append(task)
        return task

    def all(self):
        return list(self._tasks)
