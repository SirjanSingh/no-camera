"""Replay a camera-track/1 file in Blender: keyframe the camera, optionally build a scene and render.

    blender -b -t 4 --python-exit-code 1 --python blender_render_track.py -- \
        --track T.json --scene S.json --out frames/ [--step 2] [--width 640] [--samples 32]
    blender -b your.blend --python-exit-code 1 --python blender_render_track.py -- \
        --track T.json --keep-scene --save-blend with_camera.blend

The track is Y up (Three.js); Blender is Z up, so (x, y, z) becomes (x, -z, y) and orientations are
pre-rotated 90 degrees about X. Camera local axes are the same in both programs.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path


def to_blender(p):
    return (p[0], -p[2], p[1])


def to_blender_quat(q):
    """Track quaternion (x, y, z, w) to a Blender (w, x, y, z) tuple: pre-multiply by +90 deg about X."""
    x, y, z, w = q
    h = math.sqrt(0.5)
    return (h * w - h * x, h * x + h * w, h * y - h * z, h * z + h * y)


def parse_args(argv):
    parser = argparse.ArgumentParser(prog="blender_render_track.py", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--track", required=True)
    parser.add_argument("--scene", help="scene JSON to build (omit with --keep-scene)")
    parser.add_argument("--keep-scene", action="store_true", help="add the camera to the open .blend")
    parser.add_argument("--out", help="render PNG frames into this folder")
    parser.add_argument("--step", type=int, default=1, help="render every Nth track frame")
    parser.add_argument("--width", type=int, default=640)
    parser.add_argument("--samples", type=int, default=32, help="Cycles samples")
    parser.add_argument("--landmarks", help="write projected landmark pixels (needs --scene)")
    parser.add_argument("--save-blend", help="save the result, with the path drawn as a curve")
    args = parser.parse_args(argv)
    if not args.scene and not args.keep_scene:
        parser.error("give --scene, or --keep-scene to use the open file")
    if args.step < 1:
        parser.error("--step must be at least 1")
    return args


def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def linear_rgb(text):
    return tuple(srgb_to_linear(int(text[i:i + 2], 16) / 255) for i in (1, 3, 5))


def enable_nodes(bpy, datablock):
    # node trees always exist from Blender 5.0, where the flag is deprecated; 4.x needs it
    if bpy.app.version < (5, 0, 0):
        datablock.use_nodes = True


def build_scene(bpy, bmesh, spec):
    from mathutils import Matrix, Vector

    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    scene = bpy.context.scene
    for index, o in enumerate(spec["objects"]):
        mesh = bpy.data.meshes.new(f"obj{index}")
        bm = bmesh.new()
        if o["type"] == "box":
            sx, sy, sz = o["size"]
            bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((sx, sz, sy, 1.0)))
        elif o["type"] == "sphere":
            bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=o["radius"])
        else:
            bmesh.ops.create_cone(bm, cap_ends=True, segments=64, radius1=o["radius"],
                                  radius2=o["radius"], depth=o["height"])
        bm.to_mesh(mesh)
        bm.free()
        material = bpy.data.materials.new(f"mat{index}")
        enable_nodes(bpy, material)
        bsdf = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value = (*linear_rgb(o["color"]), 1.0)
        bsdf.inputs["Roughness"].default_value = 0.6
        mesh.materials.append(material)
        obj = bpy.data.objects.new(f"obj{index}", mesh)
        obj.location = to_blender(o["position"])
        obj.rotation_euler.z = math.radians(o.get("rotation_y_deg", 0))
        scene.collection.objects.link(obj)

    sun_data = bpy.data.lights.new("sun", "SUN")
    sun_data.energy = spec.get("sun", {}).get("strength", 2.2)
    sun_data.angle = math.radians(5)
    sun = bpy.data.objects.new("sun", sun_data)
    scene.collection.objects.link(sun)
    direction = Vector(to_blender(spec.get("sun", {}).get("from", [2, 4, 3])))
    sun.rotation_euler = direction.to_track_quat("Z", "Y").to_euler()

    world = bpy.data.worlds.new("world")
    scene.world = world
    enable_nodes(bpy, world)
    nodes, links = world.node_tree.nodes, world.node_tree.links
    nodes.clear()
    # camera rays see the background colour; all other rays get neutral ambient light
    path = nodes.new("ShaderNodeLightPath")
    ambient = nodes.new("ShaderNodeBackground")
    ambient.inputs["Color"].default_value = (1, 1, 1, 1)
    ambient.inputs["Strength"].default_value = spec.get("ambient", 0.6) * 0.6
    visible = nodes.new("ShaderNodeBackground")
    visible.inputs["Color"].default_value = (*linear_rgb(spec["background"]), 1.0)
    mix = nodes.new("ShaderNodeMixShader")
    out = nodes.new("ShaderNodeOutputWorld")
    links.new(path.outputs["Is Camera Ray"], mix.inputs["Fac"])
    links.new(ambient.outputs["Background"], mix.inputs[1])
    links.new(visible.outputs["Background"], mix.inputs[2])
    links.new(mix.outputs["Shader"], out.inputs["Surface"])


def keyframe_camera(bpy, track):
    from mathutils import Quaternion

    scene = bpy.context.scene
    data = bpy.data.cameras.new(track["name"])
    data.sensor_fit = "HORIZONTAL"
    data.sensor_width = track["sensor_width_mm"]
    data.clip_start = 0.05
    camera = bpy.data.objects.new(track["name"], data)
    camera.rotation_mode = "QUATERNION"
    scene.collection.objects.link(camera)
    scene.camera = camera
    fps = track["fps"]
    scene.render.fps = max(1, round(fps))
    scene.render.fps_base = scene.render.fps / fps
    scene.frame_start, scene.frame_end = 1, len(track["frames"])
    for i, frame in enumerate(track["frames"]):
        camera.location = to_blender(frame["position"])
        camera.rotation_quaternion = Quaternion(to_blender_quat(frame["quaternion"]))
        data.lens = frame["focal_mm"]
        camera.keyframe_insert("location", frame=i + 1)
        camera.keyframe_insert("rotation_quaternion", frame=i + 1)
        data.keyframe_insert("lens", frame=i + 1)
    return camera


def draw_path(bpy, track):
    curve = bpy.data.curves.new("camera_path", "CURVE")
    curve.dimensions = "3D"
    spline = curve.splines.new("POLY")
    spline.points.add(len(track["frames"]) - 1)
    for point, frame in zip(spline.points, track["frames"]):
        point.co = (*to_blender(frame["position"]), 1.0)
    obj = bpy.data.objects.new("camera_path", curve)
    obj.hide_render = True
    bpy.context.scene.collection.objects.link(obj)


def main(argv):
    args = parse_args(argv)
    import bmesh
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector

    track = json.loads(Path(args.track).read_text(encoding="utf-8"))
    if track.get("format") != "camera-track/1":
        raise ValueError("not a camera-track/1 file")
    spec = json.loads(Path(args.scene).read_text(encoding="utf-8")) if args.scene else None
    if spec and not args.keep_scene:
        build_scene(bpy, bmesh, spec)
    camera = keyframe_camera(bpy, track)
    scene = bpy.context.scene
    width = args.width
    height = round(width * track["resolution"][1] / track["resolution"][0])
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.resolution_percentage = 100
    indices = range(0, len(track["frames"]), args.step)

    if args.landmarks:
        if not spec:
            raise ValueError("--landmarks needs --scene")
        result = {}
        for i in indices:
            scene.frame_set(i + 1)
            pixels = []
            for point in spec.get("landmarks", []):
                v = world_to_camera_view(scene, camera, Vector(to_blender(point)))
                pixels.append([v.x * width, (1.0 - v.y) * height])
            result[str(i)] = pixels
        Path(args.landmarks).parent.mkdir(parents=True, exist_ok=True)
        Path(args.landmarks).write_text(json.dumps(
            {"renderer": f"blender {bpy.app.version_string}", "width": width, "height": height,
             "frames": result}), encoding="utf-8")

    if args.out:
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = args.samples
        scene.cycles.use_denoising = True
        scene.cycles.seed = 0
        scene.view_settings.view_transform = "Standard"
        scene.render.image_settings.file_format = "PNG"
        out = Path(args.out).resolve()
        out.mkdir(parents=True, exist_ok=True)
        for i in indices:
            scene.frame_set(i + 1)
            scene.render.filepath = str(out / f"frame_{i:04d}.png")
            bpy.ops.render.render(write_still=True)

    if args.save_blend:
        draw_path(bpy, track)
        Path(args.save_blend).resolve().parent.mkdir(parents=True, exist_ok=True)
        scene.frame_set(1)
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(args.save_blend).resolve()))
    print(f"camera-track: keyed {len(track['frames'])} frames from {track['name']}")


if __name__ == "__main__":
    try:
        import bpy  # noqa: F401
        arguments = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    except ImportError:
        arguments = sys.argv[1:]
        if not ({"-h", "--help"} & set(arguments)):
            sys.exit("blender_render_track.py runs inside Blender; see --help")
    main(arguments)
