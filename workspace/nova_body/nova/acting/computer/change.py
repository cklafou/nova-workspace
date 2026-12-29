# Last updated: 2026-12-29 11:07:42
# @nova: Let Nova wait until something on a desktop really changes, instead of looking again and again.
"""Compare the screen with the picture she saw last, so a move made while she was thinking is not missed.

A few pixels (a blinking cursor, one digit of a clock) do not count on a whole screen. On a small crop they can,
so a price field works. Frames stay in memory, one per desktop, and go when the work ends or the desktop is taken away.
"""
import threading
import time

EVERY, CALM, LONGEST = 1.0, .4, 120
LEVELS, SHARE, FEWEST = 24, .0002, 12
INPUT_ACTIONS = {"click", "double_click", "triple_click", "drag", "key", "type_text", "scroll"}
AFTER_INPUT = .25, .5  # when to look for the effect of a click or a key, in seconds


class LastFrame:
    """The last visible region she was shown on one desktop. Only the work that saw it may compare with it."""

    def __init__(self):
        self._lock, self._kept, self._crop = threading.Lock(), None, None

    def keep(self, operation, image, crop=None):
        """Call only for a picture that was really accepted and shown."""
        if operation is None:
            return
        # A cropped observation confers no knowledge of pixels outside the crop.
        # Store only that region and its geometry, even for a Windows capture.
        region = tuple(crop) if crop else (0, 0, *image.size)
        grey = (image.crop(region) if crop else image).convert("L")
        with self._lock:
            if operation.cancel.is_set():
                return
            if self._kept is None or self._kept[0] != operation.id:
                operation.at_end.append(lambda key=operation.id: self.forget(key))
            self._kept = operation.id, grey, region, image.size

    def last(self, operation, crop=None):
        with self._lock:
            if not self._kept or not operation or operation.cancel.is_set() or self._kept[0] != operation.id:
                return None
            _, grey, region, size = self._kept
        if region == (0, 0, *size):
            return grey
        if not crop or not (region[0] <= crop[0] and region[1] <= crop[1]
                            and crop[2] <= region[2] and crop[3] <= region[3]):
            return None
        from PIL import Image
        canvas = Image.new("L", size)
        canvas.paste(grey, region[:2])
        return canvas

    def forget(self, only=None):
        with self._lock:
            if only is None or (self._kept and self._kept[0] == only):
                self._kept = None
            if only is None or (self._crop and self._crop[0][0] == only):
                self._crop = None

    def same_part(self, operation, crop):
        """A sentence when she keeps looking at one and the same part, otherwise nothing."""
        key = operation.id if operation else None, tuple(crop) if isinstance(crop, list) else None
        with self._lock:
            times = self._crop[1] + 1 if key[1] and self._crop and self._crop[0] == key else 1
            self._crop = key, times
        return "" if times < 3 else (f"This is look number {times} in a row at the same part. If what you need is "
                                     "not in it, look without crop. ")


def difference(before, after, crop=None):
    """The box that changed, in screen pixels, or None."""
    from PIL import ImageChops
    if before.size != after.size:
        return [0, 0, *after.size]
    left, top, right, bottom = crop or (0, 0, *after.size)
    area = left, top, right, bottom
    moved = ImageChops.difference(before.crop(area), after.crop(area)).point(lambda v: 255 if v > LEVELS else 0)
    if moved.histogram()[255] < max(FEWEST, (right - left) * (bottom - top) * SHARE):
        return None
    box = moved.getbbox()
    return [left + box[0], top + box[1], left + box[2], top + box[3]]


def effect(before, sample, pause):
    """(sentence, box) about what visibly happened after an input. Never a judgement whether it was the right thing.

    On 2026-12-29 she clicked where her stone had been a move earlier. "Input dispatched" was all she heard, so she
    waited 90 seconds for an answer to a move she had never made. A person sees at once that nothing happened."""
    from PIL import ImageChops
    if before is None:
        return "", None
    for seconds in AFTER_INPUT:
        if pause(seconds):
            return "", None
        after = sample()
        if after is None:
            return "", None
        if before.size != after.size:
            return " The screen size changed.", [0, 0, *after.size]
        moved = ImageChops.difference(before, after).point(lambda v: 255 if v > LEVELS else 0)
        count = moved.histogram()[255]
        if count >= FEWEST:
            box = list(moved.getbbox())
            small = "Something small" if count < moved.width * moved.height * SHARE else "The screen"
            return (f" {small} changed inside {box} (screen pixels) after it. "
                    "This may be unrelated. Check the intended result."), box
    return (" Nothing visible changed in the samples. Check where the input landed and allow for a delayed "
            "response. Do not count it as done."), None


def wait(before, seconds, crop, sample, pause):
    """(the picture it started from, changed or not, seconds waited).

    `sample` takes one picture and raises when it may not. `pause` sleeps and returns True on Stop."""
    start = time.monotonic()
    before = before or sample().convert("L")
    if crop and (crop[2] > before.width or crop[3] > before.height):
        raise ValueError("Crop exceeds display.")

    def left():
        return start + seconds - time.monotonic()

    while True:
        now = sample().convert("L")
        while difference(before, now, crop) and left() > 0:  # let an animation finish, or a flash pass
            if pause(min(CALM, left())):
                return before, False, time.monotonic() - start
            later = sample().convert("L")
            calm, now = not difference(now, later, crop), later
            if calm:
                break
        if difference(before, now, crop):
            return before, True, time.monotonic() - start
        if left() <= 0 or pause(min(EVERY, left())):
            return before, False, time.monotonic() - start


def request(args):
    """Seconds and crop of an until_change request, or the sentence that says what is wrong with it."""
    if "frames" in args or "interval" in args:
        return None, None, "Use timed frames or until_change, not both."
    seconds, crop = args.get("until_change"), args.get("crop")
    if type(seconds) not in (int, float) or not 1 <= seconds <= LONGEST:
        return None, None, f"Use until_change with 1 to {LONGEST} seconds."
    if crop is not None and (not isinstance(crop, list) or len(crop) != 4 or any(type(i) is not int for i in crop)
                             or not (0 <= crop[0] < crop[2] and 0 <= crop[1] < crop[3])):
        return None, None, "Invalid crop. Use [left,top,right,bottom]."
    return seconds, crop, ""


def unchanged(seconds, crop, seen):
    # No exact time here: the same wait with the same outcome must read the same.
    since = "the last picture you took" if seen else "the moment this wait began. You have not seen that screen yet"
    return (f"No change detected in {seconds:g} seconds" + (f" inside {crop}" if crop else "")
            + f", compared with {since}. Very small changes are not noticed. "
            "Wait again if the job is still open, or look.")


def report(before, crop, waited, seen):
    """What to say above the picture. It is asked with that very picture, so the two always agree."""
    def about(image):
        box = difference(before, image.convert("L"), crop)
        if not box:
            return "Something changed, but it was back as before when this picture was taken. "
        when = (f"Changed after {waited:.0f} seconds." if waited >= 2 or not seen else
                "Already different from the last picture you took, perhaps through your own last action.")
        return f"{when} What changed lies inside {box} (screen pixels). This is how it looks now. "
    return about
