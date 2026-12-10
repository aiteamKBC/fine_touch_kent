"""
Blender side of "Try it on your desk". Run by apps/tryon/tasks.py as

    blender --background --factory-startup --python render_tryon.py -- job.json

job.json carries only numbers and paths (camera from apps/tryon/solve.py, light, finish):
it never contains code. Renders the set alone on a transparent background with its shadow on an
invisible desk (shadow catcher); Django lays that over the customer's photo.
"""

import json
import sys

import bpy
from mathutils import Matrix, Vector

job = json.loads(open(sys.argv[sys.argv.index("--") + 1], encoding="utf-8").read())

# ----------------------------------------------------------------------------- empty scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = int(job.get("samples", 64))
scene.cycles.use_denoising = True
scene.render.film_transparent = True
scene.render.resolution_x = int(job["width"])
scene.render.resolution_y = int(job["height"])
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "Standard"

# ----------------------------------------------------------------------------- camera
cam = job["camera"]
camera_data = bpy.data.cameras.new("Camera")
camera_data.sensor_fit = "HORIZONTAL" if job["width"] >= job["height"] else "VERTICAL"
camera_data.sensor_width = cam["sensor_mm"]
camera_data.sensor_height = cam["sensor_mm"]
camera_data.lens = cam["focal_px"] * cam["sensor_mm"] / max(job["width"], job["height"])
camera_data.clip_start = 0.01
camera_data.clip_end = 100
camera = bpy.data.objects.new("Camera", camera_data)
scene.collection.objects.link(camera)
rotation = Matrix(cam["rotation"])
camera.matrix_world = Matrix.Translation(Vector(cam["position"])) @ rotation.to_4x4()
scene.camera = camera

desk_w, desk_d = cam["desk_width"], cam["desk_depth"]

# ----------------------------------------------------------------------------- the set
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=job["model"])
imported = [o for o in bpy.data.objects if o not in before]
meshes = [o for o in imported if o.type == "MESH"]
if not meshes:
    raise SystemExit("the model has no meshes")
bpy.context.view_layer.update()
corners = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
low = Vector((min(c.x for c in corners), min(c.y for c in corners), min(c.z for c in corners)))
high = Vector((max(c.x for c in corners), max(c.y for c in corners), max(c.z for c in corners)))
centre = (low + high) / 2
# Standing on the desk top, centred on it (glTF's front faces −Y in Blender: toward the camera).
offset = Vector((desk_w / 2 - centre.x, desk_d / 2 - centre.y, -low.z))
for o in imported:
    if o.parent is None:
        o.location += offset

finish = job.get("finish")
if finish and finish.get("material"):
    hex_ = finish["color"].lstrip("#")
    srgb = [int(hex_[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92 for c in srgb]
    for material in bpy.data.materials:
        if material.name == finish["material"] and material.use_nodes:
            for node in material.node_tree.nodes:
                if node.type == "BSDF_PRINCIPLED":
                    node.inputs["Base Color"].default_value = (*linear, 1)

# ----------------------------------------------------------------------------- invisible desk
bpy.ops.mesh.primitive_plane_add(size=1, location=(desk_w / 2, desk_d / 2, 0))
desk = bpy.context.active_object
desk.scale = (max(desk_w, 0.5) * 2, max(desk_d, 0.5) * 2, 1)
desk.is_shadow_catcher = True

# ----------------------------------------------------------------------------- light
light = job["light"]
sun_data = bpy.data.lights.new("Sun", type="SUN")
sun_data.energy = 2.0 + 3.0 * light.get("brightness", 0.6)
sun_data.angle = 0.18  # soft edges, like most indoor light
warm = light.get("warmth", 0.35)
sun_data.color = (1.0, 1.0 - 0.12 * warm, 1.0 - 0.28 * warm)
sun = bpy.data.objects.new("Sun", sun_data)
scene.collection.objects.link(sun)
towards_light = Vector(light["direction"]).normalized()
sun.rotation_euler = (-towards_light).to_track_quat("-Z", "Y").to_euler()

world = bpy.data.worlds.new("Room")
world.use_nodes = True
background = world.node_tree.nodes["Background"]
background.inputs["Color"].default_value = (0.92, 0.88, 0.82, 1)
background.inputs["Strength"].default_value = 0.35 + 0.5 * light.get("brightness", 0.6)
scene.world = world

# ----------------------------------------------------------------------------- render
scene.render.filepath = job["output"]
bpy.ops.render.render(write_still=True)
