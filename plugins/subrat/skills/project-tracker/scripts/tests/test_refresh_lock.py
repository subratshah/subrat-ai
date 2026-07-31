from datetime import datetime, timedelta, timezone
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

MODULE_PATH = Path(__file__).parents[1] / "refresh_lock.py"
SPEC = importlib.util.spec_from_file_location("refresh_lock", MODULE_PATH)
assert SPEC and SPEC.loader
refresh_lock = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = refresh_lock
SPEC.loader.exec_module(refresh_lock)
acquire_lock = refresh_lock.acquire_lock
recover_stale_lock = refresh_lock.recover_stale_lock
release_lock = refresh_lock.release_lock


NOW = datetime(2026, 7, 31, 12, 0, tzinfo=timezone.utc)


class RefreshLockTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.cache = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_first_acquire_and_matching_release(self):
        self.assertEqual(acquire_lock(self.cache, "checkout", "one", NOW).status, "acquired")
        self.assertEqual(release_lock(self.cache, "one").status, "released")
        self.assertFalse((self.cache / "refresh.lock").exists())

    def test_fresh_competitor_uses_cache(self):
        acquire_lock(self.cache, "checkout", "one", NOW)
        result = acquire_lock(self.cache, "checkout", "two", NOW + timedelta(minutes=5))
        self.assertEqual(result.status, "busy")
        self.assertEqual(result.owner_token, "one")

    def test_initializing_lock_is_treated_as_busy(self):
        (self.cache / "refresh.lock").mkdir()
        result = acquire_lock(self.cache, "checkout", "two", NOW)
        self.assertEqual(result.status, "busy")
        self.assertIsNone(result.owner_token)

    def test_stale_recovery_requires_separate_confirmed_call(self):
        acquire_lock(self.cache, "checkout", "one", NOW)
        preview = acquire_lock(self.cache, "checkout", "two", NOW + timedelta(minutes=31))
        self.assertEqual(preview.status, "stale-confirmation-required")
        self.assertEqual(
            recover_stale_lock(self.cache, "one", "two", NOW + timedelta(minutes=31)).status,
            "acquired",
        )

    def test_stale_recovery_detects_owner_change(self):
        acquire_lock(self.cache, "checkout", "one", NOW)
        result = recover_stale_lock(self.cache, "wrong", "two", NOW + timedelta(minutes=31))
        self.assertEqual(result.status, "owner-changed")

    def test_recovery_restores_owner_replaced_between_observation_and_move(self):
        acquire_lock(self.cache, "checkout", "one", NOW)
        original_move = refresh_lock._move_to_quarantine

        def replace_then_move(lock_dir):
            lock_dir.rename(self.cache / ".observed-old-lock")
            acquire_lock(self.cache, "checkout", "racer", NOW + timedelta(minutes=31))
            return original_move(lock_dir)

        with mock.patch.object(refresh_lock, "_move_to_quarantine", side_effect=replace_then_move):
            result = recover_stale_lock(
                self.cache,
                "one",
                "two",
                NOW + timedelta(minutes=31),
            )

        self.assertEqual(result.status, "owner-changed-restored")
        self.assertEqual(refresh_lock._read_owner(self.cache / "refresh.lock")["ownerToken"], "racer")

    def test_recovery_does_not_overwrite_competitor_at_post_move_boundary(self):
        acquire_lock(self.cache, "checkout", "one", NOW)
        original_move = refresh_lock._move_to_quarantine

        def move_then_compete(lock_dir):
            quarantine = original_move(lock_dir)
            self.assertEqual(
                acquire_lock(self.cache, "checkout", "racer", NOW + timedelta(minutes=31)).status,
                "acquired",
            )
            return quarantine

        with mock.patch.object(refresh_lock, "_move_to_quarantine", side_effect=move_then_compete):
            result = recover_stale_lock(
                self.cache,
                "one",
                "two",
                NOW + timedelta(minutes=31),
            )

        self.assertEqual(result.status, "busy")
        self.assertEqual(result.owner_token, "racer")
        self.assertEqual(refresh_lock._read_owner(self.cache / "refresh.lock")["ownerToken"], "racer")

    def test_release_winning_recovery_race_is_reported_without_deleting_successor(self):
        acquire_lock(self.cache, "checkout", "one", NOW)
        original_move = refresh_lock._move_to_quarantine

        def release_then_move(lock_dir):
            with mock.patch.object(refresh_lock, "_move_to_quarantine", original_move):
                self.assertEqual(release_lock(self.cache, "one").status, "released")
                self.assertEqual(
                    acquire_lock(self.cache, "checkout", "racer", NOW + timedelta(minutes=31)).status,
                    "acquired",
                )
            return original_move(lock_dir)

        with mock.patch.object(refresh_lock, "_move_to_quarantine", side_effect=release_then_move):
            result = recover_stale_lock(
                self.cache,
                "one",
                "two",
                NOW + timedelta(minutes=31),
            )

        self.assertEqual(result.status, "owner-changed-restored")
        self.assertEqual(refresh_lock._read_owner(self.cache / "refresh.lock")["ownerToken"], "racer")

    def test_owner_mismatch_does_not_release(self):
        acquire_lock(self.cache, "checkout", "one", NOW)
        self.assertEqual(release_lock(self.cache, "two").status, "owner-mismatch")
        self.assertTrue((self.cache / "refresh.lock").exists())

    def test_release_restores_owner_replaced_between_observation_and_move(self):
        acquire_lock(self.cache, "checkout", "one", NOW)
        original_move = refresh_lock._move_to_quarantine

        def replace_then_move(lock_dir):
            lock_dir.rename(self.cache / ".observed-old-lock")
            acquire_lock(self.cache, "checkout", "racer", NOW)
            return original_move(lock_dir)

        with mock.patch.object(refresh_lock, "_move_to_quarantine", side_effect=replace_then_move):
            result = release_lock(self.cache, "one")

        self.assertEqual(result.status, "owner-changed-restored")
        self.assertEqual(refresh_lock._read_owner(self.cache / "refresh.lock")["ownerToken"], "racer")

    def test_release_deletes_only_observed_owner_when_competitor_acquires(self):
        acquire_lock(self.cache, "checkout", "one", NOW)
        original_move = refresh_lock._move_to_quarantine

        def move_then_compete(lock_dir):
            quarantine = original_move(lock_dir)
            self.assertEqual(acquire_lock(self.cache, "checkout", "racer", NOW).status, "acquired")
            return quarantine

        with mock.patch.object(refresh_lock, "_move_to_quarantine", side_effect=move_then_compete):
            result = release_lock(self.cache, "one")

        self.assertEqual(result.status, "released")
        self.assertEqual(refresh_lock._read_owner(self.cache / "refresh.lock")["ownerToken"], "racer")

    def test_release_absent_is_safe(self):
        self.assertEqual(release_lock(self.cache, "one").status, "absent")


if __name__ == "__main__":
    unittest.main()
