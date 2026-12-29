"""Tests of the variables this package names as secrets, where one gateway serves several profiles."""

from __future__ import annotations

import os
import unittest
from unittest import mock

from support import environment
from test_environment import hermes


class PackageSecretsTest(unittest.TestCase):
    def test_a_profile_gets_its_own_cookies_and_none_of_another_profile(self) -> None:
        gateway = {
            "X_TOOLS_GRANT_KEY": "gateway",
            "X_TOOLS_COOKIES_DEFAULT": "gateway",
            "X_TOOLS_COOKIES_WORK": "gateway",
            "X_TOOLS_READ_ONLY": "true",
        }
        with mock.patch.dict(os.environ, gateway, clear=True), hermes({"X_TOOLS_COOKIES_WORK": "caller"}, several=True):
            self.assertEqual(
                environment.child_environment(), {"X_TOOLS_COOKIES_WORK": "caller", "X_TOOLS_READ_ONLY": "true"}
            )


if __name__ == "__main__":
    unittest.main()
