"""Apoio dentro do Blender: aplica um Movimento (comum.py) ao esqueleto do jogo, grava ações e monta cenas de prova."""
import bpy, os, subprocess, tempfile
import numpy as np
from mathutils import Matrix, Vector, Quaternion
from comum import *


def qmul(a, b):
    aw, ax, ay, az = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    bw, bx, by, bz = b[..., 0], b[..., 1], b[..., 2], b[..., 3]
    return np.stack([aw * bw - ax * bx - ay * by - az * bz, aw * bx + ax * bw + ay * bz - az * by,
                     aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw], -1)


def qinv(a):
    return a * np.array([1, -1, -1, -1])


class Rig:
    def __init__(self, arm):
        self.arm = arm
        self.nomes, self.pais, self.rest, self.comp = repouso()
        self.hip = self.pais.index(-1)
        B = arm.data.bones
        self.restB = np.array([[list(r) for r in B[n].matrix_local] for n in self.nomes])   # repouso no esqueleto do jogo
        self.root = np.array([list(r) for r in B['root'].matrix_local])
        rl = []
        for b, p in enumerate(self.pais):
            pai = self.root if p < 0 else self.restB[p]
            rl.append(np.linalg.inv(pai) @ self.restB[b])
        self.rest_local = np.array(rl)
        self.rest_local_qinv = qinv(mat2quat(self.rest_local))

    def bases(self, mov):
        """Devolve (loc_raiz[N,3], loc_pelve[N,3], quat[N,osso,4]) em matrix_basis para o esqueleto do jogo."""
        N = len(mov.pos)
        q = qmul(self.rest_local_qinv[None], mov.loc)
        Rroot = self.root[:3, :3]
        raiz_loc = mov.raiz @ Rroot           # R^-1 d  (linhas)
        # pelve: basis = rest_local^-1 * P_root^-1 * P_hips
        hl = self.rest_local[self.hip]
        Rh = quat2mat(mov.rot)
        loc_no_root = (mov.pos - self.root[:3, 3]) @ Rroot       # mov.pos já é relativa à raiz (mundo = pos + raiz)
        rot_no_root = np.einsum('ji,fjk->fik', Rroot, Rh)
        hi = np.linalg.inv(hl)
        brot = np.einsum('ij,fjk->fik', hi[:3, :3], rot_no_root)
        bloc = np.einsum('ij,fj->fi', hi[:3, :3], loc_no_root) + hi[:3, 3]
        q[:, self.hip] = mat2quat(brot)
        return raiz_loc, bloc, continuo(q)

    def posar(self, bas, f):
        raiz, bloc, q = bas
        pb = self.arm.pose.bones
        pb['root'].location = raiz[f]
        for b, n in enumerate(self.nomes):
            pb[n].rotation_quaternion = q[f, b]
        pb[self.nomes[self.hip]].location = bloc[f]

    def acao(self, nome, bas, extras=None):
        """Grava a ação: rotação de todos os ossos do Mixamo, translação da pelve e da raiz; extras = {osso: quat[N,4]}."""
        raiz, bloc, q = bas
        arm = self.arm
        N = len(bloc)
        act = bpy.data.actions.new(nome); act.use_fake_user = True
        arm.animation_data_create(); arm.animation_data.action = act
        fr = np.arange(N, dtype=float)
        def curva(osso, prop, valores):
            pbone = arm.pose.bones[osso]
            for i in range(valores.shape[1]):
                pbone.keyframe_insert(prop, index=i, frame=0)
            dp = pbone.path_from_id(prop)
            for fc in _fcurves(act):
                if fc.data_path == dp:
                    v = valores[:, fc.array_index]
                    fc.keyframe_points.clear(); fc.keyframe_points.add(N)
                    co = np.empty(2 * N); co[0::2] = fr; co[1::2] = v
                    fc.keyframe_points.foreach_set('co', co)
                    fc.keyframe_points.foreach_set('interpolation', np.full(N, 1, dtype=np.int32))   # LINEAR
                    fc.update()
        for b, n in enumerate(self.nomes):
            curva(n, 'rotation_quaternion', q[:, b])
        curva(self.nomes[self.hip], 'location', bloc)
        if np.abs(raiz).max() > 1e-6: curva('root', 'location', raiz)
        for osso, qq in (extras or {}).items():
            if qq.shape[1] == 3: curva(osso[:-4], 'location', qq)        # chave 'osso:loc'
            else: curva(osso, 'rotation_quaternion', qq)
        return act


