"""One PortAudio device for a configured name.

Windows lists each device once per audio system (MME, DirectSound, WASAPI, WDM-KS), all under the
same name, so sounddevice refuses a name it would accept elsewhere: "Multiple input devices found".
"""

from contextlib import suppress
import sys
from typing import Any

# DirectSound and MME convert to the rate and channel count asked for.
_HOST_APIS = ("Windows DirectSound", "MME", "Windows WASAPI")


def unambiguous_selector(sd: Any, selector: int | str | None, kind: str) -> int | str | None:
    """*selector*, with the audio system added when Windows lists the named device under several.

    Anything sounddevice already resolves, and a name that fits no device or several different
    ones, comes back unchanged, so sounddevice's own error still reaches the user.
    """
    if sys.platform != "win32" or not isinstance(selector, str):
        return selector

    def find(query: str) -> Any:
        with suppress(ValueError):
            return sd.query_devices(query, kind)

    if find(selector):
        return selector
    for api in _HOST_APIS:
        if find(part := f"{selector} {api}"):  # sounddevice matches words in "<device>, <audio system>"
            return part
        # Two devices contain the name: the one called exactly that.
        exact = find(whole := f"{selector}, {api}")
        if exact and exact["name"].lower() == selector.lower():
            return whole
    return selector
