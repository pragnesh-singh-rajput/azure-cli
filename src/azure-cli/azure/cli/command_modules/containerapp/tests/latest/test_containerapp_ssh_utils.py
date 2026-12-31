# --------------------------------------------------------------------------------------------
# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License. See License.txt in the project root for license information.
# --------------------------------------------------------------------------------------------
import unittest
from unittest import mock

from azure.cli.command_modules.containerapp import _ssh_utils
from azure.cli.command_modules.containerapp._ssh_utils import SSH_EOT_MSG, SSH_INPUT_PREFIX, _send_stdin


class FakeConnection:
    def __init__(self):
        self.is_connected = True
        self.sent = []
        self.disconnect_calls = 0

    def send(self, data):
        self.sent.append(data)

    def disconnect(self):
        self.disconnect_calls += 1
        self.is_connected = False


class SendStdinTest(unittest.TestCase):
    def test_eof_sends_eot_once_and_disconnects_after_grace_period(self):
        connection = FakeConnection()
        inputs = iter([b"l", b"s", b"\n", b"", b"", b""])

        with mock.patch.object(_ssh_utils, "SSH_EOF_GRACE_SECONDS", 0):
            _send_stdin(connection, lambda: next(inputs))

        self.assertEqual(
            [SSH_INPUT_PREFIX + b"l", SSH_INPUT_PREFIX + b"s", SSH_INPUT_PREFIX + b"\n", SSH_EOT_MSG],
            connection.sent,
        )
        self.assertEqual(1, connection.disconnect_calls)
        self.assertFalse(connection.is_connected)

    def test_eof_does_not_disconnect_if_remote_closes_during_grace_period(self):
        connection = FakeConnection()
        inputs = iter([b""])

        def close_during_grace(_seconds):
            connection.is_connected = False

        with mock.patch.object(_ssh_utils.time, "sleep", side_effect=close_during_grace):
            _send_stdin(connection, lambda: next(inputs))

        self.assertEqual([SSH_EOT_MSG], connection.sent)
        self.assertEqual(0, connection.disconnect_calls)

    def test_no_input_sent_after_disconnect(self):
        connection = FakeConnection()
        connection.is_connected = False

        _send_stdin(connection, lambda: self.fail("getch_fn should not be called"))

        self.assertEqual([], connection.sent)


if __name__ == "__main__":
    unittest.main()
