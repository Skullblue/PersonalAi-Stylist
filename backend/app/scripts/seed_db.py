"""Run database seed. Usage: uv run python -m app.scripts.seed_db"""

import asyncio
import sys

from app.seed import seed

if __name__ == "__main__":
    try:
        asyncio.run(seed())
    except Exception as e:
        print(f"Seed failed: {e}", file=sys.stderr)
        sys.exit(1)
