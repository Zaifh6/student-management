"""Entry point for gunicorn (production) and `flask run` (development)."""

import os

if os.environ.get("APPLICATIONINSIGHTS_CONNECTION_STRING"):
    # Sends requests, errors and response times to Azure Monitor. It has to run
    # before Flask is imported, and it stays off when the setting is absent.
    from azure.monitor.opentelemetry import configure_azure_monitor

    configure_azure_monitor()

from app import create_app  # noqa: E402

app = create_app()
