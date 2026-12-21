"""승인용 Blender 렌더와 동작별 GIF를 만든다. ffmpeg가 PATH에 필요하다."""
import json
import math
import subprocess
from pathlib import Path
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'docs/character-previews/warrior-motion'
FRAMES=ROOT/'build/blender-check/motion'
OUT.mkdir(parents=True,exist_ok=True);FRAMES.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'assets/characters/warrior/source/warrior_motion.blend'),load_ui=False)
scene=bpy.context.scene
rig=next(o for o in scene.objects if o.type=='ARMATURE')
scene.cycles.samples=4
scene.render.film_transparent=False
scene.render.resolution_x=384;scene.render.resolution_y=384;scene.render.resolution_percentage=100
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.015))
floor=bpy.context.object
mat=bpy.data.materials.new('검수 바닥');mat.use_nodes=True
mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.045,.060,.078,1)
floor.data.materials.append(mat)
def view(yaw,tilt):
    d=Vector((math.sin(yaw)*math.cos(tilt),-math.cos(yaw)*math.cos(tilt),math.sin(tilt)))
    camera=scene.camera
    camera.location=Vector((-.07,0,1.35))+6*d
    camera.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
    camera.data.ortho_scale=3.92
def render(path,frame):
    scene.frame_set(frame);scene.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)
def encode(clip,fps,count):
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-framerate',str(fps),
         '-i',str(FRAMES/(clip+'-%03d.png')),'-filter_complex',
         'split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer',
         '-frames:v',str(count),'-loop','0',str(OUT/(clip.lower()+'.gif'))],check=True)
stats={}
for clip,count,step in [('Attack',48,2),('Walk',32,2),('Idle',140,4)]:
    for track in rig.animation_data.nla_tracks:track.mute=track.name!=clip
    for key,yaw,elev in [('front',0,.06),('side',1.57,.06),('quarter',-.48,.18),('game',-.55,.51)]:
        view(yaw,elev)
        render(OUT/(clip.lower()+'-'+key+'.png'),{'Attack':27,'Idle':35,'Walk':8}[clip])
    view(-.34,.18)
    for i,frame in enumerate(range(0,count,step)):
        render(FRAMES/(clip+'-%03d.png'%i),frame)
    encode(clip,50/step,count//step)
    stats[clip]={'duration':count/50,'gif_frames':count//step,'fps':50/step}
(OUT/'blender-check.json').write_text(json.dumps(stats,indent=2)+'\n',encoding='utf8')
