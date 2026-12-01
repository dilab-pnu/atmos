"""Allow ``python -m atmos_studio`` to invoke the ATMOS CLI."""

from atmos_studio.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
