from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ExternalApiCallCounter:
    geocode: int = 0
    route: int = 0

    def as_dict(self) -> dict[str, int]:
        return {"geocode": self.geocode, "route": self.route}


# Thread-local style: pass counter through services per request
_counter: ExternalApiCallCounter | None = None


def reset_counter() -> ExternalApiCallCounter:
    global _counter
    _counter = ExternalApiCallCounter()
    return _counter


def get_counter() -> ExternalApiCallCounter:
    global _counter
    if _counter is None:
        _counter = ExternalApiCallCounter()
    return _counter
