"""Tests for GeoMonitor CLI error handling."""

from unittest.mock import patch

import requests
from main import run


class TestErrorHandling:

    @patch("main.get_events")
    def test_handles_timeout_without_crashing(
        self, mock_get_events, capsys
    ):
        mock_get_events.side_effect = (
            requests.exceptions.Timeout("Request timed out")
        )

        run(["events"])

        captured = capsys.readouterr()

        assert "timed out" in captured.out.lower()
        mock_get_events.assert_called_once()

    @patch("main.get_events")
    def test_handles_connection_error_without_crashing(
        self, mock_get_events, capsys
    ):
        mock_get_events.side_effect = (
            requests.exceptions.ConnectionError("Connection failed")
        )

        run(["events"])

        captured = capsys.readouterr()

        assert "could not connect" in captured.out.lower()
        mock_get_events.assert_called_once()

    @patch("main.get_events")
    def test_handles_http_error_without_crashing(
        self, mock_get_events, capsys
    ):
        mock_get_events.side_effect = (
            requests.exceptions.HTTPError("500 Server Error")
        )

        run(["events"])

        captured = capsys.readouterr()

        assert "error" in captured.out.lower()
        assert "500" in captured.out
        mock_get_events.assert_called_once()