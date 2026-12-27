from collections.abc import Callable
from contextlib import AbstractContextManager

# The `max_queries` fixture: `with max_queries(2) as statements: ...`
MaxQueries = Callable[[int], AbstractContextManager[list[str]]]
