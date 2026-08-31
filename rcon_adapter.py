"""Minimal Source/CS2 RCON adapter over UDP."""

import random
import socket
import struct
import time
from typing import Optional


class RCONAdapter:
    """Adapter for talking to a CS2 dedicated server RCON endpoint."""

    def __init__(self, host: str, port: int = 29020, timeout: float = 5.0,
                 token: Optional[int] = None) -> None:
        self.host = host
        self.port = port
        self.timeout = timeout
        self.token = token
        self._socket: Optional[socket.socket] = None

    def __enter__(self) -> "RCONAdapter":
        self.connect()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def connect(self) -> None:
        if self._socket is None:
            self._socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self._socket.settimeout(self.timeout)
            self._socket.connect((self.host, self.port))

    def close(self) -> None:
        if self._socket is not None:
            self._socket.close()
            self._socket = None

    def _send_command(self, command: str) -> int:
        assert self._socket is not None
        auth_id = self.token if self.token is not None else random.getrandbits(32)
        payload = command.encode("utf-8")
        packet = struct.pack("<ii", len(payload) + 8, auth_id) + payload
        self._socket.send(packet)
        return auth_id

    def _read_response(self, auth_id: int) -> str:
        assert self._socket is not None
        deadline = time.monotonic() + self.timeout
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("RCON response timed out")
            self._socket.settimeout(remaining)
            data = self._socket.recv(65535)
            if len(data) < 8:
                continue
            length, response_auth = struct.unpack("<ii", data[:8])
            if response_auth != auth_id:
                continue
            body_length = max(0, min(length - 8, len(data) - 8))
            return data[8:8 + body_length].decode("utf-8", "replace")

    def exec(self, command: str) -> str:
        self.connect()
        if self._socket is None:
            raise RuntimeError("RCON adapter is not connected")
        return self._read_response(self._send_command(command))

    def execute(self, command: str) -> str:
        return self.exec(command)

    def send(self, command: str) -> str:
        return self.exec(command)

    def run(self, command: str) -> str:
        return self.exec(command)

    def exec_command(self, command: str) -> str:
        return self.exec(command)

    def execute_command(self, command: str) -> str:
        return self.exec(command)

RconAdapter = RCONAdapter
