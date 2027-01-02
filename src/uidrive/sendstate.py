"""`_SendState`: what the send mixins of `Device` declare for the type checker."""

from __future__ import annotations

from typing import TYPE_CHECKING

from uiprobe.device.readstate import _ReadState

if TYPE_CHECKING:
    from uidrive.clipboard import PasteResult
    from uidrive.gestures import DEFAULT_PRESS_MS, DEFAULT_SWIPE_MS
    from uidrive.keys import RefusedKeys
    from uiprobe.errors import UiprobeError
    from uiprobe.model import Element


class _SendState(_ReadState):
    """Where the send mixins of `Device` find what they call on each other."""

    if TYPE_CHECKING:
        # What the send mixins define, for the type checker only (these lines
        # do not run).
        def tap(
            self,
            target: Element | tuple[int, int] | list[int],
            *,
            long: bool = False,
            press_ms: int = DEFAULT_PRESS_MS,
            _send_by: float | None = None,
            _epoch: int | None = None,
        ) -> tuple[int, int]: ...
        def _wheel_scroll(
            self,
            point: tuple[int, int],
            amount: int,
            *,
            _send_by: float | None = None,
            _epoch: int | None = None,
        ) -> tuple[int, int]: ...
        def _wheel_supported(self) -> bool: ...
        def swipe(
            self,
            start: tuple[int, int] | list[int],
            end: tuple[int, int] | list[int],
            *,
            duration_ms: int = DEFAULT_SWIPE_MS,
        ) -> tuple[tuple[int, int], tuple[int, int]]: ...
        def scroll(
            self,
            direction: str,
            *,
            within: Element | None = None,
            duration_ms: int = DEFAULT_SWIPE_MS,
        ) -> tuple[tuple[int, int], tuple[int, int]]: ...
        def scroll_display(
            self, direction: str, *, duration_ms: int = DEFAULT_SWIPE_MS
        ) -> tuple[tuple[int, int], tuple[int, int]]: ...
        def key(
            self,
            name: str,
            *,
            refused: RefusedKeys | None = None,
            _send_by: float | None = None,
            _epoch: int | None = None,
        ) -> str: ...
        def type_text(self, text: str) -> None: ...
        def paste_text(self, text: str, *, package: str | None) -> PasteResult: ...
        def _type_piece(
            self, piece: str, number: int, pieces: int
        ) -> UiprobeError | None: ...
