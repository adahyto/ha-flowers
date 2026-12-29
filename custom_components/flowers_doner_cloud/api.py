"""The questions to flowers.doner.cloud and its answer, checked value by value."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from http import HTTPStatus
from typing import Any

from aiohttp import ClientError, ClientSession, ClientTimeout

from .const import URL, VERSION


class FlowersError(Exception):
    """The service did not answer, or not with a list."""


class FlowersBusyError(FlowersError):
    """The service asks to come back later."""


class FlowersKeyError(FlowersError):
    """The key opens no home: turned off, renewed or mistyped."""


@dataclass(frozen=True, slots=True)
class Plant:
    """A plant to see to, or seen to: `refresh` is a change of water, without an amount."""

    plant: int
    name: str
    room: str | None
    do: str
    ml: int | None


@dataclass(frozen=True, slots=True)
class Waiting(Plant):
    """A plant that waits today; late when it was due before today."""

    due: datetime
    late: bool


@dataclass(frozen=True, slots=True)
class Done(Plant):
    """A plant ticked in Home Assistant in the last day; the event takes it back."""

    event: int
    at: datetime


@dataclass(frozen=True, slots=True)
class Home:
    """The list of one home."""

    name: str
    waiting: tuple[Waiting, ...]
    done: tuple[Done, ...]
    next: datetime | None


def _id(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"Not an id: {value!r}")
    return value


def _text(value: Any) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Not a name: {value!r}")
    return value.strip()


def _time(value: Any) -> datetime:
    if not isinstance(value, str):
        raise TypeError(f"Not a time: {value!r}")
    moment = datetime.fromisoformat(value)
    if moment.tzinfo is None:
        raise ValueError(f"A time without a zone: {value!r}")
    return moment


def _plant(row: Any) -> dict[str, Any]:
    if row["do"] not in ("water", "refresh"):
        raise ValueError(f"Not known what to do: {row['do']!r}")
    ml = row.get("ml")
    return {
        "plant": _id(row["plant"]),
        "name": _text(row["name"]),
        "room": _text(row["room"]) if row.get("room") else None,
        "do": row["do"],
        "ml": _id(ml) if ml is not None else None,
    }


def parse(answer: Any) -> Home:
    """Read the answer. A row that makes no sense spoils all of it: a plant left out in silence dries out."""
    try:
        upcoming = answer.get("next")
        return Home(
            name=_text(answer["home"]),
            waiting=tuple(
                Waiting(**_plant(row), due=_time(row["due"]), late=row["late"] is True)
                for row in answer["waiting"]
            ),
            done=tuple(
                Done(**_plant(row), event=_id(row["event"]), at=_time(row["at"]))
                for row in answer["done"]
            ),
            next=_time(upcoming) if upcoming is not None else None,
        )
    except (AttributeError, KeyError, TypeError, ValueError) as error:
        raise FlowersError(f"The answer is not a list of plants: {error!r}") from error


async def ask(
    session: ClientSession, key: str, language: str, change: dict[str, list[int]] | None = None
) -> Home:
    """Read the list, or change it: `done` with plants, `undo` with events. The answer is the list after that."""
    try:
        async with session.request(
            "POST" if change else "GET",
            URL,
            params={"lang": "pl" if language.startswith("pl") else "en"},
            headers={
                "Authorization": f"Bearer {key}",
                "User-Agent": f"ha-flowers/{VERSION}",
                "Accept": "application/json",
            },
            json=change,
            timeout=ClientTimeout(total=20),
            allow_redirects=False,
        ) as response:
            if response.status == HTTPStatus.UNAUTHORIZED:
                raise FlowersKeyError("The key opens no home")
            if response.status in (HTTPStatus.TOO_MANY_REQUESTS, HTTPStatus.SERVICE_UNAVAILABLE):
                raise FlowersBusyError(f"The service is busy ({response.status})")
            if response.status != HTTPStatus.OK:
                raise FlowersError(f"The service answered {response.status}")
            answer = await response.json()
    except (ClientError, TimeoutError, ValueError) as error:
        raise FlowersError(f"No answer from the service: {error!r}") from error
    return parse(answer)
