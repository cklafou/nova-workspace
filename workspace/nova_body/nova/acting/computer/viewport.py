# @nova: Validate visible desktop targets and map points from the most recent image to the actual display.
# Last updated: 2026-12-29 00:34:25
"""Driver-independent, pre-dispatch checks. Never infer the origin of a cropped point."""
import json


class InvalidInput(ValueError):
    """Argument validation failed before dispatch."""


class StaleView(PermissionError):
    """The current window or desktop no longer matches the observation."""


POINTER = {"move", "click", "double_click", "triple_click", "drag"}
POINT_FIELDS = {"x", "y", "x1", "y1", "x2", "y2", "button"}


def parameters(args, view):
    """Resolve the same pointer and focus arguments for every desktop."""
    action = args.get("action")
    if not isinstance(action, str):
        raise InvalidInput("Choose a desktop action by name.")
    params = args.get("parameters", {})
    if isinstance(params, str):
        try:
            params = json.loads(params)
        except ValueError as exc:
            raise InvalidInput("parameters must be a JSON object.") from exc
    if not isinstance(params, dict):
        raise InvalidInput("parameters must be an object.")
    params = dict(params)
    flat = {k: args[k] for k in POINT_FIELDS if k in args}
    if flat:
        if "parameters" in args or action not in POINTER:
            raise InvalidInput("Do not mix top-level pointer fields and parameters or other actions.")
        params = flat
    if "coordinates" in params:
        raise InvalidInput("Set coordinates at the top level, outside parameters.")
    for key in POINT_FIELDS | {"clicks", "window_id"}:
        n = params.get(key)
        if isinstance(n, str) and n.isdecimal() and len(n) <= 20:
            params[key] = int(n)
    if action == "focus":
        if set(params) != {"window_id"} or type(params["window_id"]) is not int or params["window_id"] <= 0:
            raise InvalidInput("Use a visible window_id from windows in parameters.")
    if action == "scroll":
        count, up = params.get("clicks", 3), params.get("up", False)
        if (params.keys() - {"clicks", "up"} or type(count) is not int
                or not 1 <= count <= 50 or type(up) is not bool):
            raise InvalidInput("Use 1 to 50 clicks and a boolean up.")
    if action not in POINTER:
        if params.keys() & POINT_FIELDS:
            raise InvalidInput("This action does not take pointer fields.")
        return params

    if not view:
        raise PermissionError("Look at this desktop again with computer_look before input.")
    if view["image_size"] != view["screen_size"] and "coordinates" not in args:
        raise PermissionError(
            'No input sent. After a cropped or scaled view set top-level coordinates="image" '
            'for pixels in the last image, or coordinates="screen" for physical pixels.')
    space = args.get("coordinates", "screen")
    if space not in ("screen", "image"):
        raise InvalidInput("Use coordinates screen or image.")
    axes = ("1", "2") if action == "drag" else ("",)
    allowed = {axis + suffix for axis in "xy" for suffix in axes}
    if action == "click":
        allowed.add("button")
        button = params.get("button", 1)
        if type(button) is not int or button not in (1, 2, 3):
            raise InvalidInput("Choose button 1, 2 or 3.")
    if params.keys() - allowed:
        raise InvalidInput("Unexpected fields in pointer parameters. Only click accepts button.")
    for suffix in axes:
        key_x, key_y = "x" + suffix, "y" + suffix
        x, y = params.get(key_x), params.get(key_y)
        if type(x) is not int or type(y) is not int:
            raise InvalidInput("Supply integer x and y together in parameters, or x1,y1,x2,y2 for drag.")
        if space == "image":
            w, h = view["image_size"]
            left, top, right, bottom = view["viewport"]
            if not (0 <= x < w and 0 <= y < h):
                raise InvalidInput(f"Point outside image. Use x=0..{w-1}, y=0..{h-1} in the last view.")
            # Choose the display pixel containing the image pixel's centre.
            x = left + ((2*x+1)*(right-left)) // (2*w)
            y = top + ((2*y+1)*(bottom-top)) // (2*h)
        width, height = view["screen_size"]
        if not (0 <= x < width and 0 <= y < height):
            raise InvalidInput(f"Use screen pixels in x=0..{width-1}, y=0..{height-1}.")
        params[key_x], params[key_y] = x, y
    return params


def require_same_view(seen, current):
    if not seen or not seen[0] or seen != current:
        raise StaleView("Focus or size changed. Use computer_look on this desktop again.")


def visible_window(window_id, windows):
    if not any(str(window["id"]) == str(window_id) for window in windows):
        raise InvalidInput("Choose a visible window id returned by windows.")
    return window_id
