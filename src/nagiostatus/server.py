"""Main server implementation for NagiosStatus."""

import asyncio
import logging
import configparser
import argparse
import signal
import os
import sys
from pathlib import Path
from typing import Optional

from .protocol import LQLParser, ProtocolError
from .nagios_reader import NagiosReader
from .tables import TableRegistry
from .query_engine import QueryEngine
from .commands import CommandHandler
from .formatters import format_response, format_error


logger = logging.getLogger(__name__)


class LivestatusServer:
    """Livestatus protocol server."""

    def __init__(self, config_file: str):
        """
        Initialize server.

        Args:
            config_file: Path to configuration file
        """
        self.config_file = config_file
        self.config = self._load_config()

        # Initialize components
        self.nagios_reader = NagiosReader(
            status_file=self.config['status_file'],
            objects_file=self.config['objects_file'],
            refresh_interval=self.config['refresh_interval']
        )

        self.table_registry = TableRegistry(self.nagios_reader)
        self.query_engine = QueryEngine(self.table_registry)
        self.command_handler = CommandHandler(self.config['command_file'])
        self.parser = LQLParser()

        # Server state
        self.unix_server = None
        self.tcp_server = None
        self.running = False
        self.connection_count = 0

    def _load_config(self) -> dict:
        """Load configuration from file."""
        config = configparser.ConfigParser()
        config.read(self.config_file)

        # Get values with defaults
        section = 'nagiostatus'
        return {
            'status_file': config.get(section, 'status_file', fallback='/var/log/nagios/status.dat'),
            'objects_file': config.get(section, 'objects_file', fallback='/var/log/nagios/objects.cache'),
            'command_file': config.get(section, 'command_file', fallback='/var/log/nagios/rw/nagios.cmd'),
            'socket_path': config.get(section, 'socket_path', fallback='/var/log/nagios/rw/live'),
            'socket_mode': config.get(section, 'socket_mode', fallback='0660'),
            'socket_group': config.get(section, 'socket_group', fallback=None),
            'tcp_enabled': config.getboolean(section, 'tcp_enabled', fallback=False),
            'tcp_port': config.getint(section, 'tcp_port', fallback=6557),
            'tcp_address': config.get(section, 'tcp_address', fallback='127.0.0.1'),
            'refresh_interval': config.getint(section, 'refresh_interval', fallback=1),
            'max_connections': config.getint(section, 'max_connections', fallback=100),
            'query_timeout': config.getint(section, 'query_timeout', fallback=30),
            'debug': config.getboolean(section, 'debug', fallback=False),
            'log_file': config.get(section, 'log_file', fallback='/var/log/nagios/nagiostatus.log'),
            'log_level': config.get(section, 'log_level', fallback='INFO'),
        }

    async def handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        """
        Handle a client connection.

        Args:
            reader: Stream reader
            writer: Stream writer
        """
        addr = writer.get_extra_info('peername')
        logger.info(f"Client connected: {addr}")
        self.connection_count += 1

        try:
            while True:
                # Read query (queries end with empty line or EOF)
                query_lines = []
                while True:
                    try:
                        line = await asyncio.wait_for(
                            reader.readline(),
                            timeout=self.config['query_timeout']
                        )
                    except asyncio.TimeoutError:
                        logger.warning(f"Client timeout: {addr}")
                        return

                    if not line:
                        # EOF
                        break

                    line = line.decode('utf-8').rstrip('\r\n')
                    if not line:
                        # Empty line marks end of query
                        break

                    query_lines.append(line)

                if not query_lines:
                    # Client disconnected
                    break

                query_text = '\n'.join(query_lines)
                logger.debug(f"Query from {addr}: {query_text}")

                # Process query
                response = await self.process_query(query_text)

                # Send response
                writer.write(response)
                await writer.drain()

                # Check if connection should be kept alive
                # For now, close after each query (KeepAlive: off by default)
                break

        except Exception as e:
            logger.error(f"Error handling client {addr}: {e}", exc_info=True)
        finally:
            self.connection_count -= 1
            writer.close()
            await writer.wait_closed()
            logger.info(f"Client disconnected: {addr}")

    async def process_query(self, query_text: str) -> bytes:
        """
        Process a query and return response.

        Args:
            query_text: Raw query text

        Returns:
            Formatted response bytes
        """
        try:
            # Parse query
            query = self.parser.parse(query_text)

            if query.command == 'COMMAND':
                # Execute command
                try:
                    self.command_handler.execute(query.command_text)
                    return format_response(
                        [],
                        output_format=query.output_format,
                        response_header=query.response_header
                    )
                except Exception as e:
                    logger.error(f"Command execution failed: {e}")
                    return format_error(
                        f"Command execution failed: {e}",
                        error_code=500,
                        response_header=query.response_header
                    )

            elif query.command == 'GET':
                # Execute query
                try:
                    results = self.query_engine.execute(query)
                    return format_response(
                        results,
                        columns=query.columns if query.columns else None,
                        output_format=query.output_format,
                        response_header=query.response_header
                    )
                except ValueError as e:
                    logger.error(f"Query execution failed: {e}")
                    return format_error(
                        f"Query error: {e}",
                        error_code=404,
                        response_header=query.response_header
                    )

            else:
                return format_error(
                    f"Unknown command: {query.command}",
                    error_code=400,
                    response_header='fixed16'
                )

        except ProtocolError as e:
            logger.error(f"Protocol error: {e}")
            return format_error(
                f"Protocol error: {e}",
                error_code=400,
                response_header='fixed16'
            )
        except Exception as e:
            logger.error(f"Unexpected error: {e}", exc_info=True)
            return format_error(
                f"Internal error: {e}",
                error_code=500,
                response_header='fixed16'
            )

    async def start_unix_server(self):
        """Start Unix socket server."""
        socket_path = Path(self.config['socket_path'])

        # Remove existing socket
        if socket_path.exists():
            socket_path.unlink()

        # Ensure directory exists
        socket_path.parent.mkdir(parents=True, exist_ok=True)

        # Start server
        self.unix_server = await asyncio.start_unix_server(
            self.handle_client,
            path=str(socket_path)
        )

        # Set permissions
        try:
            mode = int(self.config['socket_mode'], 8)
            os.chmod(socket_path, mode)
            logger.info(f"Set socket permissions to {self.config['socket_mode']}")
        except Exception as e:
            logger.warning(f"Failed to set socket permissions: {e}")

        # Set group
        if self.config['socket_group']:
            try:
                import grp
                gid = grp.getgrnam(self.config['socket_group']).gr_gid
                os.chown(socket_path, -1, gid)
                logger.info(f"Set socket group to {self.config['socket_group']}")
            except Exception as e:
                logger.warning(f"Failed to set socket group: {e}")

        logger.info(f"Unix socket server listening on {socket_path}")

    async def start_tcp_server(self):
        """Start TCP server."""
        if not self.config['tcp_enabled']:
            return

        self.tcp_server = await asyncio.start_server(
            self.handle_client,
            host=self.config['tcp_address'],
            port=self.config['tcp_port']
        )

        addr = self.tcp_server.sockets[0].getsockname()
        logger.info(f"TCP server listening on {addr[0]}:{addr[1]}")

    async def run(self):
        """Run the server."""
        logger.info("Starting NagiosStatus server")

        # Initial data load
        logger.info("Loading initial data")
        self.nagios_reader.refresh()

        # Start servers
        await self.start_unix_server()
        await self.start_tcp_server()

        self.running = True

        # Run until stopped
        try:
            if self.tcp_server:
                async with self.tcp_server:
                    await asyncio.gather(
                        self.unix_server.serve_forever(),
                        self.tcp_server.serve_forever()
                    )
            else:
                await self.unix_server.serve_forever()
        except asyncio.CancelledError:
            pass
        finally:
            await self.stop()

    async def stop(self):
        """Stop the server."""
        logger.info("Stopping NagiosStatus server")
        self.running = False

        if self.unix_server:
            self.unix_server.close()
            await self.unix_server.wait_closed()

        if self.tcp_server:
            self.tcp_server.close()
            await self.tcp_server.wait_closed()

        # Remove Unix socket
        socket_path = Path(self.config['socket_path'])
        if socket_path.exists():
            socket_path.unlink()

        logger.info("Server stopped")


