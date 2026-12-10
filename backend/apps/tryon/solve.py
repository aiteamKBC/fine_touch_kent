"""
Camera from a desk photo: the customer taps the four corners of the desk top, we know how wide
the desk is, and from that we recover where the camera stood and how it looked at the desk.

Plain Python (no numpy) so it runs in Django, is unit-tested, and Blender only receives numbers.

World axes (metres, same as Blender): X along the desk's front edge (left → right in the photo),
Y from the front edge to the back edge, Z up. The desk top is the rectangle
(0, 0, 0) – (width, depth, 0). Image axes: x right, y down, in pixels.
"""

import math

# A phone's main camera is about 26 mm in 35 mm terms: used when neither the photo's EXIF nor the
# desk's edges tell us the focal length.
FALLBACK_35MM = 26.0


def focal_from_35mm(focal_35mm, width_px, height_px):
    """Focal length in pixels from a 35 mm-equivalent focal length (EXIF FocalLengthIn35mmFilm)."""
    return focal_35mm / 36.0 * max(width_px, height_px)


class SolveError(ValueError):
    """The four points do not describe a desk top the camera could have seen."""


# ----------------------------------------------------------------------------- small linear algebra


def _sub(a, b):
    return [a[i] - b[i] for i in range(len(a))]


def _dot(a, b):
    return sum(a[i] * b[i] for i in range(len(a)))


def _norm(a):
    return math.sqrt(_dot(a, a))


def _scale(a, s):
    return [x * s for x in a]


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def _solve_linear(m, v):
    """Gaussian elimination with partial pivoting; m is n×n, v has n entries."""
    n = len(v)
    a = [row[:] + [v[i]] for i, row in enumerate(m)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(a[r][col]))
        if abs(a[pivot][col]) < 1e-12:
            raise SolveError("degenerate corners")
        a[col], a[pivot] = a[pivot], a[col]
        for r in range(n):
            if r != col:
                f = a[r][col] / a[col][col]
                a[r] = [a[r][k] - f * a[col][k] for k in range(n + 1)]
    return [a[i][n] / a[i][i] for i in range(n)]


# ----------------------------------------------------------------------------- corners


def order_corners(points):
    """Return the four points as front-left, front-right, back-right, back-left.

    The front edge is the one lowest in the photo (closest to the camera)."""
    if len(points) != 4:
        raise SolveError("four corners are needed")
    cx = sum(p[0] for p in points) / 4
    cy = sum(p[1] for p in points) / 4
    ring = sorted(points, key=lambda p: math.atan2(p[1] - cy, p[0] - cx))
    # Convex, no repeated points: every turn has the same sign.
    turns = []
    for i in range(4):
        a, b, c = ring[i], ring[(i + 1) % 4], ring[(i + 2) % 4]
        turns.append((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]))
    if not (all(t > 0 for t in turns) or all(t < 0 for t in turns)):
        raise SolveError("the corners do not form a four-sided shape")
    front = max(range(4), key=lambda i: ring[i][1] + ring[(i + 1) % 4][1])
    a, b, c, d = (ring[(front + k) % 4] for k in range(4))
    if a[0] > b[0]:
        a, b, c, d = b, a, d, c
    return [a, b, c, d]


def _homography(square_to):
    """3×3 H with H·(u, v, 1) ∝ (x, y, 1) for the unit square's corners → the four points."""
    src = [(0, 0), (1, 0), (1, 1), (0, 1)]
    rows, rhs = [], []
    for (u, v), (x, y) in zip(src, square_to):
        rows.append([u, v, 1, 0, 0, 0, -u * x, -v * x])
        rhs.append(x)
        rows.append([0, 0, 0, u, v, 1, -u * y, -v * y])
        rhs.append(y)
    h = _solve_linear(rows, rhs) + [1.0]
    return [h[0:3], h[3:6], h[6:9]]


def _vanishing(p, q, r, s):
    """Where line p-q meets line r-s, or None when they are (nearly) parallel."""
    l1 = _cross([p[0], p[1], 1], [q[0], q[1], 1])
    l2 = _cross([r[0], r[1], 1], [s[0], s[1], 1])
    v = _cross(l1, l2)
    if abs(v[2]) < 1e-9 * max(abs(v[0]), abs(v[1]), 1):
        return None
    return [v[0] / v[2], v[1] / v[2]]


# ----------------------------------------------------------------------------- camera


