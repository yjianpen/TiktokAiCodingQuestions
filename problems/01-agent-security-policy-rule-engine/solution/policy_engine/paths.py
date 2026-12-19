"""Stage 3: is a path inside a directory once `.`, `..` and extra slashes are resolved?"""

from __future__ import annotations

import posixpath
from typing import Any


def is_under(path: Any, root: str) -> bool | None:
    """True if `path`, normalised, is `root` or inside it. Both are absolute POSIX paths.

    Only the text is normalised, never the file system, so symlinks are not followed.
    Leading slashes are collapsed first: normpath keeps "//etc", which Linux reads as
    "/etc", and keeping it would let "//etc/shadow" slip past a deny rule on "/etc".
    A relative path, or anything that is not a string, can't be resolved without
    knowing the working directory, so the answer is None ("unknown"): the engine
    fails closed on it (PROMPT.md, stage 3).
    """
    if not isinstance(path, str) or not path.startswith("/"):
        return None
    normal = posixpath.normpath("/" + path.lstrip("/"))
    base = posixpath.normpath("/" + root.lstrip("/"))
    return normal == base or normal.startswith(base.rstrip("/") + "/")
