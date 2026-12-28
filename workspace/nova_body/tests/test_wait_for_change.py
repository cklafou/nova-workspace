# Last updated: 2026-12-29 07:28:02
# @nova: Verify waiting for a change on both desktops with simulated screens: news, no news, small noise, Stop and handoff.
import io
import sys
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import test_desktop_work as guest
import test_windows_control as host
from nova.acting.computer import change, tools, windows
from nova.runtime.operations import Operation, current_operation


def board(piece=(400, 400), caret=False, clock="02:15"):
    image = Image.new("RGB", (1600, 900), "teal")
    draw = ImageDraw.Draw(image)
    draw.rectangle((*piece, piece[0] + 60, piece[1] + 60), fill="white")
    draw.text((1500, 5), clock, fill="white")
    if caret:
        draw.line((900, 100, 900, 118), fill="black")
    return image


def png(image):
    stream = io.BytesIO()
    image.save(stream, "PNG")
    return stream.getvalue()


class Quick(unittest.TestCase):
    """No real waiting: seconds pass only when the code sleeps."""

    def no_waiting(self):
        self.now = 0.0

        def sleep(seconds):
            self.now += seconds
            return self.stop.is_set()
        self.stop = threading.Event()
        for stub in (patch.object(change.time, "monotonic", side_effect=lambda: self.now),
                     patch.object(threading.Event, "wait", lambda event, seconds=None: sleep(seconds) or event.is_set())):
            stub.start()
            self.addCleanup(stub.stop)
        self.addCleanup(tools._guest_frame.forget)
        self.addCleanup(windows._last_frame.forget)


