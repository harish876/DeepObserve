"""ResilientDB client for making database operations."""

import requests
from typing import Any


class ResilientDBClient:
    """Client for interacting with ResilientDB API."""

    def __init__(self, base_url: str = "https://dev-crow.resilientdb.com"):
        """Initialize the ResilientDB client.

        Args:
            base_url: Base URL for the ResilientDB API
        """
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.timeout = 30.0

    def commit_transaction(self, key: str, value: str) -> dict[str, Any]:
        """Commit a key-value pair transaction to ResilientDB.

        Args:
            key: The key (id) for the transaction
            value: The value to store

        Returns:
            Response from the API as a dictionary

        Raises:
            requests.exceptions.RequestException: If the request fails
        """
        url = f"{self.base_url}/v2/transactions/commit"
        payload = {"id": key, "value": value}

        response = self.session.post(
            url,
            json=payload,
            headers={"Content-Type": "application/json"},
        )
        response.raise_for_status()
        return response.json()

    def get_transaction(self, key: str) -> dict[str, Any]:
        """Get a transaction value by key from ResilientDB.

        Args:
            key: The key (id) to retrieve

        Returns:
            Response from the API as a dictionary containing the transaction data

        Raises:
            requests.exceptions.RequestException: If the request fails
        """
        url = f"{self.base_url}/v1/transactions/{key}"

        response = self.session.get(url)
        response.raise_for_status()
        return response.json()

    def close(self) -> None:
        """Close the HTTP session."""
        self.session.close()


