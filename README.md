# NagiosStatus - Livestatus Implementation for Nagios

A pure Python implementation of the Livestatus protocol for Nagios, designed to replace mk_livestatus with full Thruk compatibility.

## Features

- **Full Livestatus Protocol Support** - Complete implementation of Livestatus Query Language (LQL)
- **Thruk Compatible** - Works seamlessly with Thruk monitoring interface
- **High Performance** - Async I/O for handling multiple concurrent connections
- **Multiple Transports** - Unix socket and TCP socket support
- **Standard Output Formats** - JSON, CSV, and wrapped_json
- **Zero Dependencies** - Pure Python implementation using standard library

## Supported Tables

- `hosts` - Host objects and their status
- `services` - Service objects and their status
- `hostgroups` - Host group definitions
- `servicegroups` - Service group definitions
- `contacts` - Contact definitions
- `contactgroups` - Contact group definitions
- `downtimes` - Scheduled downtimes
- `comments` - Host and service comments
- `log` - Historical log entries
- `timeperiods` - Time period definitions
- `status` - Nagios core status

## Installation

```bash
pip install -e .
```

## Configuration

Edit `/etc/nagiostatus/nagiostatus.conf`:

```ini
[nagiostatus]
# Nagios status file location
status_file = /var/log/nagios/status.dat

# Nagios objects cache location
objects_file = /var/log/nagios/objects.cache

# Nagios command file location
command_file = /var/log/nagios/rw/nagios.cmd

# Unix socket path
socket_path = /var/log/nagios/rw/live

# TCP listening (optional)
tcp_port = 6557
tcp_address = 127.0.0.1

# Refresh interval (seconds)
refresh_interval = 1
```

## Usage

### Start the daemon

```bash
nagiostatus-daemon --config /etc/nagiostatus/nagiostatus.conf
```

### Query via Unix socket

```bash
echo "GET hosts\nColumns: name state\nOutputFormat: json" | unixcat /var/log/nagios/rw/live
```

### Query via TCP

```bash
echo "GET services\nColumns: host_name description state\nFilter: state = 2\nOutputFormat: json" | nc localhost 6557
```

## Thruk Integration

Configure Thruk to use NagiosStatus by adding to your Thruk configuration:

```
<Component Thruk::Backend>
    <peer>
        name = Nagios
        type = livestatus
        <options>
            peer = /var/log/nagios/rw/live
        </options>
    </peer>
</Component>
```

## Query Examples

### Get all hosts
```
GET hosts
Columns: name address state
OutputFormat: json
```

### Get critical services
```
GET services
Columns: host_name description state plugin_output
Filter: state = 2
OutputFormat: json
```

### Get statistics
```
GET services
Stats: state = 0
Stats: state = 1
Stats: state = 2
Stats: state = 3
```

### Send commands
```
COMMAND [1234567890] ACKNOWLEDGE_SVC_PROBLEM;host1;service1;2;1;1;admin;Acknowledged
```

## Development

### Run tests
```bash
python -m pytest tests/
```

### Project Structure
```
nagiostatus/
├── src/nagiostatus/
│   ├── server.py          # Socket server implementation
│   ├── protocol.py        # LQL protocol parser
│   ├── query_engine.py    # Query processing engine
│   ├── nagios_reader.py   # Nagios status file reader
│   ├── tables.py          # Table definitions
│   ├── formatters.py      # Output formatters
│   └── commands.py        # Command handler
├── config/
│   └── nagiostatus.conf   # Sample configuration
├── tests/                 # Test suite
└── bin/
    └── nagiostatus-daemon # Main daemon script
```

## License

MIT License

## Contributing

Contributions welcome! Please open an issue or submit a pull request.
