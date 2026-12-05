"""Configuration commune des tests générés (copiée dans chaque dossier de tests)."""
import os
import urllib.request

import pytest
from playwright.sync_api import expect

expect.set_options(timeout=int(os.environ.get("E2E_EXPECT_TIMEOUT_MS", "7000")))


@pytest.fixture(autouse=True)
def _reset_server_state(base_url):
    """Isolation : réinitialise l'état serveur (commandes) avant chaque test."""
    req = urllib.request.Request(base_url.rstrip("/") + "/__test__/reset", method="POST")
    urllib.request.urlopen(req, timeout=5).read()
    yield


@pytest.fixture(autouse=True)
def _default_timeouts(page):
    page.set_default_timeout(int(os.environ.get("E2E_ACTION_TIMEOUT_MS", "10000")))
    yield
