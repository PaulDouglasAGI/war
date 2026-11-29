"""
Umbra Systems — entry point shim.

The pentest engine is at war.pentest.cli.
Use the installed `pentest` command, or:
  python -m war.pentest.cli
"""
from .pentest.cli import main

if __name__ == "__main__":
    main()
