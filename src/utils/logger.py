"""
Logging configuration for the multi-agent system.
"""

import logging
import sys
from pathlib import Path
from typing import Optional

import structlog


def setup_logger(
    name: str = "multi_agent_system",
    level: str = "INFO",
    log_file: Optional[str] = None,
    json_format: bool = False,
) -> structlog.BoundLogger:
    """
    Setup structured logging for the system.

    Args:
        name: Logger name
        level: Logging level (DEBUG, INFO, WARNING, ERROR)
        log_file: Optional file path for logging
        json_format: Whether to output JSON formatted logs

    Returns:
        Configured structured logger
    """
    # Configure standard logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, level.upper()),
    )

    # Configure structlog
    processors = [
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]

    if json_format:
        processors.append(structlog.processors.JSONRenderer())
    else:
        processors.append(structlog.dev.ConsoleRenderer())

    structlog.configure(
        processors=processors,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    logger = structlog.get_logger(name)

    # Add file handler if specified
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)

        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(getattr(logging, level.upper()))

        if json_format:
            formatter = logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
            )
            file_handler.setFormatter(formatter)

        logging.getLogger(name).addHandler(file_handler)

    return logger


def get_agent_logger(agent_id: str, agent_name: str) -> structlog.BoundLogger:
    """Get a logger configured for a specific agent."""
    logger = structlog.get_logger(f"agent.{agent_name}.{agent_id}")
    return logger.bind(agent_id=agent_id, agent_name=agent_name)
