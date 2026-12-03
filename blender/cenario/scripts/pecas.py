"""Converte cada GLB entregue em biblioteca vinculada ao .blend e assenta os encaixes do jogo."""

from pathlib import Path
import bpy, json, os, random, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pedraria import collection, object_in, Pedras, inst
from fraturas import rock

S = "pedra_talhada"
B = "bronze"
D = Path(__file__).resolve().parent.parent


def library(path):
    home = D / "pecas-vinculadas"
    home.mkdir(exist_ok=True)
    lib = home / (path.stem + ".blend")
    if not lib.exists() or lib.stat().st_mtime_ns < path.stat().st_mtime_ns:
        before = set(bpy.data.objects)
        oldimages = set(bpy.data.images)
        bpy.ops.import_scene.gltf(filepath=str(path))
        imported = set(bpy.data.objects) - before
        src = bpy.data.collections.new("Fonte_" + path.stem)
        for ob in imported:
            if ob.name.lower().endswith(("-colonly", "_colonly")):
                bpy.data.objects.remove(ob, do_unlink=True)
                continue
            for col in list(ob.users_collection):
                col.objects.unlink(ob)
            src.objects.link(ob)
        for im in set(bpy.data.images) - oldimages:
            if im.source == "FILE" and not im.packed_file:
                im.pack()
        src["glb_origem"] = "//../../../jogo/assets/props/" + path.name
        temp = lib.with_name("." + lib.name)
        bpy.data.libraries.write(str(temp), {src}, compress=True, fake_user=True)
        os.replace(temp, lib)
        for ob in list(src.objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.collections.remove(src)
    with bpy.data.libraries.load(str(lib), link=True) as (src, dst):
        dst.collections = ["Fonte_" + path.stem]
    return dst.collections[0]


def throne_base(points, cols, m):
    from mathutils.geometry import convex_hull_2d

    low = min(v.z for v in points)
    pts = [v.xy for v in points if v.z < low + 1.45]
    # Support polygon from the lowest section. Directional extrema keep the stepped seat low-poly.
    cloud = [
        max(pts, key=lambda v: v.x * math.cos(j * math.tau / 32) + v.y * math.sin(j * math.tau / 32))
        for j in range(32)
    ]
    points = [cloud[i] for i in convex_hull_2d(cloud)]
    points = [v for j, v in enumerate(points) if (v - points[j - 1]).length > 0.015]
    center = sum(points, Vector((0, 0))) / len(points)
    p = Pedras()
    for z0, z1, offset in [
        (-1.65, -0.52, 1.43),
        (-0.55, 0.01, 1.13),
        (0, 0.78, 0.88),
        (0.75, 1.45, 0.63),
        (1.43, 1.92, 0.42),
        (1.90, 2.24, 0.19),
    ]:
        rim = [v + (v - center).normalized() * offset for v in points]
        p.solid([(v.x, v.y + 52.4) for v in rim], z0, z1, "pedra_molhada" if z1 < 0.03 else S, 0.069)
    # Side shoulders are quarried from the abside, wrapping only the rear half of the throne.
    from escarpas import polyhedron

    rnd = random.Random(2416)
    for side in (-1, 1):
        side_x = max(side * v.x for v in points)
        for j in range(11):
            yy = 53.1 + j * 0.75
            x = side * (side_x + 0.49 + j * 0.16)
            polyhedron(
                p,
                (x, yy, 3.25 + j * 0.51),
                (1.89, 2.42, 4.8 + j * 0.75),
                (0.02, -side * 0.10, side * 0.16),
                rnd,
            )
    inst("Soclo_entalhado_sob_o_idolo", p.mesh("Apoio_pela_base_do_idolo", m), cols["altar"])


def vestigios_da_via(cols, m):
    """Mastro de estandarte quebrado: malha estática de bronze. O marcador do jogo só gira em
    torno do eixo vertical, então não é encaixe. O braseiro tombado entra em acabamento.apply,
    depois que a malha leve do TripoSG existe."""
    import estacoes

    rnd = random.Random(31337)
    x, y = estacoes.MASTRO_QUEBRADO
    p = Pedras()
    # Toco no soquete, lascado; a parte de cima caiu sobre o meio-fio e entra na água.
    p.tube([(x, y, 0.10), (x + 0.015, y, 0.72), (x + 0.05, y + 0.02, 1.28)], [0.078, 0.072, 0.066], B, 8)
    for k in range(4):
        a = math.tau * k / 4 + 0.4
        p.tube(
            [
                (x + 0.05 + 0.035 * math.cos(a), y + 0.02 + 0.035 * math.sin(a), 1.22),
                (x + 0.06 + 0.05 * math.cos(a), y + 0.03 + 0.05 * math.sin(a), 1.30 + rnd.uniform(0.08, 0.26)),
            ],
            [0.028, 0.004],
            B,
            5,
        )
    a = Vector((x - 0.25, y + 0.55, 0.19))
    b = Vector((x - 2.35, y + 2.95, -0.78))
    p.tube([a, a.lerp(b, 0.35) + Vector((0, 0, 0.04)), b], [0.066, 0.064, 0.060], B, 8)
    for k in range(3):
        ang = math.tau * k / 3
        p.tube(
            [a + Vector((0.03 * math.cos(ang), 0.03 * math.sin(ang), 0.0)), a + Vector((0.11 + 0.09 * math.cos(ang), -0.12 + 0.07 * math.sin(ang), 0.02 * k))],
            [0.03, 0.004],
            B,
            5,
        )
    # Travessa e remate, já dentro da água.
    along = (b - a).normalized()
    cross = Vector((-along.y, along.x, 0.0)).normalized()
    c = a.lerp(b, 0.82)
    p.tube([c - cross * 0.85 + Vector((0, 0, 0.10)), c + cross * 0.85 - Vector((0, 0, 0.06))], 0.045, B, 7)
    for i in range(len(p.verts)):
        p.tint[i] = 0.62
    inst("Mastro_quebrado", p.mesh("Mastro_quebrado", m), cols["piso"])


def support_shell(data, cols, m, available):
    # Individual feet of the ten-metre portal extend past the usable eight-metre roadway.
    p = Pedras()
    for s in (-1, 1):
        for j in range(3):
            p.box(
                s * 4.04,
                -93.70,
                -1.55 + j * 0.51,
                3.83 - j * 0.18,
                5.24 - j * 0.23,
                0.52,
                "pedra_molhada" if j < 2 else "pedra_talhada",
                0.085,
            )
    inst("Fundacoes_das_ombreiras", p.mesh("Apoios_portal", m), cols["entrada"])
    # Assentos: lajes e blocos irregulares de pedra escurecida. (Eram discos torneados lisos, que
    # no jogo liam como pratos creme sob cada peça.) O topo é plano: os três pés de um braseiro
    # pedem o mesmo plano, inclusive o pé que passa do meio-fio.
    import estacoes

    def laje(p, x, y, r, base, top, rnd, lados=None, mat=S):
        n = lados or rnd.choice((5, 6, 7))
        a0 = rnd.uniform(0, math.tau)
        pts = []
        for k in range(n):
            a = a0 + math.tau * (k + rnd.uniform(-0.15, 0.15)) / n
            rr = r * rnd.uniform(0.92, 1.08)
            pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
        p.solid(pts, base, top, mat, 0.035)

    for key in ("braseiro", "altar", "estandarte", "velas", "urnas"):
        if key not in available:
            continue
        p = Pedras()
        rnd = random.Random(5527 + len(key))
        for record in (q for q in data["pecas"] if q["nome"] == key):
            x, old_z, gz = record["position"]
            y = -gz
            size = record["scale"][0]
            z = old_z
            apoio = record.pop("_apoio", None)
            if key == "braseiro":
                r = 1.30 * size
                if -94 < y < -23:
                    z = 0.096
                elif y > -24:
                    z = 0.049
                else:
                    z += 0.19 if y < -120 else 0.045
                laje(p, x, y, r, z - 0.44, z, rnd, 8)
            elif key == "altar":
                if "idolo" in available:
                    catalog = json.loads((D.parents[1] / "jogo/assets/props/manifesto.json").read_text())
                    depth = catalog.get("idolo", {}).get("dimensoes_m", {}).get("profundidade", 0)
                    y = min(y, 52.4 - depth * 0.5 - 1.47)
                p.box(x, y, -1.58, 3.87, 3.31, 2.35, "pedra_molhada", 0.13)
                p.box(x, y, 0.75, 3.55, 3.02, 0.47, S, 0.082)
                p.box(x, y, 1.20, 3.22, 2.73, 1.04, S, 0.08)
                z = 2.24
            elif key == "estandarte":
                z = 0.14
                laje(p, x, y, 0.80 * size, z - 0.69, z, rnd, rnd.choice((4, 5)))
            elif apoio == "prateleira":
                r = 0.74 * size
                laje(p, x, y, r * 0.62, -1.62, z - 0.13, rnd, 5, "pedra_molhada")
                laje(p, x, y, r, z - 0.15, z, rnd, 6)
            elif apoio == "degrau":
                r = 0.80 * size
                laje(p, x, y, r * 1.12, -1.62, z - 0.20, rnd, 5, "pedra_molhada")
                laje(p, x, y, r, z - 0.22, z, rnd, 6)
            elif apoio == "chao":
                laje(p, x, y, 0.66 * size, z - 0.12, z, rnd, 5)
            else:
                # Velas no perímetro da arena: laje baixa ao lado do braseiro.
                side = 1 if x > 0 else -1
                x += side * 1.06
                y += 0.31
                z = 0.068
                laje(p, x, y, 0.74 * size, z - 0.30, z, rnd, 6)
            marker = bpy.data.objects[record["encaixe"]]
            marker.location = (x, y, z)
        if key == "estandarte":
            # O toco do mastro quebrado tem o mesmo soquete de pedra dos estandartes de pé.
            bx, by = estacoes.MASTRO_QUEBRADO
            laje(p, bx, by, 0.78, 0.14 - 0.69, 0.14, rnd, 5)
        inst("Assentos_" + key, p.mesh("Assentos_" + key, m), cols["piso"])
    vestigios_da_via(cols, m)
    # Low shelves under the rubble and ossuaries slope into the water, solid beneath the contact patch.
    for s in (-1, 1):
        p = Pedras()
        rand = random.Random(875 + s)
        for marker in data["pecas"]:
            x, z, gd = marker["position"]
            y = -gd
            if marker["nome"] not in ("escombro", "ossario", "estalagmites") or x * s < 0:
                continue
            rad = 2.6 * marker["scale"][0]
            if marker["nome"] == "escombro":
                rad *= 0.72
            for j in range(8):
                xx = x + rand.uniform(-rad, rad)
                yy = y + rand.uniform(-rad, rad)
                rock(
                    p,
                    xx,
                    yy,
                    -1.58,
                    rad * 0.65,
                    rad * 0.48,
                    rand.uniform(0.40, 0.77),
                    rand,
                    "pedra_molhada",
                    rand.random() * 3,
                )
            outline = [
                (x + rad * math.cos(math.tau * j / 9), y + rad * 0.78 * math.sin(math.tau * j / 9))
                for j in range(9)
            ]
            p.solid(outline, -1.62, z, "pedra_molhada", 0.12)
        inst(f"Banqueta_da_margem_{s}", p.mesh(f"Pe_de_rocha_{s}", m), cols["casca"])


def altura_do_piso(cols, excluir=()):
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    cache = {}
    surfaces = []
    for key in ("entrada", "piso", "altar", "casca"):
        for o in cols[key].objects:
            if o.type != "MESH" or o.name.startswith(excluir):
                continue
            b = [o.matrix_world @ Vector(c) for c in o.bound_box]
            surfaces.append(
                (min(c.x for c in b), max(c.x for c in b), min(c.y for c in b), max(c.y for c in b), o)
            )

    def height(x, y, expect, headroom=0.35):
        hits = []
        for l, r, b, t, o in surfaces:
            if x < l or x > r or y < b or y > t:
                continue
            if o.data not in cache:
                cache[o.data] = BVHTree.FromObject(o, deps)
            inv = o.matrix_world.inverted()
            start = inv @ Vector((x, y, expect + headroom))
            direction = inv.to_3x3() @ Vector((0, 0, -1))
            loc, normal, _, _ = cache[o.data].ray_cast(start, direction)
            if loc is not None and normal.z > 0.28:
                z = (o.matrix_world @ loc).z
                if expect - 0.65 < z < expect + headroom:
                    hits.append(z)
        return max(hits) if hits else None

    return height


def assentar(data, cols, assets, m):
    props = assets.parent / "props"
    available = {v.stem for v in props.glob("*.glb")}
    support_shell(data, cols, m, available)
    target = collection("PECAS_TRIPO")
    results = {}
    ground = altura_do_piso(cols)
    occupied = []
    for name in sorted({r["nome"] for r in data["pecas"]}):
        path = props / (name + ".glb")
        if name not in available:
            continue
        source = library(path)
        pts = [
            o.matrix_world @ v.co for o in source.all_objects if o.type == "MESH" for v in o.data.vertices
        ]
        if name == "idolo":
            throne_base(pts, cols, m)
        lo = min(v.z for v in pts)
        hi = max(v.z for v in pts)
        width = max(v.x for v in pts) - min(v.x for v in pts)
        depth = max(v.y for v in pts) - min(v.y for v in pts)
        contacts = [pt for pt in pts if pt.z < lo + min(0.06, (hi - lo) * 0.018)]
        xmin = min(v.x for v in contacts)
        xmax = max(v.x for v in contacts)
        ymin = min(v.y for v in contacts)
        ymax = max(v.y for v in contacts)
        samples = [(v.x, v.y) for v in contacts[:: max(1, len(contacts) // 19)]]
        count = 0
        banks = Pedras() if name in ("escombro", "estalagmites", "ossario") else None
        crest = [v for v in pts if v.z > hi - min(0.026, (hi - lo) * 0.014)]
        for r in [r for r in data["pecas"] if r["nome"] == name]:
            label = r["encaixe"]
            ob = bpy.data.objects[label]
            x, y, z = ob.location
            sx, sy, sz = ob.scale
            yaw = ob.rotation_euler.z
            if name == "capitel":
                sx = sy = 6.72 / max(width, depth)
                sz = 2.99 / (hi - lo)
                yaw = (count % 4) * math.pi / 2
                z = 39.79
            elif banks is not None:
                if name == "escombro":
                    sx = sy = sz = min(1.02, 3.35 * sx / max(width, depth))
                    yaw = math.pi * 0.5 + 0.28 * math.sin(count * 1.71)
                elif name == "estalagmites":
                    sx = sy = sz = min(1.38, sx)
                # A contact shelf follows the true basal perimeter under the waterline.
                from mathutils.geometry import convex_hull_2d

                foot = [v.xy for v in contacts]
                raw = [
                    max(
                        foot,
                        key=lambda v: v.x * math.cos(j * math.tau / 16) + v.y * math.sin(j * math.tau / 16),
                    )
                    for j in range(16)
                ]
                hull = [raw[j] for j in convex_hull_2d(raw)]
                hull = [v for j, v in enumerate(hull) if (v - hull[j - 1]).length > 0.008]
                # Find a bed next to the scree. Large shelves may not cut through any basal vertex.
                foot_probes = [
                    (
                        v.x * sx * math.cos(yaw) - v.y * sy * math.sin(yaw),
                        v.x * sx * math.sin(yaw) + v.y * sy * math.cos(yaw),
                    )
                    for v in contacts
                ]
                left = min(dx for dx, dy in foot_probes) - 0.19
                right = max(dx for dx, dy in foot_probes) + 0.19
                front = min(dy for dx, dy in foot_probes) - 0.19
                back = max(dy for dx, dy in foot_probes) + 0.19
                side = 1 if x > 0 else -1
                candidates = sorted(
                    (
                        (dx, dy)
                        for dx in (0, 1.35, 2.7, 4.25, 6.15, 7.8)
                        for dy in (0, -2.4, 2.4, -5.1, 5.1, -7.7, 7.7)
                    ),
                    key=lambda v: math.hypot(v[0], v[1]),
                )
                seat = None
                for inward, along in candidates:
                    xx, yy = x - side * inward, y + along
                    if (
                        math.hypot(
                            max(0, abs(xx) - max(abs(left), abs(right))),
                            max(0, abs(yy) - max(abs(front), abs(back))),
                        )
                        < 23.8
                    ):
                        continue
                    extent = (xx + left, xx + right, yy + front, yy + back)
                    if any(
                        extent[0] < e[1] and extent[1] > e[0] and extent[2] < e[3] and extent[3] > e[2]
                        for e in occupied
                    ):
                        continue
                    # A few samples first skip candidates already worse than the current fit.
                    coarse = foot_probes[:: max(1, len(foot_probes) // 12)]
                    heights = (ground(xx + dx, yy + dy, z, 9.0) for dx, dy in coarse)
                    lower_bound = max((hit for hit in heights if hit is not None), default=z)
                    if seat and lower_bound >= seat[2]:
                        continue
                    heights = (ground(xx + dx, yy + dy, z, 9.0) for dx, dy in foot_probes)
                    top = max(z, max((hit for hit in heights if hit is not None), default=z))
                    if not seat or top < seat[2]:
                        seat = (xx, yy, top, extent)
                    if top <= z + 0.22:
                        break
                if seat is None:
                    raise ValueError("Sem margem livre para " + label)
                x, y, z, extent = seat
                occupied.append(extent)
                outline = []
                for v in hull:
                    v = v + v.normalized() * 0.09
                    outline.append(
                        (
                            x + v.x * sx * math.cos(yaw) - v.y * sy * math.sin(yaw),
                            y + v.x * sx * math.sin(yaw) + v.y * sy * math.cos(yaw),
                        )
                    )
                if len(outline) > 2:
                    banks.solid(outline, -1.71, z, "pedra_molhada", 0.075)
            elif name == "incensario":
                cx = sum(v.x for v in crest) / len(crest)
                cy = sum(v.y for v in crest) / len(crest)
                x -= sx * (cx * math.cos(yaw) - cy * math.sin(yaw))
                y -= sy * (cx * math.sin(yaw) + cy * math.cos(yaw))
            elif name == "relevo":
                sx = 4.24 / width
                sz = 6.30 / (hi - lo)
                sy = min(1.0, 0.43 / max(depth, 0.01))
                side = 1 if x > 0 else -1
                # Visible carved face flush with the projecting frame.
                x -= side * (0.20 + max(v.y for v in pts) * sy - 0.012)
                z = 5.35
            elif name not in ("incensario", "braseiro", "velas", "urnas", "altar", "estandarte", "idolo"):
                if name in ("adorador_a", "adorador_b", "estatua_construtor"):
                    # The lowest footprint is what must fit the offering drum.
                    s = min(sx, 2.22 / max(xmax - xmin, ymax - ymin))
                    sx = sy = sz = s
                    cx = (xmin + xmax) * 0.5
                    cy = (ymin + ymax) * 0.5
                    x -= s * (cx * math.cos(yaw) - cy * math.sin(yaw))
                    y -= s * (cx * math.sin(yaw) + cy * math.cos(yaw))
                h = []
                for vx, vy in samples:
                    xx = x + vx * sx * math.cos(yaw) - vy * sy * math.sin(yaw)
                    yy = y + vx * sx * math.sin(yaw) + vy * sy * math.cos(yaw)
                    hit = ground(xx, yy, z)
                    if hit is not None:
                        h.append(hit)
                if h:
                    z = sorted(h)[int((len(h) - 1) * 0.73)]
            z -= lo * sz
            ob.location = (x, y, z)
            ob.scale = (sx, sy, sz)
            ob.rotation_euler.z = yaw
            r.update(
                position=[round(x, 5), round(z, 5), round(-y, 5)],
                yaw=round(yaw, 6),
                scale=[round(sx, 6), round(sz, 6), round(sy, 6)],
            )
            proxy = cols["prev"].objects.get("Estudo_" + label[5:])
            if proxy:
                bpy.data.objects.remove(proxy, do_unlink=True)
            o = object_in("Tripo_" + label[5:], None, target)
            o.instance_type = "COLLECTION"
            o.instance_collection = source
            o.location = ob.location
            o.rotation_euler = ob.rotation_euler
            o.scale = ob.scale
            if name == "braseiro":
                for fire in data["fogos"]:
                    if fire["nome"] == label:
                        fire["position"] = [
                            r["position"][0],
                            round(z + (hi - lo) * sz * 0.946, 5),
                            r["position"][2],
                        ]
                        for pre in ("Chama_", "Brasas_"):
                            bpy.data.objects[pre + label[5:]].location = (x, y, fire["position"][1])
            count += 1
        if banks is not None:
            inst("Leito_sob_" + name, banks.mesh("Contato_" + name, m), cols["casca"])
        results[name] = dict(
            instancias=count,
            largura=round(width, 4),
            profundidade=round(depth, 4),
            altura=round(hi - lo, 4),
            base=round(lo, 5),
        )
        print("PEÇA_VINCULADA", name, results[name], flush=True)
    (D / "scratch/assentamento.json").write_text(json.dumps(results, indent=2))
