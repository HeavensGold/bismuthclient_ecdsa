"""
Bismuth RPC connection layer for ECDSA client.
JSON over sockets communication with Bismuth nodes.

Adapted from original bismuthclient rpcconnections module.
"""

import json
import socket
import time
import threading

# Logical timeout
LTIMEOUT = 45
# Fixed header length
SLEN = 10

__version__ = '0.1.0'


class Connection:
    """Connection to a Bismuth Node. Handles auto reconnect when needed"""

    __slots__ = ('ipport', 'verbose', 'sdef', 'stats', 'last_activity', 'command_lock', 'raw')

    def __init__(self, ipport, verbose=False, raw=False):
        """
        Initialize connection to Bismuth node.

        Args:
            ipport: Server address as "ip:port" string or (ip, port) tuple
            verbose: Enable verbose logging
            raw: Enable raw packet logging
        """
        self.ipport = ipport
        if ':' in str(ipport):
            ip, port = ipport.split(':')
            self.ipport = (ip, int(port))
        self.verbose = verbose
        self.raw = raw
        self.sdef = None
        self.last_activity = 0
        self.command_lock = threading.Lock()
        self.check_connection()

    def check_connection(self):
        """Check connection state and reconnect if needed."""
        if not self.sdef:
            try:
                if self.verbose:
                    print("Connecting to", self.ipport)
                self.sdef = socket.socket()
                self.sdef.settimeout(LTIMEOUT)
                self.sdef.connect(self.ipport)
                self.last_activity = time.time()
            except Exception as e:
                self.close()
                raise RuntimeError(f"Connection failed: {e}")

    def _send(self, data, slen=SLEN, retry=True):
        """
        Send data to the server.

        Args:
            data: Data to send
            slen: Header length
            retry: Whether to retry on failure

        Returns:
            bool: True if sent successfully
        """
        self.check_connection()
        try:
            self.sdef.settimeout(LTIMEOUT)
            # Make sure the packet is sent in one call
            sdata = str(json.dumps(data))
            message = str(len(sdata)).encode("utf-8").zfill(slen) + sdata.encode("utf-8")
            res = self.sdef.sendall(message)

            if self.raw:
                print("sending raw:")
                print(message)

            self.last_activity = time.time()

            if self.verbose:
                print("send ", data)
            return True

        except Exception as e:
            # Send failed, try to reconnect
            self.close()
            if retry:
                if self.verbose:
                    print(f"Send failed ({e}), trying to reconnect")
                self.check_connection()
                try:
                    self.sdef.settimeout(LTIMEOUT)
                    sdata = str(json.dumps(data))
                    message = str(len(sdata)).encode("utf-8").zfill(slen) + sdata.encode("utf-8")
                    self.sdef.sendall(message)
                    return True
                except Exception as e2:
                    self.close()
                    raise RuntimeError(f"Connection: {e2}")
            else:
                if self.verbose:
                    print(f"Send failed ({e}), not retrying")
                return False

    def _receive(self, slen=SLEN, timeout=LTIMEOUT):
        """
        Wait for an answer from server.

        Args:
            slen: Header length
            timeout: Timeout in seconds

        Returns:
            Decoded JSON response
        """
        self.check_connection()
        self.sdef.settimeout(timeout)

        if self.raw:
            print("getting raw:")

        try:
            # Receive length header
            data = self.sdef.recv(slen)
            if self.raw:
                raw_header = data

            if not data:
                self.close()
                raise RuntimeError("Socket EOF")

            data_length = int(data)

        except socket.timeout as e:
            self.close()
            return ""

        try:
            # Receive the actual data
            chunks = []
            bytes_received = 0

            while bytes_received < data_length:
                chunk = self.sdef.recv(min(data_length - bytes_received, 2048))
                if not chunk:
                    raise RuntimeError("Socket EOF2")
                chunks.append(chunk)
                bytes_received += len(chunk)

            self.last_activity = time.time()

            if self.raw:
                print(raw_header + b''.join(chunks))

            segments = b''.join(chunks).decode("utf-8")
            return json.loads(segments)

        except Exception as e:
            self.close()
            raise RuntimeError(f"Connection: {e}")

    def command(self, command, options=None):
        """
        Send a command and return its result.

        Args:
            command: Command string
            options: List of options to send separately

        Returns:
            Command result
        """
        with self.command_lock:
            try:
                self._send(command)
                if options:
                    for option in options:
                        self._send(option, retry=False)
                ret = self._receive()
                return ret

            except Exception as e:
                # Retry once
                if self.verbose:
                    print(f"Error <{e}> sending command, trying to reconnect")
                self.close()
                self.check_connection()
                self._send(command)
                if options:
                    for option in options:
                        self._send(option, retry=False)
                ret = self._receive()
                return ret

    def close(self):
        """Close the socket connection."""
        if self.sdef:
            try:
                self.sdef.close()
            except Exception:
                pass
            finally:
                self.sdef = None


class ConnectionPool:
    """
    Connection pool for managing multiple Bismuth node connections.
    Provides automatic failover between servers.
    """

    def __init__(self, servers_list, verbose=False):
        """
        Initialize connection pool.

        Args:
            servers_list: List of "ip:port" server addresses
            verbose: Enable verbose logging
        """
        self.servers_list = servers_list or ["127.0.0.1:5658"]
        self.verbose = verbose
        self.current_server = None
        self.connection = None
        self.server_index = 0

    def get_connection(self):
        """
        Get a working connection, with automatic failover.

        Returns:
            Connection: Active connection to a Bismuth node
        """
        if self.connection and self.current_server:
            try:
                # Test current connection
                self.connection.check_connection()
                return self.connection
            except Exception:
                if self.verbose:
                    print(f"Current connection to {self.current_server} failed")
                self.connection = None

        # Try to connect to servers
        for i in range(len(self.servers_list)):
            server = self.servers_list[self.server_index]
            try:
                if self.verbose:
                    print(f"Trying to connect to {server}")
                self.connection = Connection(server, verbose=self.verbose)
                self.current_server = server
                return self.connection

            except Exception as e:
                if self.verbose:
                    print(f"Failed to connect to {server}: {e}")
                self.server_index = (self.server_index + 1) % len(self.servers_list)
                continue

        raise RuntimeError("Could not connect to any server")

    def command(self, command, options=None):
        """
        Execute a command with automatic failover.

        Args:
            command: Command string
            options: Command options

        Returns:
            Command result
        """
        connection = self.get_connection()
        return connection.command(command, options)

    def close(self):
        """Close all connections."""
        if self.connection:
            self.connection.close()
        self.connection = None
        self.current_server = None


if __name__ == "__main__":
    print("RPC Connection module - use as import")