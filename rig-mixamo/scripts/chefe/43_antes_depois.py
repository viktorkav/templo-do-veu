"""Folha antes x depois: o mesmo quadro e a mesma vista no GLB anterior e no novo, perto da espada.
Uso: blender -b -P 43_antes_depois.py -- <antes.glb> <depois.glb> saida.jpg clipe:quadro [clipe:quadro ...]"""
import bpy, sys, os, tempfile, subprocess
from pathlib import Path
from mathutils import Vector
args = sys.argv[sys.argv.index('--') + 1:]
antes, depois, saida, pares = args[0], args[1], args[2], [a.split(':') for a in args[3:]]
tmp = tempfile.mkdtemp(); tiles = {}
for rot, glb in (('antes', antes), ('depois', depois)):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.fps = 30
    bpy.ops.import_scene.gltf(filepath=glb)
    arm = next(o for o in sc.objects if o.type == 'ARMATURE')
    for o in list(sc.objects):
        if o.type == 'MESH' and o.parent is None: bpy.data.objects.remove(o, do_unlink=True)
    sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_cavity = True
    w = bpy.data.worlds.new('f'); sc.world = w; w.color = (0.32, 0.34, 0.38); sc.view_settings.view_transform = 'Standard'
    sc.render.resolution_x = sc.render.resolution_y = 600
    sc.render.use_stamp = True; sc.render.use_stamp_note = True; sc.render.stamp_font_size = 20
    for k in ('date', 'time', 'render_time', 'frame', 'camera', 'scene', 'filename', 'memory', 'hostname', 'lens', 'marker', 'sequencer_strip'):
        if hasattr(sc.render, 'use_stamp_' + k): setattr(sc.render, 'use_stamp_' + k, False)
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 45; cam.data.clip_end = 300
    for nome, q in pares:
        for _b in arm.pose.bones: _b.location = (0, 0, 0); _b.rotation_quaternion = (1, 0, 0, 0)      # trilha que o clipe não tem não herda a do anterior
        act = bpy.data.actions[nome]; arm.animation_data_create(); arm.animation_data.action = act
        if hasattr(arm.animation_data, 'action_slot') and act.slots: arm.animation_data.action_slot = act.slots[0]
        f0, f1 = act.frame_range
        sc.frame_set(int(f0) + int(q)); bpy.context.view_layer.update()
        c = arm.matrix_world @ arm.pose.bones['mao_r'].head
        t = arm.matrix_world @ arm.pose.bones['torax'].head
        fora = c - t; fora.z = 0; fora.normalize()
        de = c + (fora * 0.75 + Vector((0, -0.65, 0.25))).normalized() * 13
        cam.location = de; cam.rotation_euler = (c - de).to_track_quat('-Z', 'Y').to_euler()
        sc.render.stamp_note_text = f'{rot.upper()}  {nome} q{q}'
        p = os.path.join(tmp, f'{rot}-{nome}-{q}.png'); sc.render.filepath = p; bpy.ops.render.render(write_still=True); tiles[(rot, nome, q)] = p
ordem = []
for nome, q in pares: ordem += [tiles[('antes', nome, q)], tiles[('depois', nome, q)]]
ins = sum((['-i', p] for p in ordem), [])
layout = '|'.join(f'{(k % 4) * 600}_{(k // 4) * 600}' for k in range(len(ordem)))
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', *ins, '-filter_complex', f'xstack=inputs={len(ordem)}:layout={layout}', saida], check=True)
print('FOLHA', saida)
