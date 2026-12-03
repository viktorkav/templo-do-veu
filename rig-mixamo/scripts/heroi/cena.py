"""Biblioteca de prova do herói: cena de render (Workbench com textura), três vistas e utilitários de vídeo/mosaico."""
import bpy, math, os, subprocess, tempfile
from mathutils import Vector, Matrix

def acao(A, nome):
    act = bpy.data.actions[nome]
    A.animation_data_create(); A.animation_data.action = act
    if act.slots: A.animation_data.action_slot = act.slots[0]
    return act

def preparar(grade=True, tamanho=40):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_cavity = True; sh.cavity_type = 'BOTH'
    sh.show_shadows = True; sh.shadow_intensity = 0.35; sh.show_specular_highlight = False
    sc.display.light_direction = (0.35, 0.45, 0.82)
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'Standard'
    w = sc.world or bpy.data.worlds.new('w'); sc.world = w; w.color = (0.30, 0.31, 0.33)
    sc.display.render_aa = '8'
    cam = bpy.data.objects.get('cam_prova')
    if cam is None:
        cam = bpy.data.objects.new('cam_prova', bpy.data.cameras.new('cam_prova')); sc.collection.objects.link(cam)
    sc.camera = cam
    if grade and 'grade_prova' not in bpy.data.objects:
        # piso quadriculado de 0,5 m (textura gerada), para ler o deslize dos pés
        me = bpy.data.meshes.new('grade_prova')
        s = tamanho
        me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
        uv = me.uv_layers.new(name='UVMap')
        for l, c in zip(me.loops, [(0, 0), (2 * s, 0), (2 * s, 2 * s), (0, 2 * s)]): uv.data[l.index].uv = c
        img = bpy.data.images.new('xadrez_prova', 64, 64)
        px = []
        for y in range(64):
            for x in range(64):
                v = 0.42 if (x < 32) == (y < 32) else 0.30
                if x in (0, 32) or y in (0, 32): v = 0.60
                px += [v, v, v * 1.02, 1]
        img.pixels = px; img.pack()
        mat = bpy.data.materials.new('grade_prova'); mat.use_nodes = True
        nt = mat.node_tree; tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img; tex.interpolation = 'Closest'
        bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
        me.materials.append(mat)
        o = bpy.data.objects.new('grade_prova', me); sc.collection.objects.link(o)
    return sc, cam

VISTAS = {
    # nome: (deslocamento da câmera em relação ao alvo, lente em mm ou None para ortográfica, escala orto)
    'frente': (Vector((0, -7.0, 0.15)), None, 2.7),
    'perfil': (Vector((-7.0, 0, 0.15)), None, 2.7),
    'jogo': (Vector((-0.75, 3.6, 1.15)), 35, None),   # atrás e acima do ombro direito
}

def mirar(cam, alvo, vista, zoom=1.0):
    off, lente, orto = VISTAS[vista] if isinstance(vista, str) else vista
    cam.location = alvo + off
    d = (alvo - cam.location).normalized()
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    if lente is None:
        cam.data.type = 'ORTHO'; cam.data.ortho_scale = orto / zoom
    else:
        cam.data.type = 'PERSP'; cam.data.lens = lente * zoom
    cam.data.clip_start = 0.05; cam.data.clip_end = 200

def render(sc, caminho, w, h):
    sc.render.resolution_x = w; sc.render.resolution_y = h; sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.render.filepath = caminho
    bpy.ops.render.render(write_still=True)

def mosaico(arquivos, colunas, saida, w, h):
    ins = sum((['-i', p] for p in arquivos), [])
    lay = '|'.join(f'{(k % colunas) * w}_{(k // colunas) * h}' for k in range(len(arquivos)))
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', *ins, '-filter_complex', f'xstack=inputs={len(arquivos)}:layout={lay}:fill=black', '-q:v', '3', saida], check=True)

def video(padrao, fps, saida, laco=1):
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(fps), '-i', padrao, *(['-filter_complex', f'loop=loop={laco - 1}:size=32767:start=0'] if laco > 1 else []),
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', saida], check=True)