class Guest(Quick):
    def setUp(self):
        guest.GuestControls.setUp(self)
        self.no_waiting()
        self.screens = [board()]
        self.h.look.side_effect = lambda: png(self.screens.pop(0) if len(self.screens) > 1 else self.screens[0])

    def watch(self, **args):
        return tools.call("computer_watch", args)

    def test_it_returns_when_the_other_side_moves(self):
        tools.call("computer_look", {})
        self.screens = [board()] * 20 + [board((700, 400))]
        result = self.watch(until_change=60)
        self.assertTrue(result.ok, result)
        self.assertIn("Changed after 20 seconds", result)
        self.assertIn("[400, 400, 761, 461]", result)  # where it was and where it is
        self.assertEqual(len(result.artifacts), 1)
        self.h.click.return_value = (0, "")
        self.assertTrue(tools.call("computer_action", {"action": "click", "x": 5, "y": 5}).ok)  # she may act on it at once

    def test_a_move_made_while_she_was_thinking_is_not_missed(self):
        tools.call("computer_look", {})
        self.screens = [board((700, 400))]
        result = self.watch(until_change=60)
        self.assertIn("Already different from the last picture you took", result)
        self.assertLess(self.now, 2)

    def test_a_cursor_and_a_clock_are_not_a_change_but_a_small_crop_sees_them(self):
        tools.call("computer_look", {})
        self.screens = [board(caret=True, clock="02:47")]
        result = self.watch(until_change=30)
        self.assertTrue(result.ok)
        self.assertIn("No change detected in 30 seconds, compared with the last picture you took", result)
        self.assertEqual(result.environment["watch"], "unchanged")
        self.assertFalse(result.artifacts)
        self.assertEqual(result, self.watch(until_change=30))  # the same outcome reads the same: no news
        self.assertGreaterEqual(self.now, 60)
        self.assertIn("lies inside [15", self.watch(until_change=30, crop=[1480, 0, 1560, 20]))

    def test_outside_the_crop_does_not_count(self):
        tools.call("computer_look", {})
        self.screens = [board((700, 400))]
        self.assertIn("No change detected in 5 seconds inside [0, 0, 300, 300]", self.watch(until_change=5, crop=[0, 0, 300, 300]))

    def test_it_waits_for_an_animation_to_finish(self):
        tools.call("computer_look", {})
        self.screens = [board()] + [board((x, 400)) for x in (450, 500, 550, 600)] + [board((640, 400))]
        self.assertIn("[400, 400, 701, 461]", self.watch(until_change=60))

    def test_stop_ends_it_and_bad_requests_never_look(self):
        for args in ({"until_change": 0}, {"until_change": 900}, {"until_change": "60"}, {"until_change": 5, "crop": [5, 5, 1, 1]}):
            self.assertEqual(self.watch(**args).status, "failed", args)
        self.h.look.assert_not_called()
        self.assertEqual(self.watch(until_change=5, crop=[0, 0, 9000, 10]).status, "failed")
        operation = current_operation.get()
        self.h.look.side_effect = lambda: operation.cancel.set() or png(board())
        self.assertEqual(self.watch(until_change=60).status, "cancelled")
        self.assertLess(self.now, 3)

    def test_a_flash_that_passes_is_not_a_change(self):
        tools.call("computer_look", {})
        self.screens = [board()] * 3 + [board((700, 400))] + [board()]
        self.assertIn("No change detected in 20 seconds", self.watch(until_change=20))

    def test_the_words_always_fit_the_picture_that_comes_with_them(self):
        tools.call("computer_look", {})
        self.screens = [board((700, 400))] * 2 + [board()]  # back again just before the picture she gets
        self.assertIn("it was back as before when this picture was taken", self.watch(until_change=20))

    def test_the_first_wait_does_not_claim_an_earlier_picture(self):
        self.assertIn("You have not seen that screen yet", self.watch(until_change=5))

    def test_handoff_ends_the_wait(self):
        with patch.object(tools, "handoff", side_effect=[{"owner": "nova"}] * 5 + [{"owner": "human"}] * 9):
            result = self.watch(until_change=60)
        self.assertEqual(result.status, "refused")
        self.assertLess(self.now, 4)

    def test_the_desktop_is_free_between_two_samples(self):
        free = []

        def pause(seconds):
            free.append(tools._guest_driver.locked())
            self.now += seconds
            return False
        with patch.object(current_operation.get(), "cancel", guest.Mock(wait=pause, is_set=lambda: False)):
            self.watch(until_change=5)
        self.assertTrue(free)
        self.assertNotIn(True, free)

    def test_the_frame_goes_with_the_work_and_never_without_one(self):
        operation = current_operation.get()
        tools.call("computer_look", {})
        self.assertIsNotNone(tools._guest_frame.last(operation))
        self.assertIsNone(tools._guest_frame.last(Operation()))
        for drop in operation.at_end:
            drop()
        self.assertIsNone(tools._guest_frame._kept)
        token = current_operation.set(None)
        try:
            tools.call("computer_look", {})
        finally:
            current_operation.reset(token)
        self.assertIsNone(tools._guest_frame._kept)

    def test_a_crop_says_that_it_is_only_a_part(self):
        crop = {"crop": [140, 330, 700, 560]}
        views = [tools.call("computer_look", crop) for _ in range(3)]
        self.assertIn("Only this part of the screen, about 9% of it", views[0])
        self.assertNotIn("in a row", views[1])
        self.assertIn("look number 3 in a row", views[2])
        self.assertNotIn("Only this part", tools.call("computer_look", {}))
        self.assertNotIn("in a row", tools.call("computer_look", crop))


