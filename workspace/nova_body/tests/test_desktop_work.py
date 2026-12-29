# Last updated: 2026-12-29 10:07:53
# @nova: Exercise real file readback and independently timed guest observations without touching live state.
import hashlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nova.acting.computer import tools
from nova.acting.tool_router import replace_file_content
from nova.runtime.operations import Operation, current_operation


class DesktopWork(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def test_edit_readback_preserves_windows_lines_and_rejects_no_op(self):
        f = self.folder / "code.py"
        f.write_bytes(b"a = 1\r\nb = 3\r\n")
        self.assertFalse(replace_file_content(str(f), "", "bad").ok)
        self.assertFalse(replace_file_content(str(f), "a", "a").ok)
        result = replace_file_content(str(f), "a = 1", "a = 2")
        self.assertTrue(result.ok)
        self.assertEqual(f.read_bytes(), b"a = 2\r\nb = 3\r\n")
        self.assertIn(hashlib.sha256(f.read_bytes()).hexdigest(), result)
        self.assertEqual(list(self.folder.iterdir()), [f])

    def test_new_file_matches_receipt_and_never_replaces_existing_content(self):
        from nova.acting.tool_router import write_file
        f = self.folder / "source"
        receipt = write_file(str(f), "first line of this test file")
        self.assertTrue(receipt.ok)
        self.assertIn(hashlib.sha256(f.read_bytes()).hexdigest(), receipt)
        duplicate = write_file(str(f), "must not replace content")
        self.assertFalse(duplicate.ok)
        self.assertEqual(duplicate.environment["dispatch"], "not_started")
        self.assertEqual(f.read_text(), "first line of this test file")

    def test_missing_or_mismatched_edit_is_a_preflight_failure(self):
        f = self.folder / "source"
        missing = replace_file_content(str(f), "old", "new")
        self.assertFalse(f.exists())
        f.write_bytes(b"original")
        mismatch = replace_file_content(str(f), "absent", "new")
        unchanged = replace_file_content(str(f), "original", "original")
        for receipt in (missing, mismatch, unchanged):
            self.assertEqual(receipt.status, "failed")
            self.assertEqual(receipt.environment["dispatch"], "not_started")
        with patch("os.replace", side_effect=OSError("lost confirmation")):
            ambiguous = replace_file_content(str(f), "original", "new")
        self.assertNotIn("dispatch", ambiguous.environment)
        self.assertEqual(f.read_bytes(), b"original")

    def test_repeated_or_mixed_text(self):
        f = self.folder / "source"
        src = b"one\r\ntwo\nthree\r\none\ntwo\nthree"
        f.write_bytes(src)
        for value in [False, "true", 1]:
            self.assertEqual(replace_file_content(str(f), "one", "x", value).status, "refused")
            self.assertEqual(f.read_bytes(), src)
        self.assertTrue(replace_file_content(str(f), "one\ntwo\nthree", "x\ny\nz", True).ok)
        self.assertEqual(f.read_bytes(), b"x\r\ny\nz\r\nx\ny\nz")

    def test_watching_uses_actual_images_in_sequence(self):
        from PIL import Image
        h = Mock(display=":1")
        def png(color):
            buf = io.BytesIO()
            Image.new("RGB", (40, 25), color).save(buf, "PNG")
            return buf.getvalue()
        h.look.side_effect = [png("red"), png("blue")]
        with patch.object(tools, "body_path", side_effect=lambda *p: self.folder.joinpath(*p)):
            result = tools.watch(h, "guest", dict(crop=[10, 3, 35, 24], frames=2, interval=.1))
        self.assertTrue(result.ok)
        self.assertEqual(len(result.artifacts), 2)
        self.assertLess(result.artifacts[0]["elapsed_seconds"], result.artifacts[1]["elapsed_seconds"])
        for item, color in zip(result.artifacts, [(255, 0, 0), (0, 0, 255)]):
            with Image.open(item["path"]) as im:
                self.assertEqual(im.size, (25, 21))
                self.assertEqual(im.getpixel((0, 0)), color)

    def test_missed_edit_reports_existing_text_without_applying_fuzzy_match(self):
        f = self.folder / "source"
        f.write_text("  items.insert(index, entry)", encoding="utf-8")
        missed = replace_file_content(str(f), "item.insert(index, entry)", "insert(item)")
        self.assertIn("  items.insert(index, entry)", missed)
        self.assertFalse(missed.ok)
        repeated = replace_file_content(str(f), "item.insert(", "items.insert(")
        self.assertIn("already occurs", repeated)
        self.assertFalse(repeated.ok)
        self.assertEqual(f.read_text(), "  items.insert(index, entry)")

    def test_zero_exit_with_stderr_does_not_claim_the_task_succeeded(self):
        from nova.acting import tool_router
        payload = dict(status="succeeded", stdout="", stderr="Get-Content : Cannot find path", exit_code=0)
        with patch.object(tool_router, "run_process", return_value=payload):
            result = tool_router.run_command("Get-Content missing | Select-Object Name")
        self.assertIn("Exit 0 with stderr", result)
        self.assertIn("Cannot find path", result)
        self.assertNotIn("Successfully Executed", result)
        self.assertEqual(result.exit_code, 0)

    def test_blank_shell_proposals_cannot_report_success(self):
        from nova.acting.tool_router import _execute_tool_inner
        pc = Mock()
        with (patch.object(tools, "NovaComputer", return_value=pc),
              patch.object(tools, "handoff", return_value={"owner":"nova"}),
              patch("nova.acting.computer.session.ensure")):
            for tool in ("run_command", "computer_exec"):
                for args in ({}, {"command":"  "}, {"command":None}):
                    result = _execute_tool_inner(tool, args)
                    self.assertFalse(result.ok)
                    self.assertEqual(result.environment["dispatch"], "not_started")
            pc.bash.assert_not_called()

    def test_guest_display_mismatch_reported_without_changing_command(self):
        h, pc = Mock(display=":1"), Mock()
        pc.backend.name = "guest"
        pc.bash.return_value = (0, "raw output")
        h.windows.return_value = [{"id":"10","name":"Editor"}]
        with (patch.object(tools, "Hands", return_value=h),
              patch.object(tools, "NovaComputer", return_value=pc),
              patch.object(tools, "handoff", return_value={"owner":"nova"}),
              patch("nova.acting.computer.session.ensure")):
            result = tools.call("computer_exec", {"command":"DISPLAY=:0 app"})
            self.assertIn("Display mismatch", result)
            self.assertEqual(result.stdout, "raw output")
            self.assertIn("DISPLAY=:0 app", pc.bash.call_args.args[0])
            same = tools.call("computer_exec", {"command":"DISPLAY=:1 app"})
            self.assertEqual(same, "raw output")
            windows = tools.call("computer_action", {"action":"windows"})
            self.assertTrue(windows.ok)
            self.assertIn("Editor", windows)
            self.assertEqual(windows.environment["display"], ":1")

    def test_invalid_or_cancelled_watch_never_reaches_desktop(self):
        h = Mock(display=":1")
        for args in [dict(crop=[0, 0, -1, 1]), dict(frames=40), dict(interval=1000)]:
            self.assertFalse(tools.watch(h, "guest", args).ok)
        op = Operation()
        op.cancel.set()
        token = current_operation.set(op)
        try:
            self.assertEqual(tools.watch(h, "guest", {}).status, "cancelled")
        finally:
            current_operation.reset(token)
        h.look.assert_not_called()


class GuestControls(unittest.TestCase):
    """Route real frames through a simulated driver without sending desktop input."""

    def setUp(self):
        from PIL import Image
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.h = Mock(display=":1")
        self.h.view_state.return_value = (123, (1600, 900))
        self.h.windows.return_value = [{"id": "123", "name": "Editor"}]
        for action in ("click", "double_click", "move", "drag", "focus", "key", "type_text"):
            getattr(self.h, action).return_value = (0, "")
        frame = Image.new("RGB", (1600, 900), "teal")
        frame.putpixel((150, 190), (255, 0, 0))
        stream = io.BytesIO()
        frame.save(stream, "PNG")
        self.h.look.return_value = stream.getvalue()
        self.addCleanup(current_operation.reset, current_operation.set(Operation()))
        pc = Mock()
        pc.backend.name = "test"
        for stub in (
            patch.object(tools.change, "AFTER_INPUT", (0, 0)),
            patch.object(tools, "NovaComputer", return_value=pc),
            patch.object(tools, "Hands", return_value=self.h),
            patch("nova.acting.computer.session.ensure"),
            patch.object(tools, "body_path", side_effect=lambda *p: Path(directory.name).joinpath(*p)),
            patch.object(tools, "handoff", return_value={"owner": "nova"}),
        ):
            stub.start()
            self.addCleanup(stub.stop)

    def action(self, action, **kwargs):
        return tools.call("computer_action", {"action": action, **kwargs})

    def test_actual_crop_receipt_and_both_coordinate_spaces(self):
        from PIL import Image
        view = tools.call("computer_look", {"crop": [150, 190, 250, 240]})
        with Image.open(view.artifacts[0]["path"]) as image:
            self.assertEqual(image.size, (400, 200))  # a close-up is enlarged, the red dot with it
            self.assertGreater(image.getpixel((0, 0))[0], 200)
            self.assertLess(image.getpixel((9, 9))[0], 60)
        self.assertEqual(view.environment["screen_size"], [1600, 900])
        self.assertIn("[150, 190, 250, 240]", view)
        self.assertIn("(400, 200)", view)
        self.assertIn("Enlarged 4 times", view)
        self.assertEqual(self.action("click", x=80, y=40).status, "refused")
        self.h.click.assert_not_called()
        result = self.action("click", coordinates="image", x="80", y=40, button=3)
        self.assertTrue(result.ok)
        self.h.click.assert_called_once_with(x=170, y=200, button=3)
        self.assertIn("verify", result.lower())
        self.assertTrue(self.action("double_click", coordinates="screen", parameters={"x":3, "y":6}).ok)
        self.h.double_click.assert_called_once_with(x=3, y=6)

    def test_a_close_up_makes_a_small_box_bigger_and_still_hits_it(self):
        """Her real checkbox: 13 pixels wide at x=249..261, y=707..719, seen in the crop [240,660,560,810]."""
        view = tools.call("computer_look", {"crop": [240, 660, 560, 810]})
        self.assertEqual(view.environment["image_size"], [960, 450])
        for x, y in ((28, 142), (45, 159), (64, 176)):  # anywhere on the enlarged box
            self.assertTrue(self.action("click", coordinates="image", x=x, y=y).ok)
            point = self.h.click.call_args.kwargs
            self.assertTrue(249 <= point["x"] <= 261 and 707 <= point["y"] <= 719, point)
        for crop, size in (([1230, 150, 1280, 178], [200, 112]), ([0, 0, 1600, 900], [1600, 900]), ([0, 0, 700, 400], [700, 400]), ([5, 5, 25, 19], [20, 14])):
            self.assertEqual(tools.call("computer_look", {"crop": crop}).environment["image_size"], size)

    def test_after_an_input_she_hears_whether_anything_moved(self):
        """Dec 29, 02:51: a click on an empty field sounded exactly like a click on her stone."""
        from PIL import Image, ImageDraw

        def screen(box=None):
            image = Image.new("RGB", (1600, 900), "teal")
            if box:
                ImageDraw.Draw(image).rectangle(box, fill="white")
            stream = io.BytesIO()
            image.save(stream, "PNG")
            return stream.getvalue()
        for after, words, moved in (([screen()] * 2, "Nothing visible changed", None),
                                    ([screen((400, 400, 459, 459))], "The screen changed inside [400, 400, 460, 460]", [400, 400, 460, 460]),
                                    ([screen((10, 10, 13, 25))], "Something small changed inside [10, 10, 14, 26]", [10, 10, 14, 26]),
                                    ([screen(), screen((400, 400, 459, 459))], "The screen changed", [400, 400, 460, 460])):
            with self.subTest(words):
                self.h.look.side_effect = [screen(), screen(), *after]
                self.assertTrue(tools.call("computer_look", {}).ok)
                result = self.action("click", x=3, y=2)
                self.assertTrue(result.ok, result)
                self.assertIn(words, result)
                self.assertIn("computer_look", result)
                self.assertEqual(result.environment["visible_change"], moved)

    def test_missing_feedback_never_changes_the_outcome(self):
        self.assertTrue(tools.call("computer_look", {}).ok)
        self.h.look.side_effect = [None, RuntimeError("no display")]
        result = self.action("click", x=3, y=2)
        self.assertTrue(result.ok)
        self.assertNotIn("changed", result)
        self.h.click.assert_called_once_with(x=3, y=2)

    def test_focus_changed_during_feedback_invalidates_the_input(self):
        self.assertTrue(tools.call("computer_look", {}).ok)
        self.h.view_state.side_effect = [(123, (1600, 900)), (456, (1600, 900))]
        result = self.action("click", x=3, y=2)
        self.assertEqual(result.status, "refused")
        self.assertEqual(result.environment.get("dispatch"), "not_started")
        self.h.click.assert_not_called()

    def test_a_handoff_during_the_first_look_stops_the_input(self):
        self.assertTrue(tools.call("computer_look", {}).ok)
        with patch.object(tools, "handoff", side_effect=[{"owner": "nova"}] * 3 + [{"owner": "human"}] * 9):
            self.assertEqual(self.action("click", x=3, y=2).status, "refused")
        self.h.click.assert_not_called()

    def test_a_missing_action_is_named_as_the_problem(self):
        self.assertTrue(tools.call("computer_look", {}).ok)
        for args, held in (({"text": "001234"}, "only text"), ({}, "only nothing else"), ({"action": "tap", "x": 1}, "no action 'tap'")):
            answer = tools.call("computer_action", args)
            self.assertEqual((answer.status, answer.environment["dispatch"]), ("refused", "not_started"))
            self.assertIn(held, answer)
            self.assertIn("type_text", answer)
        self.assertNotIn("001234", tools.call("computer_action", {"text": "001234"}))

    def test_scaled_watch_transforms_both_drag_endpoints(self):
        result = tools.call("computer_watch", {"frames": 2, "interval": .1})
        self.assertEqual(result.environment["image_size"], [1152, 648])
        params = dict(x1=0, y1=0, x2=1151, y2=647)
        self.assertFalse(self.action("drag", parameters=params).ok)
        self.h.drag.assert_not_called()
        self.assertTrue(self.action("drag", coordinates="image", parameters=params).ok)
        self.h.drag.assert_called_once_with(x1=0, y1=0, x2=1599, y2=899)

    def test_missing_or_conflicting_points_cannot_click_current_cursor(self):
        self.assertTrue(tools.call("computer_look", {}).ok)
        for args in ({}, {"x":7}, {"x":7,"y":False}, {"x":7,"y":2,"button":6},
                     {"x":0,"y":10,"parameters":{}}, {"x":0,"y":900}, {"x":7,"y":2,"coordinates":"raw"},
                     {"parameters":{"x":3,"y":4,"coordinates":"image"}}):
            with self.subTest(args=args):
                receipt = self.action("click", **args)
                self.assertFalse(receipt.ok)
                self.assertEqual(receipt.environment.get("dispatch"), "not_started")
        self.h.click.assert_not_called()

    def test_invalid_crops_and_stale_display_never_steer_input(self):
        self.assertTrue(tools.call("computer_look", {}).ok)
        for crop in ([15, 0, 5, 10], [0, 0, 1601, 900]):
            self.assertFalse(tools.call("computer_look", {"crop":crop}).ok)
            self.assertFalse(self.action("click", coordinates="image", x=0, y=0).ok)
        self.assertTrue(tools.call("computer_look", {}).ok)
        with self.subTest("changed window"):
            self.h.view_state.return_value = (456, (1600, 900))
            self.assertFalse(self.action("type_text", parameters={"text":"test"}).ok)
            self.h.type_text.assert_not_called()
            self.h.view_state.return_value = (123, (1600, 900))
            self.assertFalse(self.action("click", x=3, y=2).ok)
            self.h.view_state.return_value = (456, (1600, 900))
        self.assertTrue(tools.call("computer_look", {}).ok)
        self.h.view_state.return_value = (456, (800, 600))
        self.assertFalse(self.action("click", coordinates="image", x=0, y=0).ok)
        self.h.click.assert_not_called()

    def test_other_operations_and_changed_focus_during_capture(self):
        self.assertTrue(tools.call("computer_look", {}).ok)
        self.addCleanup(current_operation.reset, current_operation.set(Operation()))
        self.assertFalse(self.action("move", coordinates="image", x=0, y=0).ok)
        self.h.view_state.side_effect = [(123, (1600, 900)), (456, (1600, 900))]
        self.assertFalse(tools.call("computer_look", {}).ok)
        self.h.move.assert_not_called()

    def test_focus_requires_visible_id_and_fresh_look(self):
        self.assertTrue(tools.call("computer_look", {}).ok)
        self.assertFalse(self.action("focus", parameters={"window_id":9}).ok)
        self.h.focus.assert_not_called()
        self.assertTrue(self.action("focus", parameters={"window_id":"123"}).ok)
        self.h.focus.assert_called_once_with(window_id=123)
        self.assertFalse(self.action("key", parameters={"combo":"Return"}).ok)
        self.h.key.assert_not_called()
        self.h.view_state.return_value = (987, (1600, 900))
        self.assertFalse(self.action("focus", parameters={"window_id":123}).ok)

    def test_handoff_and_driver_failure_never_claim_success(self):
        self.assertTrue(tools.call("computer_look", {}).ok)
        self.h.click.return_value = (1, "driver failed")
        failed = self.action("click", x=4, y=2)
        self.assertFalse(failed.ok)
        self.assertNotIn("dispatch", failed.environment)
        tools.handoff.return_value = {"owner":"human"}
        self.assertFalse(self.action("click", x=4, y=2).ok)
        self.h.click.assert_called_once_with(x=4, y=2)
