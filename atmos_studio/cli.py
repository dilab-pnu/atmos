"""CLI entry wrapper delegating to ``atomic_blender.cli``."""

from atomic_blender.cli import *  # noqa: F401, F403
from atomic_blender.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
