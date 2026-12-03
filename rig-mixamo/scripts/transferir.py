"""Biblioteca: transfere um clipe do Mixamo (FBX sem pele, repouso em T) para o esqueleto com pele do mesmo
personagem (repouso na pose de bind), copiando a matriz de cada osso no espaço do esqueleto, quadro a quadro.
Os dois esqueletos têm os mesmos ossos e comprimentos (o Mixamo retargeta para o personagem enviado)."""
import bpy

def ordem(arm):
    out = []
    def walk(b):
        out.append(b.name)
        for c in b.children: walk(c)
    for b in arm.data.bones:
        if b.parent is None: walk(b)
    return out

def transferir(A, clip_path, nome, passo=1):
    """Importa o FBX do clipe, assa em A uma ação nova chamada `nome` e devolve (ação, erro_máximo_em_metros)."""
    scene = bpy.context.scene
    before = set(scene.objects)
    bpy.ops.import_scene.fbx(filepath=str(clip_path), use_anim=True)
    novos = [o for o in scene.objects if o not in before]
    B = next(o for o in novos if o.type == 'ARMATURE')
    src = B.animation_data.action
    f0, f1 = map(round, src.frame_range)
    names = [n for n in ordem(A) if n in B.data.bones]
    act = bpy.data.actions.new(nome)
    A.animation_data_create(); A.animation_data.action = act
    for pb in A.pose.bones: pb.rotation_mode = 'QUATERNION'
    rel = A.matrix_world.inverted() @ B.matrix_world
    erro = 0.0
    prev = {}
    for f in range(f0, f1 + 1, passo):
        scene.frame_set(f)
        for n in names:
            pa = A.pose.bones[n]
            pa.matrix = rel @ B.pose.bones[n].matrix
            bpy.context.view_layer.update()
            q = pa.rotation_quaternion.copy()
            if n in prev and prev[n].dot(q) < 0: q.negate(); pa.rotation_quaternion = q
            prev[n] = q
            pa.keyframe_insert('rotation_quaternion', frame=f - f0)
            if pa.parent is None or n.endswith('Hips'):
                pa.keyframe_insert('location', frame=f - f0)
        bpy.context.view_layer.update()
        for n in names:
            d = ((A.matrix_world @ A.pose.bones[n].head) - (B.matrix_world @ B.pose.bones[n].head)).length
            erro = max(erro, d)
    for o in novos: bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.actions.remove(src)
    act.use_fake_user = True
    return act, erro, f1 - f0
