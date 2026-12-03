"""Frentes de falha por interseção com planos de clivagem. Uma bancada partilha rumo e mergulho."""

from cantaria import *
from mathutils import Matrix


def polyhedron(p, at, sizes, angles, rnd, mat=R):
    pts = [Vector((x, y, z)) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    faces = [
        [pts[j] for j in ix]
        for ix in [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    ]
    for j, (ax, ay, az) in enumerate(
        [
            (-1, -1, 0),
            (-1, 1, 0),
            (1, -1, 0),
            (1, 1, 0),
            (1, 0, 1),
            (-1, 0, 1),
            (0, 1, -1),
            (0, -1, 1),
            (-1, -1, -1),
            (1, 1, 1),
        ]
    ):
        n = Vector(
            (ax + rnd.uniform(-0.24, 0.24), ay + rnd.uniform(-0.22, 0.22), az + rnd.uniform(-0.22, 0.22))
        ).normalized()
        h = rnd.uniform(0.84, 1.17)
        new = []
        cuts = []
        for face in faces:
            out = []
            for a, b in zip(face, face[1:] + face[:1]):
                da = n.dot(a) - h
                db = n.dot(b) - h
                if da <= 0:
                    out.append(a)
                if (da < 0) != (db < 0):
                    q = a.lerp(b, da / (da - db))
                    out.append(q)
                    cuts.append(q)
            if len(out) >= 3:
                new.append(out)
        unique = {tuple(round(x, 5) for x in q): q for q in cuts}
        if len(unique) >= 3:
            cap = list(unique.values())
            center = sum(cap, Vector()) / len(cap)
            u = (cap[0] - center).normalized()
            v = n.cross(u)
            cap.sort(key=lambda q: math.atan2((q - center).dot(v), (q - center).dot(u)))
            new.append(cap)
        faces = new
    rx, ry, rz = angles
    mat4 = (
        Matrix.Translation(Vector(at))
        @ Matrix.Rotation(rz, 4, "Z")
        @ Matrix.Rotation(ry, 4, "Y")
        @ Matrix.Rotation(rx, 4, "X")
        @ Matrix.Diagonal((*sizes, 1.0))
    )
    for face in faces:
        # Successive clipping planes can leave a microscopic collinear edge.
        loop = []
        for q in face:
            if not loop or (q - loop[-1]).length > 0.00025:
                loop.append(q)
        if len(loop) > 2 and (loop[0] - loop[-1]).length < 0.00025:
            loop.pop()
        clean = [
            q
            for j, q in enumerate(loop)
            if (q - loop[j - 1]).cross(loop[(j + 1) % len(loop)] - q).length > 0.000045
        ]
        if len(clean) >= 3:
            p.face([mat4 @ q for q in clean], mat)


def bedding(m, cols):
    import fraturas

    for side in (-1, 1):
        for cell in range(8):
            rnd = random.Random(7731 + cell + 121 * side)
            p = Pedras()
            y0 = -105 + 21.5 * cell
            strike = 0.12 * side + 0.13 * sin(cell * 0.63)
            for j in range(4):
                y = y0 + (j + 0.4) * 5.18 + rnd.uniform(-1.5, 1.5)
                z = rnd.uniform(6, 42) if j % 2 else rnd.uniform(33, 58)
                start = fraturas.bedx(side, y, z)
                dip = rnd.uniform(0.16, 0.52) * (-1 if cell % 5 == 2 else 1)
                for k in range(rnd.randint(3, 6)):
                    xx = side * (start - 2.1 + rnd.uniform(-0.45, 0.45))
                    yy = y + k * 0.83
                    zz = z + k * 0.85
                    size = (rnd.uniform(1.8, 3.4), rnd.uniform(1.35, 2.4), rnd.uniform(4.1, 11.8))
                    polyhedron(p, (xx, yy, zz), size, (dip, side * rnd.uniform(0.08, 0.28), strike), rnd)
            for j in range(14):
                y = y0 + rnd.random() * 21.5
                x = side * rnd.uniform(28.2, 37.7)
                tall = rnd.uniform(0.8, 3.4)
                dy = rnd.uniform(0.47, 1.85)
                polyhedron(
                    p,
                    (x, y, -1.57 + tall * 0.66),
                    (rnd.uniform(0.66, 2), dy, tall),
                    (0.5 + strike, 0.22 * side, rnd.uniform(-0.4, 0.4)),
                    rnd,
                    W if tall < 1.38 else R,
                )
            # Split calcite roots fan over fault faces and taper into the standing water.
            for j in range(6):
                y = y0 + rnd.uniform(0, 21.5)
                z = rnd.uniform(10, 31)
                x = side * (fraturas.bedx(side, y, z) - 2.45)
                for strand in range(4):
                    l = rnd.uniform(2.3, 8.9)
                    r = rnd.uniform(0.043, 0.127)
                    pts = [
                        (x + side * 0.45, y, z),
                        (x - side * 0.21, y + strand * 0.10, z - l * 0.22),
                        (x - side * 0.46, y + strand * 0.24 + 0.24, z - l * 0.49),
                        (x - side * 0.36, y + strand * 0.30 - 0.12, z - l * 0.72),
                        (x - side * 0.12, y + strand * 0.39, z - l),
                    ]
                    start = len(p.verts)
                    p.tube(pts, [r * 2.3, r * 1.3, r, r * 0.65, r * 0.12], W, 6)
                    for k in range(start, len(p.verts)):
                        p.pigment[k] = (0.71, 0.89, 0.58)
            inst(
                f"Frente_de_falha_{side}_{cell}", p.mesh(f"Planos_de_falha_{side}_{cell}", m), cols["casca"]
            )
    p = Pedras()
    rnd = random.Random(48803)
    for s in (-1, 1):
        for j in range(37):
            x = s * rnd.uniform(11.8, 42)
            y = 57.7 + max(0, 17 - abs(x)) * 0.38 + rnd.uniform(-0.3, 2.3)
            h = rnd.uniform(5, 14)
            z = rnd.uniform(1, 32)
            size = (rnd.uniform(1.5, 4.5), rnd.uniform(2, 4), h)
            polyhedron(p, (x, y, z), size, (0.09 + s * 0.09, s * 0.36, 0.11 * s), rnd)
        for j in range(18):
            x = s * rnd.uniform(11.8, 38)
            polyhedron(
                p,
                (x, 55 + rnd.uniform(-1, 4), -0.4),
                (rnd.uniform(0.7, 3.4), rnd.uniform(0.7, 2.6), rnd.uniform(0.6, 2.6)),
                (0.5, -s * 0.3, 0.13),
                rnd,
                W,
            )
    inst("Escarpa_da_abside", p.mesh("Clivagem_no_nicho", m), cols["altar"])