def setup_logging(log_file: Optional[str] = None, log_level: str = 'INFO', debug: bool = False):
    """Setup logging configuration."""
    level = logging.DEBUG if debug else getattr(logging, log_level.upper(), logging.INFO)

    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # Setup handlers
    handlers = []

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    handlers.append(console_handler)

    # File handler
    if log_file:
        try:
            log_path = Path(log_file)
            log_path.parent.mkdir(parents=True, exist_ok=True)
            file_handler = logging.FileHandler(log_file)
            file_handler.setFormatter(formatter)
            handlers.append(file_handler)
        except Exception as e:
            print(f"Warning: Failed to setup file logging: {e}")

    # Configure root logger
    logging.basicConfig(
        level=level,
        handlers=handlers
    )


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description='NagiosStatus - Livestatus server for Nagios')
    parser.add_argument(
        '--config',
        '-c',
        default='/etc/nagiostatus/nagiostatus.conf',
        help='Path to configuration file'
    )
    parser.add_argument(
        '--debug',
        '-d',
        action='store_true',
        help='Enable debug mode'
    )

    args = parser.parse_args()

    # Check config file exists
    if not Path(args.config).exists():
        print(f"Error: Configuration file not found: {args.config}")
        print("Please create a configuration file or specify a different path with --config")
        return 1

    # Load config for logging setup
    config = configparser.ConfigParser()
    config.read(args.config)
    section = 'nagiostatus'

    log_file = config.get(section, 'log_file', fallback=None)
    log_level = config.get(section, 'log_level', fallback='INFO')
    debug = args.debug or config.getboolean(section, 'debug', fallback=False)

    # Setup logging
    setup_logging(log_file, log_level, debug)

    # Create server
    server = LivestatusServer(args.config)

    # Setup signal handlers
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    def signal_handler(sig):
        logger.info(f"Received signal {sig}")
        loop.create_task(server.stop())

    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, lambda s=sig: signal_handler(s))

    # Run server
    try:
        loop.run_until_complete(server.run())
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
    finally:
        loop.close()

    return 0


if __name__ == '__main__':
    sys.exit(main())
