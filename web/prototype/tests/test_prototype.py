"""RC-08D 交互原型的设备端测试：命令语义、去重、双端保存、离线资源。"""

import http.client
import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from server import STATIC, make_server  # noqa: E402
from service import BadRequest, DeviceService  # noqa: E402


class ServiceCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.path = Path(self._tmp.name) / "store.json"
        self.device = DeviceService(self.path)
        self._id = 0

    def do(self, name, request_id=None, **args):
        self._id += 1
        return self.device.command(name, request_id or f"auto-{self._id}", args)

    def sim(self, event, **args):
        return self.device.simulate(event, args)["state"]


class TestCommands(ServiceCase):
    def test_retry_of_next_does_not_skip_twice(self):
        self.do("SELECT_PLAYLIST", playlist_id="通勤")
        first = self.do("NEXT_TRACK", "same")
        again = self.do("NEXT_TRACK", "same")
        self.assertEqual(first["state"]["selected_track_id"], "t2")
        self.assertEqual(again["state"]["selected_track_id"], "t2")
        self.assertTrue(again["replayed"])

    def test_same_id_with_other_content_is_rejected(self):
        self.do("SELECT_TRACK", "same", track_id="t1")
        reply = self.do("SELECT_TRACK", "same", track_id="t2")
        self.assertEqual(reply["error"], "REQUEST_ID_PAYLOAD_MISMATCH")
        self.assertEqual(reply["state"]["selected_track_id"], "t1")

    def test_failed_write_can_retry_with_same_id(self):
        self.sim("FAIL_NEXT_WRITE")
        self.assertEqual(self.do("SAVE_PLAYLIST", "r", playlist_id="新", tracks=["t1"])["error"],
                         "WRITE_FAILED")
        self.assertTrue(self.do("SAVE_PLAYLIST", "r", playlist_id="新", tracks=["t1"])["ok"])

    def test_retry_after_reboot_returns_original_receipt(self):
        first = self.do("SAVE_BINDING", "web", uid="demo-5", kind="A", target={"track": "t1"})
        self.do("SAVE_BINDING", "body", uid="demo-5", kind="C", target={"playlist": "睡前"})
        self.sim("REBOOT")
        retry = self.do("SAVE_BINDING", "web", uid="demo-5", kind="A", target={"track": "t1"})
        self.assertTrue(retry["replayed"])
        self.assertEqual(retry["commit_seq"], first["commit_seq"])
        self.assertEqual(retry["state"]["bindings"]["demo-5"]["kind"], "C")  # 后保存的仍有效

    def test_malformed_requests_change_nothing(self):
        before = self.device.state()
        for name, args in [
            ("CARD_INSERT", {"uid": "demo-1"}), (["PLAY"], {}), ("SELECT_TRACK", {}),
            ("SAVE_BINDING", {"uid": "demo-5", "kind": "Z", "target": {"track": "t1"}}),
            ("SAVE_BINDING", {"uid": "demo-5", "kind": "B", "target": {}}),
            ("SAVE_PLAYLIST", {"playlist_id": "x", "tracks": "t1"}),
        ]:
            with self.subTest(name=name), self.assertRaises(BadRequest):
                self.device.command(name, "bad", args)
        self.assertEqual(self.device.state(), before)

    def test_saving_does_not_hide_a_playback_error(self):
        self.sim("CARD_INSERT", uid="demo-5")
        reply = self.do("SAVE_PLAYLIST", playlist_id="新", tracks=[])
        self.assertTrue(reply["ok"])
        self.assertEqual(reply["state"]["last_error"], "UNBOUND")


