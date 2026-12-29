# @nova: Exercise the shared Windows desktop controls without taking a real screenshot or moving the user's pointer.
# Last updated: 2026-12-29 09:07:27
import json
import threading
import unittest
from unittest.mock import Mock, patch

from PIL import Image
from nova.acting.computer import tools, windows
from nova.runtime.operations import Operation, current_operation, current_phase


_switch = windows.Desktop.switch


class WindowsControl(unittest.TestCase):
    def setUp(self):
        self.driver = Mock()
        self.driver.size.return_value = (48, 32)
        self.driver.focus.return_value = 123
        self.driver.grab.return_value = Image.new("RGB", (48, 32), "navy")
        self.driver.windows.return_value = [{"id":123,"title":"Editor","active":True}]
        self.session = threading.Event()
        self.operation = Operation()
        self.addCleanup(current_operation.reset, current_operation.set(self.operation))
        for mock in [patch.object(windows.change, "AFTER_INPUT", (0, 0)),
                     patch.object(windows, "_session", self.session),
                     patch.object(windows, "_last_view", None),
                     patch.object(windows, "Desktop", return_value=self.driver),
                     patch.object(tools, "handoff", return_value={"owner":"nova"}),
                     patch.object(tools, "NovaComputer", side_effect=AssertionError("WSL started"))]:
            mock.start()
            self.addCleanup(mock.stop)

    def call(self, tool, **args):
        return tools.call("computer_" + tool, {"target":"host", **args})

    def test_scroll_moves_whole_notches_and_down_unless_told_otherwise(self):
        for given, notch, way in (({"clicks": 2}, -120, "down"), ({"clicks": 2, "up": True}, 120, "up")):
            with self.subTest(given):
                self.driver.api.scroll.reset_mock()
                self.assertTrue(self.call("look").ok)
                result = self.call("action", action="scroll", parameters=given)
                self.assertTrue(result.ok, result)
                self.assertEqual([c.args for c in self.driver.api.scroll.call_args_list], [(notch,)] * 2)
                self.assertIn("scroll " + way, result)

    def test_scroll_revocation_stops_before_the_second_notch(self):
        self.assertTrue(self.call("look").ok)
        self.driver.api.scroll.side_effect = lambda *a, **kw: windows.revoke()
        result = self.call("action", action="scroll", parameters={"clicks": 2})
        self.assertFalse(result.ok)
        self.driver.api.scroll.assert_called_once_with(-120, _pause=False)

    def test_after_an_input_she_hears_whether_anything_moved(self):
        self.assertTrue(self.call("look").ok)
        still = Image.new("RGB", (48, 32), "navy")
        moved = still.copy()
        moved.paste("white", (10, 5, 20, 15))
        self.driver.grab.side_effect = [still, still, still]
        self.assertIn("Nothing visible changed", self.call("action", action="click", parameters={"x": 12, "y": 7}))
        self.driver.grab.side_effect = [still, moved]
        result = self.call("action", action="click", parameters={"x": 12, "y": 7})
        self.assertIn("changed inside [10, 5, 20, 15]", result)
        self.assertEqual(result.environment["visible_change"], [10, 5, 20, 15])
        self.driver.grab.side_effect = RuntimeError("no picture")
        self.assertTrue(self.call("action", action="click", parameters={"x": 12, "y": 7}).ok)

    def test_revoke_during_feedback_still_reports_interrupted_input(self):
        self.assertTrue(self.call("look").ok)
        still = Image.new("RGB", (48, 32), "navy")
        self.driver.grab.side_effect = lambda: (windows.revoke() or still) if self.driver.api.click.called else still
        result = self.call("action", action="click", x=11, y=6)
        self.assertEqual(result.status, "cancelled")
        self.assertNotIn("dispatch", result.environment)
        self.assertNotIn("visible_change", result.environment)
        self.assertIsNone(windows._last_frame.last(self.operation))
        self.driver.api.click.assert_called_once()

    def test_revoke_before_input_stops_the_click(self):
        self.assertTrue(self.call("look").ok)
        self.driver.grab.side_effect = lambda: windows.revoke() or Image.new("RGB", (48, 32))
        result = self.call("action", action="click", x=11, y=6)
        self.assertEqual(result.status, "cancelled")
        self.driver.api.click.assert_not_called()

    def test_no_feedback_means_no_change_measurement(self):
        self.assertTrue(self.call("look").ok)
        self.driver.grab.side_effect = RuntimeError("no frame")
        result = self.call("action", action="click", x=11, y=6)
        self.assertTrue(result.ok)
        self.assertNotIn("visible_change", result.environment)
        self.assertFalse(result.artifacts)
        self.assertFalse(getattr(result, "frames", None))

    def test_triple_click_reaches_the_pointer(self):
        self.assertTrue(self.call("look").ok)
        self.assertTrue(self.call("action", action="triple_click", parameters={"x": 12, "y": 7}).ok)
        self.driver.api.click.assert_called_once_with(12, 7, clicks=3, button="left")

    def test_refuse_by_default_and_keep_host_out_of_guest_shell(self):
        windows.share(False)
        self.assertFalse(json.loads(self.call("status"))["enabled"])
        for name in ("exec", "watch", "look", "action"):
            self.assertEqual(self.call(name).status, "refused")
        windows.Desktop.assert_not_called()
        self.assertFalse(tools.call("computer_status", {"target":"other"}).ok)

    def test_current_view_required_and_changed_focus_stops_input(self):
        click = dict(action="click", parameters='{"x":"12","y":"7","button":"1"}')
        self.assertEqual(self.call("action", **click).status, "refused")
        self.assertEqual(json.loads(self.call("action", action="windows"))[0]["title"], "Editor")
        result = self.call("look")
        self.assertEqual(result.environment["target"], "windows_host")
        self.assertEqual(result.frames[0][:4], b"\x89PNG")
        self.assertFalse(result.to_dict()["artifacts"])
        self.assertNotIn("frames", json.dumps(result.to_dict()))
        self.assertTrue(self.call("action", **click).ok)
        self.driver.focus.return_value = 456
        self.assertFalse(self.call("action", **click).ok)
        self.driver.focus.return_value = 123
        self.assertFalse(self.call("action", **click).ok)
        self.driver.api.click.assert_called_once()

    def test_foreground_denial_is_known_and_invalidates_the_previous_view(self):
        from nova.runtime.recovery import _seen_failure
        self.call("look")
        self.driver.windows.return_value = [{"id":456, "title":"Other"}]
        self.driver.gui.IsIconic.return_value = True
        self.driver.switch.side_effect = lambda handle: _switch(self.driver, handle)
        outcome = self.call("action", action="focus", parameters={"window_id":456})
        self.driver.gui.ShowWindow.assert_called_once_with(456, 9)
        self.driver.gui.SetForegroundWindow.assert_called_once_with(456)
        self.assertEqual(outcome.status, "refused")
        self.assertTrue(_seen_failure(outcome.to_dict()))
        self.assertFalse(self.call("action", action="click", parameters={"x":1,"y":2}).ok)
        self.driver.api.click.assert_not_called()

    def test_failure_to_observe_focus_remains_uncertain(self):
        from nova.runtime.recovery import _seen_failure
        self.driver.switch.side_effect = RuntimeError("driver disconnected")
        outcome = self.call("action", action="focus", parameters={"window_id":456})
        self.assertEqual(outcome.status, "failed")
        self.assertFalse(_seen_failure(outcome.to_dict()))

    def test_overview_and_crop_give_measured_track_positions_without_overlays(self):
        import io
        from PIL import ImageDraw
        canvas = Image.new("RGB", (1100, 680), "#fafafa")
        draw = ImageDraw.Draw(canvas)
        for y in (305, 336, 367, 398):
            draw.line((308, y, 584, y), fill="#484848")
            for x in (308, 446, 584):
                draw.ellipse((x-4, y-4, x+4, y+4), fill="white", outline="#505050")
        self.driver.size.return_value = canvas.size
        self.driver.grab.return_value = canvas
        rect = [230, 280, 660, 420]
        view = self.call("look")
        self.assertIn("x=308..584", view)
        self.assertIn("305,336,367,398", view)
        # No guesses about labels, values or which control to use.
        self.assertEqual(Image.open(io.BytesIO(view.frames[0])).tobytes(), canvas.tobytes())
        crop = self.call("look", crop=rect)
        # The close-up is enlarged twice, and the measured places with it.
        self.assertIn("x=157..709", crop)
        self.assertIn("51,113,175,237", crop)
        actual = Image.open(io.BytesIO(crop.frames[0]))
        self.assertEqual(actual.size, (860, 280))
        expected = canvas.crop(rect).resize(actual.size, Image.Resampling.BICUBIC)
        self.assertEqual(actual.tobytes(), expected.tobytes())
        self.assertTrue(self.call("action", action="click", coordinates="image", x=157, y=113).ok)
        self.driver.api.click.assert_called_once_with(308, 336, clicks=1, button="left")

    def test_observation_when_numpy_matrix_is_not_exposed(self):
        import numpy as np
        from PIL import ImageDraw
        frame = Image.new("RGB", (400, 140), "white")
        for y in (30, 65, 100):
            ImageDraw.Draw(frame).line((45, y, 355, y), fill="black")
        self.driver.size.return_value = frame.size
        self.driver.grab.return_value = frame
        with patch.dict(vars(np)):
            vars(np).pop("matrix", None)
            result = self.call("look")
        self.assertTrue(result.ok)
        self.assertIn("30,65,100", result)
        self.assertEqual(len(result.frames), 1)

    def test_optional_analysis_error_cannot_hide_or_modify_an_observation(self):
        import io
        with patch.object(tools, "_horizontal_tracks", side_effect=RuntimeError("optional helper")):
            result = self.call("look", crop=[1, 3, 14, 29])
        self.assertTrue(result.ok)
        self.assertIn("unavailable", result)
        self.assertEqual(Image.open(io.BytesIO(result.frames[0])).size, (13, 26))
        self.assertFalse(result.artifacts)

    def test_no_track_hints_from_a_single_line_or_plain_screen(self):
        from PIL import ImageDraw
        image = Image.new("RGB", (550, 120), "black")
        self.driver.size.return_value = image.size
        self.driver.grab.return_value = image
        self.assertNotIn("Horizontal tracks", self.call("look"))
        ImageDraw.Draw(image).line((120, 40, 380, 40), fill="white")
        self.assertNotIn("Horizontal tracks", self.call("look"))

    def test_last_image_coordinates_and_stale_operation(self):
        result = self.call("look", crop=[10, 3, 30, 17])
        self.assertEqual(result.environment["image_size"], [20, 14])
        click = dict(action="click", coordinates="image", parameters={"x":4, "y":6})
        self.assertTrue(self.call("action", **click).ok)
        self.driver.api.click.assert_called_once_with(14, 9, clicks=1, button="left")
        token = current_operation.set(Operation())
        try:
            self.assertFalse(self.call("action", **click).ok)
        finally:
            current_operation.reset(token)

    def test_cropped_view_distinguishes_image_from_screen_before_dispatch(self):
        view = self.call("look", crop=[10, 3, 30, 17])
        self.assertIn('coordinates="image"', view)
        self.assertIn("x=0..19, y=0..13", view)
        for action in ("click", "double_click", "move", "drag"):
            with self.subTest(action=action):
                params = dict(x1=4, y1=6, x2=9, y2=8) if action == "drag" else dict(x=4, y=6)
                result = self.call("action", action=action, parameters=params)
                self.assertEqual(result.status, "refused")
                self.assertIn('coordinates="screen"', result)
        self.assertFalse(self.driver.api.mock_calls)
        self.assertTrue(self.call("action", action="click", coordinates="screen",
                                  parameters=dict(x=4, y=6)).ok)
        self.driver.api.click.assert_called_once_with(4, 6, clicks=1, button="left")
        self.driver.api.KEYBOARD_KEYS = ["enter"]
        self.assertTrue(self.call("action", action="key", parameters=dict(combo="enter")).ok)
        self.assertTrue(self.call("look").ok)
        self.assertTrue(self.call("action", action="click", parameters=dict(x=5, y=7)).ok)
        self.driver.api.click.assert_called_with(5, 7, clicks=1, button="left")

    def test_flat_fields_reach_the_same_preflight_as_nested_parameters(self):
        from nova.acting.computer import viewport
        for action, fields in [
            ("open_url", {"url": "https://example.test", "browser": "firefox", "wait": 3}),
            ("launch", {"command": "firefox", "wait": 3}),
            ("type_text", {"text": "00123"}), ("type_text", {"text": " "}),
            ("key", {"combo": "ctrl+a"}), ("focus", {"window_id": 9}),
            ("scroll", {"clicks": 1, "up": True}),
        ]:
            with self.subTest(action=action):
                self.assertEqual(viewport.parameters(dict(action=action, **fields), None), fields)
                self.assertEqual(viewport.parameters(dict(action=action, parameters=fields), None), fields)
        self.assertTrue(self.call("look").ok)
        self.assertTrue(self.call("action", action="scroll", clicks=1, up=True).ok)
        self.driver.api.scroll.assert_called_once_with(120, _pause=False)

    def test_mixed_or_missing_action_fields_never_dispatch(self):
        from nova.acting.computer import viewport
        for args in [
            dict(action="open_url"), dict(action="launch", url="https://example.test"),
            dict(action="type_text", text="a", parameters={"text": "b"}),
            dict(action="type_text", text=False), dict(action="key", combo=""),
            dict(action="scroll", up="False"), dict(action="scroll", direction="up"),
            dict(action="launch", command="test", parameters={}),
        ]:
            with self.subTest(args=args), self.assertRaises(viewport.InvalidInput):
                viewport.parameters(args, None)
        self.assertTrue(self.call("look").ok)
        result = self.call("action", action="type_text")
        self.assertFalse(result.ok)
        self.assertEqual(result.environment.get("dispatch"), "not_started")
        self.driver.api.write.assert_not_called()

    def test_flat_pointer_arguments_and_coordinate_errors(self):
        self.call("look", crop=[10, 3, 30, 17])
        action = dict(action="click", coordinates="image", x="14", y="6")
        self.assertTrue(self.call("action", **action).ok)
        self.driver.api.click.assert_called_once_with(24, 9, clicks=1, button="left")
        self.driver.api.reset_mock()
        for bad, expected in (
            (dict(action, parameters={"x":1, "y":2}), "mix"),
            (dict(action, x="20"), "0..19"),
            (dict(action, y=None), "integer"),
            (dict(action, x=False), "integer"),
            (dict(action="click", coordinates="image", x="9"), "parameters"),
            (dict(action="click", x=14, y=6), "coordinates"),
        ):
            with self.subTest(bad=bad):
                result = self.call("action", **bad)
                self.assertFalse(result.ok)
                self.assertIn(expected, result)
        self.assertFalse(self.driver.api.mock_calls)

    def test_invalid_points_are_preflight_but_driver_errors_remain_uncertain(self):
        self.call("look", crop=[10, 3, 30, 17])
        args = dict(action="click", coordinates="image")
        for params in ({"x": 20, "y": 1}, {"y": 4}, {"x": 2, "y": 6, "button": 7}):
            bad = self.call("action", **args, parameters=params)
            self.assertEqual(bad.status, "failed")
            self.assertEqual(bad.to_dict()["environment"]["dispatch"], "not_started")
        self.driver.api.click.assert_not_called()
        self.driver.api.click.side_effect = ValueError("unknown driver state")
        failed = self.call("action", **args, x=2, y=6)
        self.assertEqual(failed.status, "failed")
        self.assertNotIn("dispatch", failed.environment)
        self.driver.api.click.assert_called_once()

    def test_screen_sized_enlargement_still_requires_explicit_coordinates(self):
        self.driver.size.return_value = (800, 480)
        self.driver.grab.return_value = Image.new("RGB", (800, 480), "navy")
        view = self.call("look", crop=[100, 100, 300, 220])
        self.assertEqual(view.environment["image_size"], [800, 480])
        self.assertIn('coordinates="image"', view)
        self.assertFalse(self.call("action", action="click", x=40, y=40).ok)
        self.driver.api.click.assert_not_called()
        self.assertTrue(self.call("action", action="click", coordinates="image", x=40, y=40).ok)
        self.driver.api.click.assert_called_once_with(110, 110, clicks=1, button="left")
        full = self.call("look", crop=[0, 0, 800, 480])
        self.assertNotIn("Only this part", full)

    def test_points_in_a_narrow_panel_find_their_original_pixels(self):
        self.driver.size.return_value = (2560, 1440)
        self.driver.grab.return_value = Image.new("RGB", (2560, 1440), "navy")
        self.assertTrue(self.call("look", crop=[490, 1070, 1030, 1160]).ok)
        for x in (490, 470):
            with self.subTest(x=x):
                result = self.call("action", action="click", coordinates="image", x=str(2 * x + 1), y="137")
                self.assertTrue(result.ok)
                self.driver.api.click.assert_called_with(490 + x, 1138, clicks=1, button="left")

    def test_failed_new_observation_cannot_reuse_the_previous_frame(self):
        self.assertTrue(self.call("look").ok)
        self.assertFalse(self.call("look", crop=[0,0,49,32]).ok)
        self.assertFalse(self.call("action", action="click", x=2, y=3).ok)
        self.driver.api.click.assert_not_called()

    def test_shared_point_and_focus_validation_before_driver(self):
        self.assertTrue(self.call("look").ok)
        for args in (dict(action="click"), dict(action="click", x=2, y=3, button=True),
                     dict(action="focus", parameters={"window_id":False}),
                     dict(action="click", parameters={"x":2, "y":3, "coordinates":"screen"})):
            with self.subTest(args=args):
                self.assertEqual(self.call("action", **args).environment["dispatch"], "not_started")
        self.driver.api.click.assert_not_called()
        self.driver.switch.assert_not_called()

    def test_scaled_watch_requires_an_explicit_pointer_space(self):
        self.driver.size.return_value = (2304, 1440)
        self.driver.grab.return_value = Image.new("RGB", (2304, 1440), "navy")
        view = self.call("watch", frames=2, interval=.1)
        self.assertEqual(view.environment["image_size"], [1152, 720])
        move = dict(action="move", parameters=dict(x=500, y=300))
        self.assertEqual(self.call("action", **move).status, "refused")
        self.driver.api.moveTo.assert_not_called()
        self.assertTrue(self.call("action", coordinates="image", **move).ok)
        self.driver.api.moveTo.assert_called_once_with(1001, 601)

    def test_watch_in_memory_and_no_switch_to_windows_exec(self):
        result = self.call("watch", frames=2, interval=.1, crop=[5,4,12,13])
        self.assertEqual(len(result.frames), 2)
        self.assertIn("Windows", result)
        self.assertFalse(self.call("exec", command="ignored").ok)
        self.driver.api.assert_not_called()

    def test_mid_action_revocation_stops_typing(self):
        self.call("look")
        self.driver.api.write.side_effect = lambda *a, **kw: windows.revoke()
        result = self.call("action", action="type_text", parameters={"text":"abc"})
        self.assertEqual(result.status, "cancelled")
        self.driver.api.write.assert_called_once()
        self.assertTrue(self.session.is_set())

    def test_drag_releases_on_stop(self):
        self.call("look")
        self.driver.api.moveTo.side_effect = [None, None, PermissionError("Stopped")]
        result = self.call("action", action="drag", parameters=dict(x1=1, y1=4, x2=5, y2=12))
        self.assertFalse(result.ok)
        self.driver.user32.mouse_event.assert_called_once_with(4,0,0,0,0)

    def test_pause_reflection_cancel_and_emergency_chord(self):
        with patch.object(tools, "handoff", return_value={"owner":"human"}):
            self.assertFalse(self.call("look").ok)
        token = current_phase.set("reflection")
        try:
            self.assertFalse(self.call("look").ok)
        finally:
            current_phase.reset(token)
        self.operation.cancel.set()
        self.assertFalse(self.call("look").ok)
        self.driver.grab.assert_not_called()
        mock = Mock()
        mock.GetAsyncKeyState.return_value = 0x8000
        windows._monitor(self.session, mock)
        self.assertFalse(windows.status()["enabled"])
