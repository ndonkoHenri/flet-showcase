"""The 3D math with NumPy: the solids, their perspective and shading, and the canvas shapes."""

import math

import flet as ft
import flet.canvas as cv
import numpy as np

CAMERA = 4.2  # the eye's distance from the solid's center

# Each light color shades from shadow (first) to the light (last), then white for the shine.
LIGHT_COLORS = {
    "Mint": ["#0A1E2B", "#0D4A63", "#138F9C", "#4FD8C0", "#B9F7E3"],
    "Amber": ["#1F1208", "#5C2E0A", "#B8620F", "#F5A524", "#FFE3A3"],
    "Violet": ["#150F2B", "#3B1F73", "#6D3FD1", "#A78BFA", "#E4D9FF"],
    "Rose": ["#2A0A16", "#6B1235", "#C2255C", "#FB7185", "#FFD6DF"],
}
Solid = tuple[np.ndarray, np.ndarray, np.ndarray]  # corners, four-corner faces, face normals


def torus(nu: int = 24, nv: int = 14, big: float = 1.0, small: float = 0.42) -> Solid:
    """Vertices, four-corner faces and each face's outward normal, for a donut lying flat."""
    u = np.linspace(0, 2 * np.pi, nu, endpoint=False)
    v = np.linspace(0, 2 * np.pi, nv, endpoint=False)
    uu, vv = np.meshgrid(u, v, indexing="ij")
    ring = big + small * np.cos(vv)
    verts = np.stack([ring * np.cos(uu), small * np.sin(vv), ring * np.sin(uu)], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(nu), np.arange(nv), indexing="ij")
    i2, j2 = (i + 1) % nu, (j + 1) % nv
    faces = np.stack([i * nv + j, i2 * nv + j, i2 * nv + j2, i * nv + j2], -1).reshape(-1, 4)
    cu, cv_ = uu + np.pi / nu, vv + np.pi / nv  # the middle of each face
    normals = np.stack([np.cos(cv_) * np.cos(cu), np.sin(cv_), np.cos(cv_) * np.sin(cu)], -1)
    return verts, faces, normals.reshape(-1, 3)


def sphere(nu: int = 24, nv: int = 14, radius: float = 1.12) -> Solid:
    """A globe of nv bands from pole to pole, each split into nu faces."""
    theta = np.linspace(0, np.pi, nv + 1)  # pole to pole
    phi = np.linspace(0, 2 * np.pi, nu, endpoint=False)
    tt, pp = np.meshgrid(theta, phi, indexing="ij")
    verts = np.stack([np.sin(tt) * np.cos(pp), np.cos(tt), np.sin(tt) * np.sin(pp)], -1)
    j, i = np.meshgrid(np.arange(nv), np.arange(nu), indexing="ij")
    i2 = (i + 1) % nu
    faces = np.stack([j * nu + i, j * nu + i2, (j + 1) * nu + i2, (j + 1) * nu + i], -1)
    ct, cp = tt[:-1] + np.pi / nv / 2, pp[:-1] + np.pi / nu
    normals = np.stack([np.sin(ct) * np.cos(cp), np.cos(ct), np.sin(ct) * np.sin(cp)], -1)
    return radius * verts.reshape(-1, 3), faces.reshape(-1, 4), normals.reshape(-1, 3)


def cube(n: int = 4, half: float = 0.8) -> Solid:
    """A cube with each side split into n x n tiles."""
    verts, faces, normals = [], [], []
    steps = np.linspace(-half, half, n + 1)
    for axis in range(3):
        for sign in (-1, 1):
            a, b = [k for k in range(3) if k != axis]
            base = len(verts)
            for s in steps:
                for t in steps:
                    p = [0.0, 0.0, 0.0]
                    p[axis], p[a], p[b] = sign * half, s, t
                    verts.append(p)
            for s in range(n):
                for t in range(n):
                    k = base + s * (n + 1) + t
                    faces.append([k, k + n + 1, k + n + 2, k + 1])
                    normal = [0.0, 0.0, 0.0]
                    normal[axis] = sign
                    normals.append(normal)
    return np.array(verts), np.array(faces), np.array(normals)


def tilted(solid: Solid, around_x: float, around_z: float) -> Solid:
    """The solid leaning over, so that a spin around the vertical axis shows its shape turning."""
    verts, faces, normals = solid
    cx, sx, cz, sz = math.cos(around_x), math.sin(around_x), math.cos(around_z), math.sin(around_z)
    lean = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array(
        [[1, 0, 0], [0, cx, -sx], [0, sx, cx]]
    )
    return verts @ lean.T, faces, normals @ lean.T


SOLIDS = {"Torus": tilted(torus(), 0.75, 0.3), "Cube": cube(), "Sphere": tilted(sphere(), 0, 0.45)}