def solve_camera(corners_px, width_px, height_px, desk_width_m, focal_px_hint=None):
    """Camera for a photo of width_px × height_px whose desk top has the given corners.

    focal_px_hint: the focal length in pixels when the photo says it (EXIF); it beats any guess.
    Returns focal length (pixels and mm on a 36 mm sensor), camera position in world metres, a
    3×3 Blender camera rotation (camera → world, Blender camera axes), and the desk depth.
    """
    if desk_width_m <= 0:
        raise SolveError("desk width must be positive")
    p0, p1, p2, p3 = order_corners(corners_px)
    cx, cy = width_px / 2, height_px / 2
    side = max(width_px, height_px)

    # Focal length: the photo's EXIF when present; else from the two vanishing points of the
    # desk's edges; a straight-on photo has (nearly) parallel edges and gives none, then a
    # typical phone camera is assumed.
    f = focal_from_35mm(FALLBACK_35MM, width_px, height_px)
    source = "typical"
    if focal_px_hint and 0.3 * side <= focal_px_hint <= 5 * side:
        f, source = focal_px_hint, "exif"
    else:
        v1 = _vanishing(p0, p1, p3, p2)
        v2 = _vanishing(p0, p3, p1, p2)
        if v1 and v2:
            f2 = -_dot(_sub(v1, [cx, cy]), _sub(v2, [cx, cy]))
            if f2 > 0 and 0.3 * side <= math.sqrt(f2) <= 4 * side:
                f, source = math.sqrt(f2), "edges"

    h = _homography([p0, p1, p2, p3])
    # K⁻¹·H = [λW·r1, λD·r2, λ·t]
    cols = [[h[0][j], h[1][j], h[2][j]] for j in range(3)]
    m = [[(c[0] - cx * c[2]) / f, (c[1] - cy * c[2]) / f, c[2]] for c in cols]
    a1, a2, a3 = m
    if a3[2] < 0:  # the desk must be in front of the camera
        a1, a2, a3 = _scale(a1, -1), _scale(a2, -1), _scale(a3, -1)
    lam = _norm(a1) / desk_width_m
    if lam < 1e-12:
        raise SolveError("degenerate corners")
    depth = _norm(a2) / lam
    r1 = _scale(a1, 1 / _norm(a1))
    r2 = _sub(a2, _scale(r1, _dot(r1, a2)))
    if _norm(r2) < 1e-9:
        raise SolveError("degenerate corners")
    r2 = _scale(r2, 1 / _norm(r2))
    r3 = _cross(r1, r2)
    t = _scale(a3, 1 / lam)

    # R maps world → camera (OpenCV axes: x right, y down, z forward); its rows are the world
    # axes seen from the camera, so the camera centre is C = −Rᵀ·t.
    rt = [[r1[i], r2[i], r3[i]] for i in range(3)]  # R, rows i
    position = [-(rt[0][k] * t[0] + rt[1][k] * t[1] + rt[2][k] * t[2]) for k in range(3)]
    if position[2] <= 0.05:
        raise SolveError("the camera would be below the desk top")
    if not (0.1 <= depth <= 5):
        raise SolveError("the desk depth comes out implausible")

    # Blender camera → world: Rᵀ with the camera's y and z flipped (Blender looks down −Z, Y up).
    flip = [1, -1, -1]
    rotation = [[rt[j][i] * flip[j] for j in range(3)] for i in range(3)]
    return {
        "focal_px": f,
        "focal_source": source,
        "lens_mm": f * 36 / width_px,
        "sensor_mm": 36,
        "position": position,
        "rotation": rotation,
        "desk_width": desk_width_m,
        "desk_depth": depth,
        "corners": [p0, p1, p2, p3],
    }


def light_direction(camera, azimuth_deg, elevation_deg):
    """Unit vector from the desk toward the light.

    azimuth 0 = light from behind the photographer, 90 = from the right of the photo,
    180 = from the back of the room, 270 = from the left; elevation above the desk top."""
    cx, cy = camera["desk_width"] / 2, camera["desk_depth"] / 2
    front = [camera["position"][0] - cx, camera["position"][1] - cy]
    n = math.hypot(*front) or 1.0
    front = [front[0] / n, front[1] / n]
    a = math.radians(azimuth_deg)
    flat = [front[0] * math.cos(a) - front[1] * math.sin(a), front[0] * math.sin(a) + front[1] * math.cos(a)]
    e = math.radians(max(5.0, min(89.0, elevation_deg)))
    return [flat[0] * math.cos(e), flat[1] * math.cos(e), math.sin(e)]
