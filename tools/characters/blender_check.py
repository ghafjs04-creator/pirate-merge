"""Blender 내부에서 실행하는 비파괴 환경 점검. 산출물은 build/blender-check/ 전용."""
import bpy
import json
from mathutils import Vector
from pathlib import Path
import platform

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'build/blender-check'
OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.file_preview_type = 'NONE'
source = ROOT / 'assets/characters/warrior/warrior_v2.glb'
bpy.ops.import_scene.gltf(filepath=str(source))
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
rigs = [o for o in bpy.context.scene.objects if o.type == 'ARMATURE']
assert meshes and rigs, '메시 또는 스켈레톤을 가져오지 못했어요.'
clips = [a.name for a in bpy.data.actions]
assert all(any(name in clip for clip in clips) for name in ['Idle', 'Walk', 'Attack']), clips
# 모델만 시험 GLB로 저장. 게임에서 사용하는 파일은 교체하지 않는다.
export = OUT / 'warrior-roundtrip.glb'
bpy.ops.export_scene.gltf(filepath=str(export), export_format='GLB')
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 8
scene.render.resolution_x = 480
scene.render.resolution_y = 480
scene.render.resolution_percentage = 100
scene.world = bpy.data.worlds.new('점검 배경')
scene.world.use_nodes = True
scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (.09,.12,.15,1)
scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = .6
camera_data = bpy.data.cameras.new('점검 카메라')
camera = bpy.data.objects.new('점검 카메라', camera_data)
scene.collection.objects.link(camera)
camera.location = (4,-7,4)
target = Vector((0,0,1.3))
camera.rotation_euler = (target-camera.location).to_track_quat('-Z','Y').to_euler()
camera_data.type = 'ORTHO'
camera_data.ortho_scale = 3.8
scene.camera = camera
light_data = bpy.data.lights.new('점검 조명','AREA')
light_data.energy = 600
light_data.shape = 'DISK'
light_data.size = 5
light = bpy.data.objects.new('점검 조명',light_data)
scene.collection.objects.link(light)
light.location = (2,-4,6)
light.rotation_euler = (target-light.location).to_track_quat('-Z','Y').to_euler()
scene.render.filepath = str(OUT/'preview.png')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'warrior-workspace.blend'))
bpy.ops.render.render(write_still=True)
report = {'blender':bpy.app.version_string,'executable':bpy.app.binary_path,
          'python':platform.python_version(),'meshes':len(meshes),'armatures':len(rigs),
          'bones':sum(len(o.data.bones) for o in rigs),'actions':clips,
          'glb_bytes':export.stat().st_size,'render':'preview.png',
          'note':'환경 점검용. 내보낸 GLB의 게임 호환성 검사와 에셋 교체는 수행하지 않았다.'}
(OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(report,ensure_ascii=False))