def ramp_colors(stops: list[str]) -> list[str]:
    """256 colors from the darkest stop (in shadow) through the others to white (in the shine)."""
    rgb = [[int(c[k : k + 2], 16) for k in (1, 3, 5)] for c in [*stops, "#FFFFFF"]]
    at = [0.0, 0.3, 0.58, 0.8, 0.93, 1.0]  # where each stop sits on the ramp
    t = np.linspace(0, 1, 256)
    channels = [np.interp(t, at, [c[i] for c in rgb]).round().astype(int) for i in range(3)]
    return [f"#{r:02X}{g:02X}{b:02X}" for r, g, b in zip(*channels)]


RAMPS = {name: ramp_colors(stops) for name, stops in LIGHT_COLORS.items()}


def rotation(pitch: float, yaw: float) -> np.ndarray:
    """Turn around the vertical axis (yaw), then tilt toward the viewer (pitch)."""
    cx, sx, cy, sy = math.cos(pitch), math.sin(pitch), math.cos(yaw), math.sin(yaw)
    tilt = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    turn = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    return tilt @ turn


def light_direction(degrees: float) -> np.ndarray:
    """A unit vector toward the lamp: degrees around the solid (0 is behind the eye), 45° up."""
    angle = math.radians(degrees)
    return np.array([math.sin(angle), 1.0, math.cos(angle)]) / math.sqrt(2)


def project(
    solid: Solid, pitch: float, yaw: float, lamp: np.ndarray, size: float, cx: float, cy: float
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Every face, farthest first: its 4 corners on screen, its brightness, if it faces the eye."""
    verts, faces, normals = solid
    turn = rotation(pitch, yaw)  # two angles, one matrix
    v, n = verts @ turn.T, normals @ turn.T
    scale = size * CAMERA / (CAMERA - v[:, 2])  # perspective
    x, y = cx + v[:, 0] * scale, cy - v[:, 1] * scale
    centers = v[faces].mean(axis=1)
    order = np.argsort(centers[:, 2])  # the painter's algorithm: far faces first
    facing = np.einsum("ij,ij->i", n, [0, 0, CAMERA] - centers) > 0
    light = np.clip(n @ lamp, 0, 1)  # facing the lamp?
    halfway = (lamp + [0, 0, 1]) / np.linalg.norm(lamp + [0, 0, 1])
    shine = np.clip(n @ halfway, 0, 1) ** 12
    near = (centers[:, 2] + 1.5) / 3  # 0 far, 1 near
    tone = np.clip((0.16 + 0.68 * light + 0.3 * shine) * (0.75 + 0.25 * near), 0, 1)
    corners = np.stack([x[faces], y[faces]], -1)  # (faces, 4 corners, x and y)
    return corners[order], tone[order], facing[order]


def solid_shapes(corners: np.ndarray, tone: np.ndarray, facing: np.ndarray, ramp: list[str]):
    """The faces turned to the eye as filled four-corner paths, with a thin gap between tiles."""
    corners, tone = corners[facing], tone[facing]  # faces turned away are hidden anyway
    middle = corners.mean(axis=1, keepdims=True)
    corners = middle + (corners - middle) * 0.965
    colors = [ramp[k] for k in (tone * 255).astype(int).tolist()]
    return [
        cv.Path(
            paint=ft.Paint(color=color),
            elements=[
                cv.Path.MoveTo(x=x0, y=y0),
                cv.Path.LineTo(x=x1, y=y1),
                cv.Path.LineTo(x=x2, y=y2),
                cv.Path.LineTo(x=x3, y=y3),  # a filled path closes itself
            ],
        )
        for ((x0, y0), (x1, y1), (x2, y2), (x3, y3)), color in zip(corners.tolist(), colors)
    ]


def edges(corners: np.ndarray) -> list[tuple[float, float]]:
    """The four edges of every face, as pairs of points for PointMode.LINES."""
    pairs = np.stack([corners, np.roll(corners, -1, axis=1)], 2)  # (faces, 4 edges, 2 ends, xy)
    return [tuple(p) for p in pairs.reshape(-1, 2).round(1).tolist()]  # tuples diff much faster


def wire_shapes(corners: np.ndarray, tone: np.ndarray, facing: np.ndarray, ramp: list[str]):
    """Every edge: the hidden side faint, the near side in 8 shades of the light."""
    hidden = ft.Paint(color=ft.Colors.with_opacity(0.18, ramp[200]), stroke_width=1)
    shapes = [
        cv.Points(points=edges(corners[~facing]), point_mode=cv.PointMode.LINES, paint=hidden)
    ]
    shade = np.round((0.35 + 0.65 * tone[facing]) * 7)  # one shape per shade, not per face
    for level in np.unique(shade):
        paint = ft.Paint(color=ramp[int(level * 255 / 7)], stroke_width=1.6)
        points = edges(corners[facing][shade == level])
        shapes.append(cv.Points(points=points, point_mode=cv.PointMode.LINES, paint=paint))
    return shapes
