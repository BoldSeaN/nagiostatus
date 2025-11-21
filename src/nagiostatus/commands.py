"""Command handler for executing Nagios commands."""

import os
import time
import logging
from pathlib import Path
from typing import Optional


logger = logging.getLogger(__name__)


class CommandHandler:
    """Handles execution of Nagios commands."""

    def __init__(self, command_file: str):
        """
        Initialize command handler.

        Args:
            command_file: Path to Nagios command pipe
        """
        self.command_file = Path(command_file)

    def execute(self, command_text: str) -> bool:
        """
        Execute a Nagios command.

        Args:
            command_text: Command text (with or without timestamp)

        Returns:
            True if command was written successfully

        Raises:
            IOError: If command file is not accessible
        """
        # Parse command
        if not command_text:
            raise ValueError("Empty command")

        # Ensure command has timestamp
        # Format: [timestamp] COMMAND;args
        if not command_text.startswith('['):
            # Add current timestamp
            timestamp = int(time.time())
            command_text = f"[{timestamp}] {command_text}"

        # Validate command file exists and is a pipe
        if not self.command_file.exists():
            raise IOError(f"Command file does not exist: {self.command_file}")

        # Write command to pipe
        try:
            with open(self.command_file, 'w') as f:
                f.write(command_text + '\n')
            logger.info(f"Executed command: {command_text}")
            return True
        except Exception as e:
            logger.error(f"Failed to write command: {e}")
            raise IOError(f"Failed to write to command file: {e}")

    def validate_command(self, command_text: str) -> bool:
        """
        Validate a command without executing it.

        Args:
            command_text: Command text to validate

        Returns:
            True if command appears valid
        """
        # Basic validation
        if not command_text:
            return False

        # Remove timestamp if present
        cmd = command_text
        if cmd.startswith('['):
            try:
                end_bracket = cmd.index(']')
                cmd = cmd[end_bracket+1:].strip()
            except ValueError:
                return False

        # Command should have a name
        if not cmd:
            return False

        return True


# Common Nagios command templates
COMMANDS = {
    'ACKNOWLEDGE_HOST_PROBLEM': '[{timestamp}] ACKNOWLEDGE_HOST_PROBLEM;{host_name};{sticky};{notify};{persistent};{author};{comment}',
    'ACKNOWLEDGE_SVC_PROBLEM': '[{timestamp}] ACKNOWLEDGE_SVC_PROBLEM;{host_name};{service_description};{sticky};{notify};{persistent};{author};{comment}',
    'ADD_HOST_COMMENT': '[{timestamp}] ADD_HOST_COMMENT;{host_name};{persistent};{author};{comment}',
    'ADD_SVC_COMMENT': '[{timestamp}] ADD_SVC_COMMENT;{host_name};{service_description};{persistent};{author};{comment}',
    'DEL_HOST_COMMENT': '[{timestamp}] DEL_HOST_COMMENT;{comment_id}',
    'DEL_SVC_COMMENT': '[{timestamp}] DEL_SVC_COMMENT;{comment_id}',
    'SCHEDULE_HOST_DOWNTIME': '[{timestamp}] SCHEDULE_HOST_DOWNTIME;{host_name};{start_time};{end_time};{fixed};{trigger_id};{duration};{author};{comment}',
    'SCHEDULE_SVC_DOWNTIME': '[{timestamp}] SCHEDULE_SVC_DOWNTIME;{host_name};{service_description};{start_time};{end_time};{fixed};{trigger_id};{duration};{author};{comment}',
    'DEL_HOST_DOWNTIME': '[{timestamp}] DEL_HOST_DOWNTIME;{downtime_id}',
    'DEL_SVC_DOWNTIME': '[{timestamp}] DEL_SVC_DOWNTIME;{downtime_id}',
    'ENABLE_HOST_NOTIFICATIONS': '[{timestamp}] ENABLE_HOST_NOTIFICATIONS;{host_name}',
    'DISABLE_HOST_NOTIFICATIONS': '[{timestamp}] DISABLE_HOST_NOTIFICATIONS;{host_name}',
    'ENABLE_SVC_NOTIFICATIONS': '[{timestamp}] ENABLE_SVC_NOTIFICATIONS;{host_name};{service_description}',
    'DISABLE_SVC_NOTIFICATIONS': '[{timestamp}] DISABLE_SVC_NOTIFICATIONS;{host_name};{service_description}',
    'ENABLE_HOST_CHECK': '[{timestamp}] ENABLE_HOST_CHECK;{host_name}',
    'DISABLE_HOST_CHECK': '[{timestamp}] DISABLE_HOST_CHECK;{host_name}',
    'ENABLE_SVC_CHECK': '[{timestamp}] ENABLE_SVC_CHECK;{host_name};{service_description}',
    'DISABLE_SVC_CHECK': '[{timestamp}] DISABLE_SVC_CHECK;{host_name};{service_description}',
    'SCHEDULE_FORCED_HOST_CHECK': '[{timestamp}] SCHEDULE_FORCED_HOST_CHECK;{host_name};{check_time}',
    'SCHEDULE_FORCED_SVC_CHECK': '[{timestamp}] SCHEDULE_FORCED_SVC_CHECK;{host_name};{service_description};{check_time}',
    'PROCESS_HOST_CHECK_RESULT': '[{timestamp}] PROCESS_HOST_CHECK_RESULT;{host_name};{status_code};{plugin_output}',
    'PROCESS_SERVICE_CHECK_RESULT': '[{timestamp}] PROCESS_SERVICE_CHECK_RESULT;{host_name};{service_description};{status_code};{plugin_output}',
    'ENABLE_NOTIFICATIONS': '[{timestamp}] ENABLE_NOTIFICATIONS',
    'DISABLE_NOTIFICATIONS': '[{timestamp}] DISABLE_NOTIFICATIONS',
}


def build_command(command_name: str, **kwargs) -> str:
    """
    Build a Nagios command from template.

    Args:
        command_name: Name of command
        **kwargs: Command parameters

    Returns:
        Formatted command string

    Raises:
        ValueError: If command name is unknown
    """
    if command_name not in COMMANDS:
        raise ValueError(f"Unknown command: {command_name}")

    template = COMMANDS[command_name]

    # Add timestamp if not provided
    if 'timestamp' not in kwargs:
        kwargs['timestamp'] = int(time.time())

    try:
        return template.format(**kwargs)
    except KeyError as e:
        raise ValueError(f"Missing required parameter: {e}")
