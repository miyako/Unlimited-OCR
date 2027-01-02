"""Original-dispatch and prepared-release SHA contract tests."""
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import release_source
import release_assets
import windows_signing


class DispatchShaTests(unittest.TestCase):
    def test_release_checkout_uses_prepared_sha_and_preserves_dispatch(self):
        dispatch = "a" * 40
        prepared = "b" * 40
        env = {
            "GITHUB_EVENT_NAME": "workflow_dispatch",
            "GITHUB_REF": "refs/heads/main",
            "GITHUB_SHA": dispatch,
            "DISPATCH_SHA": dispatch,
            "RELEASE_SHA": prepared,
        }

        def fake_git(root, *arguments):
            if arguments[0] == "check-ref-format":
                return ""
            if arguments[0] == "rev-parse":
                return prepared
            if arguments[0] == "status":
                return ""
            raise AssertionError(arguments)

        with patch.object(release_source, "git", side_effect=fake_git):
            ref, revision = release_source.dispatch_source(Path("."), env)
        self.assertEqual(ref, "refs/heads/main")
        self.assertEqual(revision, prepared)

    def test_github_sha_fallback_and_mismatched_dispatch_fail_closed(self):
        dispatch = "a" * 40
        prepared = "b" * 40
        env = {
            "GITHUB_EVENT_NAME": "workflow_dispatch",
            "GITHUB_REF": "refs/heads/main",
            "GITHUB_SHA": dispatch,
            "RELEASE_SHA": prepared,
        }

        def fake_git(root, *arguments):
            if arguments[0] == "check-ref-format":
                return ""
            if arguments[0] == "rev-parse":
                return prepared
            if arguments[0] == "status":
                return ""
            raise AssertionError(arguments)

        with patch.object(release_source, "git", side_effect=fake_git):
            _, revision = release_source.dispatch_source(Path("."), env)
        self.assertEqual(revision, prepared)
        mismatched = dict(env, DISPATCH_SHA=dispatch, GITHUB_SHA="c" * 40)
        with patch.object(release_source, "git", side_effect=fake_git):
            with self.assertRaisesRegex(ValueError, "does not match"):
                release_source.dispatch_source(Path("."), mismatched)

    def test_bump_rejects_prepared_release_sha(self):
        dispatch = "a" * 40
        prepared = "b" * 40
        env = {
            "GITHUB_EVENT_NAME": "workflow_dispatch",
            "GITHUB_REF": "refs/heads/main",
            "GITHUB_SHA": dispatch,
            "DISPATCH_SHA": dispatch,
            "RELEASE_SHA": prepared,
        }
        with patch.object(release_source, "dispatch_source",
                          return_value=("refs/heads/main", prepared)), patch.object(
                              release_source, "fetch_branch") as fetch:
            with self.assertRaisesRegex(ValueError, "original dispatch checkout"):
                release_source.bump(Path("."), "owner/CaseTools", "patch", env)
        fetch.assert_not_called()

    def test_preflight_checks_original_dispatch_ancestry(self):
        dispatch = "a" * 40
        prepared = "b" * 40
        env = {
            "GITHUB_EVENT_NAME": "workflow_dispatch",
            "GITHUB_REF": "refs/heads/main",
            "GITHUB_SHA": dispatch,
            "DISPATCH_SHA": dispatch,
            "RELEASE_SHA": prepared,
        }
        with patch.object(release_source, "dispatch_source",
                          return_value=("refs/heads/main", prepared)), \
                patch.object(release_source, "git", return_value="") as git, \
                patch.object(release_source, "configuration",
                             return_value={"version": "21.0.1"}), \
                patch.object(release_source, "plan"), \
                patch.object(release_source, "fetch_branch",
                             return_value="refs/remotes/origin/main"), \
                patch.object(release_source, "available") as available:
            result = release_source.preflight(Path("."), "owner/CaseTools", env)
        self.assertEqual(result, {"source_sha": prepared, "release_tag": "21.0.1"})
        git.assert_any_call(Path("."), "merge-base", "--is-ancestor", dispatch, prepared)
        available.assert_called_once_with(Path("."), "owner/CaseTools", "21.0.1")

    def test_signing_helpers_use_dispatch_not_prepared_sha(self):
        dispatch = "a" * 40
        prepared = "b" * 40

        def resolve(module):
            if module is windows_signing:
                return module.dispatch_revision()
            return module.dispatch_revision(prepared)

        # Standalone callers may use RELEASE_SHA only when no dispatch SHA exists.
        with patch.dict(os.environ, {
                "DISPATCH_SHA": "", "GITHUB_SHA": "", "RELEASE_SHA": prepared}, clear=True):
            for module in (windows_signing, release_assets):
                self.assertEqual(resolve(module), prepared)
        # Hosted runs must retain the original dispatch SHA for run evidence.
        with patch.dict(os.environ, {
                "DISPATCH_SHA": "", "GITHUB_SHA": dispatch, "RELEASE_SHA": prepared}, clear=True):
            for module in (windows_signing, release_assets):
                self.assertEqual(resolve(module), dispatch)
        # Contradictory dispatch context remains a hard validation failure.
        with patch.dict(os.environ, {
                "DISPATCH_SHA": dispatch, "GITHUB_SHA": "c" * 40,
                "RELEASE_SHA": prepared}, clear=True):
            for module in (windows_signing, release_assets):
                with self.subTest(module=module.__name__), self.assertRaisesRegex(ValueError, "does not match"):
                    resolve(module)


if __name__ == "__main__":
    unittest.main()
