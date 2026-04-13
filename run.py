#!/usr/bin/env python
"""Run the O-RAN rApp."""

import sys
import uvicorn

from src.utils.config import settings
from src.utils.logger import setup_logging

if __name__ == "__main__":
    # Setup logging
    setup_logging()

    # Run server
    uvicorn.run(
        "src.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
    )