class Host(Quick):
    def setUp(self):
        host.WindowsControl.setUp(self)
        self.no_waiting()
        self.driver.size.return_value = (1600, 900)
        self.driver.grab.side_effect = None
        self.driver.grab.return_value = board()

    def watch(self, **args):
        return tools.call("computer_watch", {"target": "host", **args})

    def test_a_change_comes_back_as_a_picture_in_memory(self):
        tools.call("computer_look", {"target": "host"})
        self.driver.grab.side_effect = [board()] * 6 + [board((700, 400))] * 9
        result = self.watch(until_change=60)
        self.assertTrue(result.ok, result)
        self.assertIn("Changed after", result)
        self.assertEqual(len(result.frames), 1)
        self.assertFalse(result.artifacts)

    def test_no_change_and_no_sharing(self):
        self.assertIn("No change detected in 10 seconds", self.watch(until_change=10))
        self.assertTrue(tools.call("computer_look", {"target": "host"}).ok)
        self.assertIsNotNone(windows._last_frame._kept)
        windows.revoke()
        self.assertIsNone(windows._last_frame._kept)
        self.assertEqual(self.watch(until_change=10).status, "refused")

    def test_a_frame_taken_while_sharing_ends_is_never_kept(self):
        self.driver.grab.side_effect = lambda: windows.revoke() or board()
        self.assertFalse(tools.call("computer_look", {"target": "host"}).ok)
        self.assertIsNone(windows._last_frame._kept)

    def test_a_wait_never_crosses_into_a_new_sharing_session(self):
        tools.call("computer_look", {"target": "host"})
        self.driver.grab.side_effect = [board((700, 400))] * 9
        real = change.wait

        def swap(*args):
            answer = real(*args)
            self.session.set()
            windows._session = threading.Event()  # switched off and on again
            return answer
        with patch.object(change, "wait", side_effect=swap):
            self.assertFalse(self.watch(until_change=20).ok)
        self.assertEqual(self.driver.grab.call_count, 3)  # the look and two samples, no third capture after the switch

    def test_partial_image_cannot_supply_an_unseen_baseline(self):
        crop = [100, 130, 310, 450]
        self.assertTrue(tools.call("computer_look", {"target": "host", "crop": crop}).ok)
        frame = windows._last_frame
        self.assertEqual(frame._kept[1].size, (210, 320))
        self.assertIsNone(frame.last(self.operation))
        self.assertIsNone(frame.last(self.operation, [98, 130, 310, 450]))
        sub = frame.last(self.operation, [110, 140, 120, 150])
        self.assertIsNotNone(sub)
        self.assertEqual(sub.getpixel((400, 400)), 0)
        self.assertIn("not seen that screen", self.watch(until_change=1))
        self.assertIn("last picture you took", self.watch(until_change=1, crop=crop))
        windows.revoke()
        self.assertIsNone(frame._kept)
        self.assertIsNone(frame._crop)

    def test_focus_change_during_sample_refuses_it(self):
        self.driver.focus.side_effect = [99, 100]
        self.assertEqual(self.watch(until_change=1).status, "refused")
        self.driver.grab.assert_called_once()

    def test_mixed_watch_modes_cannot_silently_change_the_wait(self):
        self.assertFalse(self.watch(until_change=30, frames=2).ok)
        self.assertFalse(self.watch(until_change=30, interval=.4).ok)
        self.driver.grab.assert_not_called()

    def test_a_locked_screen_is_refused(self):
        self.driver.focus.return_value = 0
        self.assertEqual(self.watch(until_change=20).status, "refused")

    def test_revoked_or_taken_over_while_waiting(self):
        self.driver.grab.side_effect = lambda: windows.revoke() or board()
        self.assertEqual(self.watch(until_change=60).status, "cancelled")
        with patch.object(windows, "_session", threading.Event()), \
                patch.object(tools, "handoff", side_effect=[{"owner": "nova"}] * 3 + [{"owner": "human"}] * 9):
            self.driver.grab.side_effect = None
            self.assertEqual(self.watch(until_change=60).status, "refused")
        self.assertLess(self.now, 5)


class WorkEnds(unittest.IsolatedAsyncioTestCase):
    async def test_one_cleanup_error_cannot_prevent_frame_cleanup_or_context_reset(self):
        from nova.runtime.operations import Operations
        registry, frame = Operations(), change.LastFrame()

        async def work():
            op = current_operation.get()
            op.at_end.append(lambda: 1 / 0)
            frame.keep(op, board())
            return op

        op = await registry.run(work())
        self.assertEqual(op.at_end, [])
        self.assertIn("ZeroDivisionError", op.cleanup_errors)
        self.assertIsNone(frame._kept)
        self.assertIsNone(current_operation.get())
        self.assertEqual(registry.active, {})

    async def test_the_end_of_the_work_drops_what_was_kept_for_it(self):
        from nova.runtime.operations import operations
        frame = change.LastFrame()

        async def work():
            frame.keep(current_operation.get(), board())
            self.assertIsNotNone(frame._kept)
        await operations.run(work())
        self.assertIsNone(frame._kept)


if __name__ == "__main__":
    unittest.main()
