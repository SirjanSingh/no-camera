"""Camera motion maths: speed profiles, splines, arc length, lenses, orientation, springs.

Pure standard library. World space is right handed and Y up (the Three.js and glTF convention);
a camera looks down its local -Z with local +Y up, which is also how Blender cameras work.
Distances are metres, angles are degrees at the interface, quaternions are (x, y, z, w).
"""
from __future__ import annotations

import bisect
import math

Vec = tuple  # (x, y, z)


def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def mul(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def length(a):
    return math.sqrt(dot(a, a))


def norm(a):
    n = length(a)
    if n < 1e-12:
        raise ValueError("cannot normalise a zero vector (camera and target coincide?)")
    return mul(a, 1.0 / n)


def lerp(a, b, u):
    return a + (b - a) * u


def lerp3(a, b, u):
    return (lerp(a[0], b[0], u), lerp(a[1], b[1], u), lerp(a[2], b[2], u))


def log_lerp(a, b, u):
    """Geometric interpolation: equal steps of u give equal ratios (zoom, apparent size)."""
    if a <= 0 or b <= 0:
        raise ValueError("log interpolation needs positive values")
    return a * (b / a) ** u


# ---------------------------------------------------------------- speed profiles

# Peak speed divided by average speed for each closed-form profile.
PEAK_FACTOR = {"linear": 1.0, "smoothstep": 1.5, "minjerk": 1.875, "sine": math.pi / 2}


def _ramp_distance(s):
    """Integral of the smootherstep velocity ramp 6s^5 - 15s^4 + 10s^3; equals 0.5 at s = 1."""
    return s ** 4 * (s * s - 3.0 * s + 2.5)


def profile_position(t, profile=None):
    """Fraction of the move completed at fraction t of its duration (both 0..1)."""
    profile = profile or {"type": "minjerk"}
    kind = profile.get("type", "minjerk")
    t = min(1.0, max(0.0, t))
    if kind == "linear":
        return t
    if kind == "smoothstep":
        return t * t * (3.0 - 2.0 * t)
    if kind == "minjerk":  # minimum-jerk point to point movement, identical to Perlin's quintic fade
        return t ** 3 * (10.0 - 15.0 * t + 6.0 * t * t)
    if kind == "sine":
        return 0.5 - 0.5 * math.cos(math.pi * t)
    if kind == "trapezoid":
        a, b = float(profile.get("ease_in", 0.25)), float(profile.get("ease_out", 0.35))
        if a < 0 or b < 0 or a + b > 1.0 + 1e-9:
            raise ValueError("trapezoid needs ease_in >= 0, ease_out >= 0 and ease_in + ease_out <= 1")
        v = 1.0 / (1.0 - (a + b) / 2.0)  # cruise speed
        if a > 0 and t < a:
            return v * a * _ramp_distance(t / a)
        if b > 0 and t > 1.0 - b:
            return 1.0 - v * b * _ramp_distance((1.0 - t) / b)
        return v * (a / 2.0 + (t - a))
    raise ValueError(f"unknown profile type {kind!r}; use linear, smoothstep, minjerk, sine or trapezoid")


def profile_peak_factor(profile=None):
    profile = profile or {"type": "minjerk"}
    kind = profile.get("type", "minjerk")
    if kind == "trapezoid":
        a, b = float(profile.get("ease_in", 0.25)), float(profile.get("ease_out", 0.35))
        return 1.0 / (1.0 - (a + b) / 2.0)
    if kind not in PEAK_FACTOR:
        raise ValueError(f"unknown profile type {kind!r}")
    return PEAK_FACTOR[kind]


# ---------------------------------------------------------------- Catmull-Rom

ALPHA = {"uniform": 0.0, "centripetal": 0.5, "chordal": 1.0}


class CatmullRom:
    """Catmull-Rom spline through every point, with the same end handling as Three.js.

    `curve` is uniform, centripetal or chordal (knot spacing = distance ** alpha).
    Uniform here equals Three.js curveType 'catmullrom' with tension 0.5.
    """

    def __init__(self, points, curve="centripetal", closed=False):
        if len(points) < 2:
            raise ValueError("a spline needs at least two points")
        if curve not in ALPHA:
            raise ValueError(f"curve must be one of {sorted(ALPHA)}")
        self.points = [tuple(float(c) for c in p) for p in points]
        self.alpha = ALPHA[curve]
        self.closed = closed
        self.segments = len(self.points) if closed else len(self.points) - 1

    def _control(self, i):
        pts, n = self.points, len(self.points)
        if self.closed:
            return pts[(i - 1) % n], pts[i % n], pts[(i + 1) % n], pts[(i + 2) % n]
        p1, p2 = pts[i], pts[i + 1]
        p0 = pts[i - 1] if i > 0 else sub(mul(pts[0], 2.0), pts[1])
        p3 = pts[i + 2] if i + 2 < n else sub(mul(pts[-1], 2.0), pts[-2])
        return p0, p1, p2, p3

    def point(self, t):
        """Position at raw parameter t in 0..1. Equal steps of t are NOT equal distances."""
        x = min(1.0, max(0.0, t)) * self.segments
        i = min(int(x), self.segments - 1)
        w = x - i
        p0, p1, p2, p3 = self._control(i)
        d0, d1, d2 = (length(sub(b, a)) ** self.alpha for a, b in ((p0, p1), (p1, p2), (p2, p3)))
        d1 = d1 if d1 >= 1e-4 else 1.0
        d0 = d0 if d0 >= 1e-4 else d1
        d2 = d2 if d2 >= 1e-4 else d1
        out = []
        for k in range(3):
            x0, x1, x2, x3 = p0[k], p1[k], p2[k], p3[k]
            m1 = ((x1 - x0) / d0 - (x2 - x0) / (d0 + d1) + (x2 - x1) / d1) * d1
            m2 = ((x2 - x1) / d1 - (x3 - x1) / (d1 + d2) + (x3 - x2) / d2) * d1
            c2 = -3 * x1 + 3 * x2 - 2 * m1 - m2
            c3 = 2 * x1 - 2 * x2 + m1 + m2
            out.append(x1 + m1 * w + c2 * w * w + c3 * w ** 3)
        return tuple(out)


class ArcLength:
    """Reparameterise any curve function t -> point so that equal steps are equal distances."""

    def __init__(self, fn, divisions=4000):
        if divisions < 1:
            raise ValueError("divisions must be at least 1")
        self.fn = fn
        self.ts = [i / divisions for i in range(divisions + 1)]
        self.lengths = [0.0]
        previous = fn(0.0)
        for t in self.ts[1:]:
            current = fn(t)
            self.lengths.append(self.lengths[-1] + length(sub(current, previous)))
            previous = current
        self.total = self.lengths[-1]

    def t_at(self, fraction):
        """Raw parameter at a fraction 0..1 of the total length."""
        if self.total <= 0:
            return 0.0
        s = min(1.0, max(0.0, fraction)) * self.total
        i = min(max(bisect.bisect_left(self.lengths, s), 1), len(self.lengths) - 1)
        s0, s1 = self.lengths[i - 1], self.lengths[i]
        w = 0.0 if s1 == s0 else (s - s0) / (s1 - s0)
        return lerp(self.ts[i - 1], self.ts[i], w)

    def point_at(self, fraction):
        return self.fn(self.t_at(fraction))


# ---------------------------------------------------------------- rigs as curves

def orbit_point(center, radius, azimuth_deg, height=0.0):
    """Azimuth 0 is on +Z of the centre (in front), 90 is on +X."""
    a = math.radians(azimuth_deg)
    return (center[0] + radius * math.sin(a), center[1] + height, center[2] + radius * math.cos(a))


def crane_point(pivot, arm_length, swing_deg, boom_deg):
    """Camera end of a jib: swing is azimuth about the pivot, boom is elevation above horizontal."""
    s, b = math.radians(swing_deg), math.radians(boom_deg)
    return (pivot[0] + arm_length * math.cos(b) * math.sin(s),
            pivot[1] + arm_length * math.sin(b),
            pivot[2] + arm_length * math.cos(b) * math.cos(s))


# ---------------------------------------------------------------- lens

def horizontal_fov(focal_mm, sensor_width_mm=36.0):
    return math.degrees(2.0 * math.atan(sensor_width_mm / (2.0 * focal_mm)))


def vertical_fov(focal_mm, sensor_width_mm=36.0, aspect=16 / 9):
    """Vertical field of view when the sensor width is fitted to the frame width."""
    return math.degrees(2.0 * math.atan(sensor_width_mm / aspect / (2.0 * focal_mm)))


def focal_pixels(focal_mm, width_px, sensor_width_mm=36.0):
    return width_px * focal_mm / sensor_width_mm


def dolly_zoom_focal(focal0_mm, distance0, distance):
    """Focal length that keeps a subject at `distance` the size it had at `distance0`."""
    if distance0 <= 0 or distance <= 0:
        raise ValueError("dolly zoom distances must be positive")
    return focal0_mm * distance / distance0


# ---------------------------------------------------------------- orientation

def look_basis(position, target, roll_deg=0.0, up=(0.0, 1.0, 0.0)):
    """Camera right, up and back (+Z) axes. Matches Three.js Camera.lookAt, then rolls.

    Positive roll rotates the camera anticlockwise about its own +Z (the image turns clockwise).
    """
    back = norm(sub(position, target))
    side = cross(up, back)
    if length(side) < 1e-6:
        raise ValueError("camera looks straight along the up vector; tilt the target off the pole")
    right = norm(side)
    upward = cross(back, right)
    if roll_deg:
        c, s = math.cos(math.radians(roll_deg)), math.sin(math.radians(roll_deg))
        right, upward = add(mul(right, c), mul(upward, s)), sub(mul(upward, c), mul(right, s))
    return right, upward, back


def quat_from_basis(right, upward, back):
    m00, m01, m02 = right[0], upward[0], back[0]
    m10, m11, m12 = right[1], upward[1], back[1]
    m20, m21, m22 = right[2], upward[2], back[2]
    trace = m00 + m11 + m22
    if trace > 0:
        s = 0.5 / math.sqrt(trace + 1.0)
        return ((m21 - m12) * s, (m02 - m20) * s, (m10 - m01) * s, 0.25 / s)
    if m00 > m11 and m00 > m22:
        s = 2.0 * math.sqrt(1.0 + m00 - m11 - m22)
        return (0.25 * s, (m01 + m10) / s, (m02 + m20) / s, (m21 - m12) / s)
    if m11 > m22:
        s = 2.0 * math.sqrt(1.0 + m11 - m00 - m22)
        return ((m01 + m10) / s, 0.25 * s, (m12 + m21) / s, (m02 - m20) / s)
    s = 2.0 * math.sqrt(1.0 + m22 - m00 - m11)
    return ((m02 + m20) / s, (m12 + m21) / s, 0.25 * s, (m10 - m01) / s)


def quat_mul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw,
            aw * bw - ax * bx - ay * by - az * bz)


