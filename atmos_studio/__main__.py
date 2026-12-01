"""Allow ``python -m atmos_studio`` to invoke the ATMOS CLI."""

from atomic_blender.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
