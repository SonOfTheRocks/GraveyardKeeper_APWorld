"""Opt-in integration check; ordinary APWorld tests need no client checkout."""
import os
import subprocess
import sys
import unittest
from pathlib import Path


@unittest.skipUnless(os.environ.get("GK_CLIENT_CHECKOUT"), "Set GK_CLIENT_CHECKOUT to opt into the checkout audit")
class TestSharedCheckouts(unittest.TestCase):
    def test_explicit_client_checkout_matches_the_pinned_apworld_data(self):
        shared = Path(__file__).parents[2] / "data/shared"
        client_shared = Path(os.environ["GK_CLIENT_CHECKOUT"]) / "External/GraveyardKeeperData"
        result = subprocess.run([sys.executable, str(shared / "audit_checkouts.py"),
                                 "--left", str(shared), "--right", str(client_shared)],
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