def quat_conj(q):
    return (-q[0], -q[1], -q[2], q[3])


def quat_rotate(q, v):
    return quat_mul(quat_mul(q, (v[0], v[1], v[2], 0.0)), quat_conj(q))[:3]


def quat_axis_angle(axis, degrees):
    a = norm(axis)
    h = math.radians(degrees) / 2.0
    return (a[0] * math.sin(h), a[1] * math.sin(h), a[2] * math.sin(h), math.cos(h))


def rotation_between(q0, q1):
    """Rotation from q0 to q1 as a vector in q0's camera space (pitch, yaw, roll) in degrees."""
    d = quat_mul(quat_conj(q0), q1)
    if d[3] < 0:
        d = tuple(-c for c in d)
    n = math.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2)
    if n < 1e-12:
        return (0.0, 0.0, 0.0)
    angle = math.degrees(2.0 * math.atan2(n, d[3]))
    return (d[0] / n * angle, d[1] / n * angle, d[2] / n * angle)


def project(point, position, quaternion, focal_mm, sensor_width_mm, width, height):
    """Pinhole projection to pixels, origin top left. Returns None when behind the camera."""
    local = quat_rotate(quat_conj(quaternion), sub(point, position))
    if local[2] >= -1e-6:
        return None
    f = focal_pixels(focal_mm, width, sensor_width_mm)
    return (width / 2.0 + f * local[0] / -local[2], height / 2.0 - f * local[1] / -local[2])