class TestWalkthrough(ServiceCase):
    """对应 features/display 的 RC-08 本体走查清单。"""

    def test_pause_and_stop_next_stay_silent_then_play_from_start(self):
        for command, silent in (("PAUSE_AUDIO", "PAUSED"), ("STOP_AUDIO", "STOPPED_USER")):
            with self.subTest(command=command):
                self.sim("CARD_INSERT", uid="demo-1")
                self.sim("TIME_PASS", ms=30000)
                self.do(command)
                state = self.do("MODE_NEXT")["state"]
                self.assertEqual((state["audio_state"], state["selected_track_id"]), (silent, "t2"))
                state = self.do("MODE_PLAY")["state"]
                self.assertEqual((state["audio_state"], state["position_ms"]), ("PLAYING", 0))
                self.sim("CARD_REMOVE")

    def test_register_new_card_is_silent_until_replaced(self):
        self.do("ENTER_BINDING_PAGE")
        self.assertEqual(self.sim("CARD_INSERT", uid="demo-5")["audio_state"], "STOPPED")
        self.assertTrue(self.do("SAVE_CAPTURED_BINDING", kind="A", target={"track": "t3"})["ok"])
        self.assertEqual(self.do("LEAVE_BINDING_PAGE")["state"]["audio_state"], "STOPPED")
        self.sim("CARD_REMOVE")
        self.assertEqual(self.sim("CARD_INSERT", uid="demo-5")["playing_track_id"], "t3")

    def test_saved_version_differs_from_running_snapshot(self):
        self.sim("CARD_INSERT", uid="demo-1")
        state = self.do("SAVE_PLAYLIST", playlist_id="通勤", tracks=["t8"])["state"]
        self.assertEqual(state["playlists"]["通勤"]["tracks"], ["t8"])
        self.assertEqual(state["session"]["tracks"], ["t1", "t2", "t3", "t4"])
        self.assertNotEqual(state["playlists"]["通勤"]["revision"],
                            state["session"]["snapshot_revision"])

    def test_delete_lists_every_reference(self):
        self.sim("CARD_INSERT", uid="demo-1")
        error = self.do("DELETE_PLAYLIST", playlist_id="通勤")["error"]
        self.assertEqual(error, "REFERENCED:binding:demo-1,binding:demo-4,session:1")

    def test_repair_waits_for_explicit_play(self):
        self.sim("CARD_INSERT", uid="demo-3")
        self.assertEqual(self.sim("TRACK_CORRUPT", track_id="t5")["audio_state"], "STOP_ERROR")
        self.assertEqual(self.sim("MEDIA_PUBLISH", track_id="t5")["audio_state"], "STOP_ERROR")
        self.assertEqual(self.do("MODE_PLAY")["state"]["audio_state"], "PLAYING")

    def test_reboot_is_silent_and_card_waits(self):
        self.sim("CARD_INSERT", uid="demo-2")
        state = self.sim("REBOOT")
        self.assertEqual((state["audio_state"], state["mode_kind"]), ("STOPPED", None))
        self.assertEqual(self.do("START_HELD")["state"]["mode_kind"], "C")

    def test_reader_fault_protection_needs_replacement(self):
        self.sim("CARD_INSERT", uid="demo-1")
        self.sim("READER_FAULT")
        self.assertIsNone(self.sim("TIME_PASS", ms=30000)["mode_kind"])
        self.sim("READER_RECOVER")
        self.assertEqual(self.do("EXECUTE_BINDING")["error"], "REPLACEMENT_REQUIRED")
        self.sim("CARD_REMOVE")
        self.assertEqual(self.sim("CARD_INSERT", uid="demo-1")["mode_kind"], "B")

    def test_removal_during_fault_is_only_seen_after_recovery(self):
        self.sim("CARD_INSERT", uid="demo-1")
        self.sim("READER_FAULT")
        self.assertEqual(self.sim("CARD_REMOVE")["mode_kind"], "B")
        self.assertIsNone(self.sim("READER_RECOVER")["mode_kind"])


class TestHttp(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.server = make_server(Path(self._tmp.name) / "store.json", port=0)
        thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def request(self, method, path, body=None, content_type="application/json"):
        connection = http.client.HTTPConnection(*self.server.server_address, timeout=10)
        self.addCleanup(connection.close)
        connection.request(method, path, body, {"Content-Type": content_type} if body else {})
        response = connection.getresponse()
        return response, response.read()

    def test_command_round_trip(self):
        body = json.dumps({"command": "SELECT_TRACK", "request_id": "r", "args": {"track_id": "t4"}})
        response, data = self.request("POST", "/api/command", body)
        self.assertEqual(response.status, 200)
        self.assertEqual(json.loads(data)["state"]["playing_track_id"], "t4")

    def test_bad_requests(self):
        for body, content_type, status in [
            ("{", "application/json", 400), ("[]", "application/json", 400),
            ('{"command": "PLAY", "request_id": "r"}', "text/plain", 415),
            (" " * 70000, "application/json", 413),
        ]:
            with self.subTest(status=status, body=body[:3]):
                self.assertEqual(self.request("POST", "/api/command", body, content_type)[0].status,
                                 status)

    def test_only_known_static_files_are_served(self):
        self.assertEqual(self.request("GET", "/")[0].status, 200)
        for path in ("/../server.py", "/%2e%2e/server.py", "/.runtime/store.json", "/nope.js"):
            self.assertEqual(self.request("GET", path)[0].status, 404, path)

    def test_pages_use_no_external_resources(self):
        for file in STATIC.iterdir():
            with self.subTest(file=file.name):
                self.assertNotRegex(file.read_text(encoding="utf-8"), r"https?://|url\(|@import")
        self.assertEqual(self.request("GET", "/")[0].getheader("Content-Security-Policy"),
                         "default-src 'self'")


if __name__ == "__main__":
    unittest.main()