def _fcurves(act):
    if hasattr(act, 'layers') and act.layers:
        out = []
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags: out.extend(cb.fcurves)
        return out
    return list(act.fcurves)


# ---------- cena de prova ----------
def cena_de_prova(textura=True):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light = 'STUDIO'; sh.color_type = 'TEXTURE' if textura else 'SINGLE'
    sh.show_cavity = True; sh.show_shadows = False; sh.show_specular_highlight = False
    sc.display.render_aa = '5'
    sc.render.film_transparent = False
    w = bpy.data.worlds.new('fundo'); sc.world = w; w.color = (0.32, 0.34, 0.38)
    sc.view_settings.view_transform = 'Standard'
    # piso e boneco de 1,80 m
    me = bpy.data.meshes.new('piso')
    L = 60
    me.from_pydata([(-L, -L, 0), (L, -L, 0), (L, L, 0), (-L, L, 0), (-L, -L, -3), (L, -L, -3), (L, L, -3), (-L, L, -3)], [],
                   [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
    piso = bpy.data.objects.new('piso', me); sc.collection.objects.link(piso)
    mat = bpy.data.materials.new('piso'); mat.diffuse_color = (0.16, 0.15, 0.14, 1); me.materials.append(mat)
    # lajes de 2 m para ler o deslize dos pés
    lin = bpy.data.meshes.new('lajes'); vs = []; fs = []
    for i in range(-30, 31):
        for a, b in (((i * 2 - .03, -L, .004), (i * 2 + .03, L, .004)), ((-L, i * 2 - .03, .004), (L, i * 2 + .03, .004))):
            k = len(vs); vs += [(a[0], a[1], .004), (b[0], a[1], .004), (b[0], b[1], .004), (a[0], b[1], .004)]; fs.append((k, k + 1, k + 2, k + 3))
    lin.from_pydata(vs, [], fs); lj = bpy.data.objects.new('lajes', lin); sc.collection.objects.link(lj)
    m2 = bpy.data.materials.new('junta'); m2.diffuse_color = (0.07, 0.07, 0.07, 1); lin.materials.append(m2)
    return piso


def boneco(pos=(0, -9, 0)):
    """Boneco de 1,80 m para a escala."""
    sc = bpy.context.scene
    partes = []
    def caixa(nome, c, d):
        me = bpy.data.meshes.new(nome); x, y, z = d
        v = [(sx * x / 2, sy * y / 2, sz * z / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
        me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        o = bpy.data.objects.new(nome, me); o.location = Vector(pos) + Vector(c); sc.collection.objects.link(o)
        mat = bpy.data.materials.get('boneco') or bpy.data.materials.new('boneco'); mat.diffuse_color = (0.85, 0.25, 0.12, 1); me.materials.append(mat)
        partes.append(o)
    caixa('b_pernas', (0, 0, 0.45), (0.34, 0.22, 0.9)); caixa('b_tronco', (0, 0, 1.2), (0.46, 0.26, 0.6)); caixa('b_cabeca', (0, 0, 1.66), (0.22, 0.24, 0.28))
    return partes


def camera(nome='cam'):
    sc = bpy.context.scene
    cam = bpy.data.objects.new(nome, bpy.data.cameras.new(nome)); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.clip_end = 500
    return cam


def mirar(cam, de, para):
    de, para = Vector(de), Vector(para)
    cam.location = de
    cam.rotation_euler = (para - de).to_track_quat('-Z', 'Y').to_euler()


def mosaico(arquivos, colunas, saida, w, h):
    ins = sum((['-i', p] for p in arquivos), [])
    layout = '|'.join(f'{(k % colunas) * w}_{(k // colunas) * h}' for k in range(len(arquivos)))
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', *ins, '-filter_complex', f'xstack=inputs={len(arquivos)}:layout={layout}', str(saida)], check=True)