# ---------------------------------------------------------------- springs

def spring_step(x, v, goal, omega, zeta, dt):
    """Exact step of a damped spring x'' = -omega^2 (x - goal) - 2 zeta omega x'.

    Frame rate independent for a constant goal. zeta = 1 is critical damping, below 1 overshoots.
    """
    if omega <= 0 or zeta <= 0:
        raise ValueError("omega and zeta must be positive")
    y = x - goal
    decay = math.exp(-zeta * omega * dt)
    if abs(zeta - 1.0) < 1e-6:
        j = v + omega * y
        return goal + decay * (y + j * dt), decay * (v - j * omega * dt)
    if zeta < 1.0:
        wd = omega * math.sqrt(1.0 - zeta * zeta)
        c, s = math.cos(wd * dt), math.sin(wd * dt)
        b = (v + zeta * omega * y) / wd
        return goal + decay * (y * c + b * s), decay * (v * c - (y * omega * omega + zeta * omega * v) / wd * s)
    wd = omega * math.sqrt(zeta * zeta - 1.0)
    c, s = math.cosh(wd * dt), math.sinh(wd * dt)
    b = (v + zeta * omega * y) / wd
    return goal + decay * (y * c + b * s), decay * (v * c - (y * omega * omega + zeta * omega * v) / wd * s)


def overshoot_fraction(zeta):
    """Peak overshoot of a step response as a fraction of the step."""
    return 0.0 if zeta >= 1 else math.exp(-math.pi * zeta / math.sqrt(1.0 - zeta * zeta))


def settle_time(omega, zeta=1.0, tolerance=0.02):
    """Time after which a step response stays within `tolerance` of the goal (found numerically)."""
    dt = 1.0 / (omega * 400.0)
    last_outside, t, x, v = 0.0, 0.0, 0.0, 0.0
    horizon = 12.0 * max(1.0, zeta * 2) / (omega * min(zeta, 1.0))
    while t < horizon:
        x, v = spring_step(x, v, 1.0, omega, zeta, dt)
        t += dt
        if abs(x - 1.0) > tolerance:
            last_outside = t
    return last_outside
