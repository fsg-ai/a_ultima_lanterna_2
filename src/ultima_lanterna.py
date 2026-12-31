"""
"A ÚLTIMA LANTERNA" - animação cinematográfica de 10s (24 FPS, 240 frames)
Lago à noite, lua, pinheiros, névoa, vaga-lumes e uma lanterna que acende.

Roteiro:
  0-2s   escuridão azul, só a lua; a câmera desliza rente à água
  2-3s   a lanterna falha, pisca e acende
  3-8s   vaga-lumes sobem da água e giram ao redor do poste
  8-10s  a câmera chega perto da lanterna

Modelo: "Lantern" (Khronos glTF Sample Assets), licença CC0 1.0.

Uso:
  blender --background --python ultima_lanterna.py                 (só gera o .blend)
  blender --background --python ultima_lanterna.py -- --render     (gera e renderiza)
  blender --background --python ultima_lanterna.py -- --still 180  (um frame de teste)
Ou abra na aba Scripting do Blender e clique em Run Script.
"""

import bpy
import math
import os
import random
import sys
import urllib.request
from mathutils import Vector, noise

# ---------------- CONFIGURAÇÃO ----------------
FPS = 24
DURACAO = 10
FRAMES = FPS * DURACAO
RES = (1920, 1080)
SAMPLES = 96
NEVOA = True          # volume; desligue se o render estiver lento
SEED = 7

_arquivo = globals().get("__file__", "")
if os.path.isfile(_arquivo):
    PASTA = os.path.dirname(os.path.abspath(_arquivo))
else:   # texto criado dentro do Blender, sem arquivo no disco
    PASTA = os.path.dirname(bpy.data.filepath) or os.path.expanduser("~")
SAIDA = os.path.join(PASTA, "outputs", "blender")
MODELO = os.path.join(PASTA, "assets", "Lantern.glb")
URL_MODELO = ("https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/"
              "main/Models/Lantern/glTF-Binary/Lantern.glb")


# ---------------- UTILITÁRIOS ----------------
def suave(a, b, t):
    """0 antes de a, 1 depois de b, transição suave no meio."""
    x = min(1.0, max(0.0, (t - a) / (b - a)))
    return x * x * (3 - 2 * x)


def novo_obj(nome, malha, mat=None, loc=(0, 0, 0)):
    obj = bpy.data.objects.new(nome, malha)
    obj.location = loc
    if mat and malha is not None:
        malha.materials.append(mat)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def malha(nome, verts, faces, liso=False):
    m = bpy.data.meshes.new(nome)
    m.from_pydata(verts, [], faces)
    m.update()
    if liso:
        for p in m.polygons:
            p.use_smooth = True
    return m


def material(nome, cor, rough=0.5, metal=0.0, emis=None, forca=0.0):
    mat = bpy.data.materials.new(nome)
    mat.use_nodes = True
    b = mat.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*cor, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emis:
        b.inputs["Emission Color"].default_value = (*emis, 1)
        b.inputs["Emission Strength"].default_value = forca
    return mat


def icosfera(nome, raio, sub=2, ruido=0.0, escala=(1, 1, 1), liso=True):
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=raio)
    for v in bm.verts:
        if ruido:
            v.co *= 1 + noise.noise(v.co * (1.7 / raio) + Vector((raio * 13, 0, 0))) * ruido
        v.co.x *= escala[0]
        v.co.y *= escala[1]
        v.co.z *= escala[2]
    m = bpy.data.meshes.new(nome)
    bm.to_mesh(m)
    bm.free()
    if liso:
        for p in m.polygons:
            p.use_smooth = True
    return m


# ---------------- CENA BASE ----------------
def preparar_cena():
    # Limpa os dados sem reiniciar as preferências do Blender
    for colecao in (bpy.data.objects, bpy.data.meshes, bpy.data.materials,
                    bpy.data.lights, bpy.data.cameras, bpy.data.worlds):
        for item in list(colecao):
            colecao.remove(item)
    cena = bpy.context.scene
    cena.frame_start, cena.frame_end = 1, FRAMES
    cena.render.fps = FPS
    cena.render.resolution_x, cena.render.resolution_y = RES
    cena.render.engine = "CYCLES"
    cena.cycles.samples = SAMPLES
    cena.cycles.use_adaptive_sampling = True
    cena.cycles.use_denoising = True
    cena.cycles.max_bounces = 6
    cena.cycles.volume_bounces = 0
    cena.cycles.sample_clamp_indirect = 8.0
    cena.render.use_persistent_data = True
    cena.render.use_motion_blur = False
    usar_gpu(cena)
    cena.view_settings.view_transform = "AgX"
    cena.view_settings.exposure = 0.25
    return cena


def usar_gpu(cena):
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for tipo in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
            try:
                prefs.compute_device_type = tipo
            except TypeError:
                continue
            prefs.get_devices()
            gpus = [d for d in prefs.devices if d.type == tipo]
            if gpus:
                for d in prefs.devices:
                    d.use = d.type == tipo
                cena.cycles.device = "GPU"
                print("Render na GPU:", tipo)
                return
    except (KeyError, AttributeError):
        pass
    cena.cycles.device = "CPU"
    print("Render na CPU")


# ---------------- CÉU E LUA ----------------
DIR_LUA = Vector((-0.20, 1.0, 0.235)).normalized()


def criar_ceu():
    mundo = bpy.data.worlds.new("Noite")
    bpy.context.scene.world = mundo
    mundo.use_nodes = True
    nt = mundo.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new

    coord = N("ShaderNodeTexCoord")
    sep = N("ShaderNodeSeparateXYZ")
    L(coord.outputs["Generated"], sep.inputs[0])

    rampa = N("ShaderNodeValToRGB")
    el = rampa.color_ramp.elements
    el[0].position, el[0].color = 0.0, (0.045, 0.095, 0.17, 1)
    el[1].position, el[1].color = 0.55, (0.0015, 0.003, 0.012, 1)
    meio = rampa.color_ramp.elements.new(0.16)
    meio.color = (0.012, 0.028, 0.075, 1)
    L(sep.outputs["Z"], rampa.inputs["Fac"])

    # Estrelas
    vor = N("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 170
    L(coord.outputs["Generated"], vor.inputs["Vector"])
    corte = N("ShaderNodeMapRange")
    corte.inputs["From Min"].default_value = 0.085
    corte.inputs["From Max"].default_value = 0.03
    corte.inputs["To Max"].default_value = 2.2
    L(vor.outputs["Distance"], corte.inputs["Value"])

    soma = N("ShaderNodeVectorMath")
    soma.operation = "ADD"
    L(rampa.outputs["Color"], soma.inputs[0])
    L(corte.outputs["Result"], soma.inputs[1])

    fundo = N("ShaderNodeBackground")
    L(soma.outputs[0], fundo.inputs["Color"])
    saida = N("ShaderNodeOutputWorld")
    L(fundo.outputs[0], saida.inputs["Surface"])


def criar_lua():
    pos = DIR_LUA * 190
    lua = material("Lua", (0, 0, 0), emis=(0.8, 0.86, 1.0), forca=2.6)
    nt = lua.node_tree
    ruido = nt.nodes.new("ShaderNodeTexNoise")
    ruido.inputs["Scale"].default_value = 0.28
    ruido.inputs["Detail"].default_value = 6
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    mapa = nt.nodes.new("ShaderNodeMapRange")
    mapa.inputs["From Min"].default_value = 0.35
    mapa.inputs["From Max"].default_value = 0.65
    mapa.inputs["To Min"].default_value = 1.1
    mapa.inputs["To Max"].default_value = 3.2
    nt.links.new(geo.outputs["Position"], ruido.inputs["Vector"])
    nt.links.new(ruido.outputs["Fac"], mapa.inputs["Value"])
    nt.links.new(mapa.outputs["Result"], nt.nodes["Principled BSDF"].inputs["Emission Strength"])
    obj = novo_obj("Lua", icosfera("Lua", 7.0, 4), lua, pos)
    obj.visible_shadow = False

    sol = bpy.data.lights.new("LuzLua", "SUN")
    sol.energy, sol.color, sol.angle = 0.9, (0.45, 0.6, 1.0), math.radians(2)
    o = novo_obj("LuzLua", sol)
    o.rotation_euler = (-DIR_LUA + Vector((0.55, 0, -0.35))).to_track_quat("-Z", "Y").to_euler()

    preench = bpy.data.lights.new("Preenchimento", "SUN")
    preench.energy, preench.color = 0.12, (0.3, 0.45, 0.9)
    o = novo_obj("Preenchimento", preench)
    o.rotation_euler = (math.radians(55), 0, math.radians(-25))


# ---------------- ÁGUA, ILHA, PÍER ----------------
def criar_agua():
    agua = material("Agua", (0.004, 0.012, 0.022), rough=0.06)
    nt = agua.node_tree
    N, L = nt.nodes.new, nt.links.new
    geo = N("ShaderNodeNewGeometry")
    mapa = N("ShaderNodeMapping")
    mapa.inputs["Scale"].default_value = (0.55, 1.1, 1.0)
    ruido = N("ShaderNodeTexNoise")
    ruido.noise_dimensions = "4D"
    ruido.inputs["Scale"].default_value = 1.0
    ruido.inputs["Detail"].default_value = 2.0
    bump = N("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.35
    L(geo.outputs["Position"], mapa.inputs["Vector"])
    L(mapa.outputs["Vector"], ruido.inputs["Vector"])
    L(ruido.outputs["Fac"], bump.inputs["Height"])
    L(bump.outputs["Normal"], nt.nodes["Principled BSDF"].inputs["Normal"])
    for f in range(1, FRAMES + 1):
        ruido.inputs["W"].default_value = (f - 1) / FPS * 0.28
        ruido.inputs["W"].keyframe_insert("default_value", frame=f)
    s = 260
    novo_obj("Lago", malha("Lago", [(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)],
                           [(0, 1, 2, 3)]), agua)


def criar_ilha_e_pier():
    pedra = material("Pedra", (0.045, 0.05, 0.055), rough=0.85)
    musgo = material("Musgo", (0.018, 0.045, 0.02), rough=0.95)
    madeira = material("Madeira", (0.075, 0.038, 0.018), rough=0.6)

    novo_obj("Ilha", icosfera("Ilha", 2.4, 4, 0.22, (1.15, 1.0, 0.16)), musgo, (0.3, 0.2, -0.05))
    for i in range(38):
        a = i / 38 * math.tau + random.uniform(-0.08, 0.08)
        if -1.9 < a - math.tau * 0.75 < -1.2:
            continue
        r = random.uniform(0.18, 0.5)
        o = novo_obj(f"Rocha{i}", icosfera(f"Rocha{i}", r, 2, 0.45, (1.2, 1, 0.7), liso=False), pedra,
                     (0.3 + math.cos(a) * 2.65, 0.2 + math.sin(a) * 2.3, random.uniform(0.0, 0.12)))
        o.rotation_euler.z = random.uniform(0, math.tau)

    def caixa(nome, sx, sy, sz, loc, giro=0.0):
        x, y, z = sx / 2, sy / 2, sz / 2
        v = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z),
             (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
        f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        o = novo_obj(nome, malha(nome, v, f), madeira, loc)
        o.rotation_euler.z = giro
        mod = o.modifiers.new("Chanfro", "BEVEL")
        mod.width, mod.segments = 0.02, 2
        return o

    y, i = -1.9, 0
    while y > -13.0:
        caixa(f"Tabua{i}", 1.5 + random.uniform(-0.1, 0.1), 0.3, 0.07,
              (random.uniform(-0.03, 0.03), y, 0.27 + random.uniform(-0.012, 0.012)),
              random.uniform(-0.025, 0.025))
        if i % 7 == 0:
            for x in (-0.78, 0.78):
                caixa(f"Estaca{i}_{x}", 0.15, 0.15, 1.1, (x, y, 0.05))
        y -= 0.35
        i += 1


# ---------------- FLORESTA ----------------
def malha_pinheiro(nome, mat):
    verts, faces = [], []
    lados, camadas = 11, 8
    for c in range(camadas):
        t = c / camadas
        base = 0.12 + t * 0.82
        raio = 0.26 * (1 - t) + 0.035
        ini = len(verts)
        for k in range(lados):
            a = k / lados * math.tau + c * 0.6
            r = raio * random.uniform(0.6, 1.15)
            verts.append((math.cos(a) * r, math.sin(a) * r, base + random.uniform(-0.025, 0.015)))
        verts.append((0, 0, base + 0.19))
        topo = len(verts) - 1
        faces += [(ini + k, ini + (k + 1) % lados, topo) for k in range(lados)]
    m = malha(nome, verts, faces)
    m.materials.append(mat)
    return m


def criar_floresta():
    mat = material("Pinho", (0.004, 0.012, 0.012), rough=1.0)
    modelos = [malha_pinheiro(f"Pinheiro{i}", mat) for i in range(4)]
    terra = material("Margem", (0.004, 0.009, 0.01), rough=1.0)

    def arvore(x, y, h, z=0.0):
        o = novo_obj("Arvore", random.choice(modelos), loc=(x, y, z))
        o.scale = (h * random.uniform(0.8, 1.1), h * random.uniform(0.8, 1.1), h)
        o.rotation_euler.z = random.uniform(0, math.tau)

    # Margem distante, mais baixa sob a lua
    for i in range(520):
        x = random.uniform(-90, 90)
        y = random.uniform(46, 70)
        vale = 0.35 + 0.65 * suave(3, 24, abs(x - y * DIR_LUA.x))
        arvore(x, y, random.uniform(3.5, 8.0) * vale)
    # Margens laterais
    for i in range(240):
        lado = random.choice((-1, 1))
        y = random.uniform(2, 48)
        arvore(lado * (random.uniform(17, 34) + y * 0.12), y, random.uniform(3.0, 7.5))
    for x in range(-88, 89, 8):
        novo_obj("Banco", icosfera("Banco", 6.0, 3, 0.3, (1.3, 1.0, 0.14)), terra, (x, 60, -0.2))


# ---------------- LANTERNA (modelo CC0) ----------------
def obter_modelo():
    if os.path.isfile(MODELO):
        return True
    try:
        os.makedirs(os.path.dirname(MODELO), exist_ok=True)
        print("Baixando modelo da lanterna (~9 MB)...")
        urllib.request.urlretrieve(URL_MODELO, MODELO + ".parte")
        os.replace(MODELO + ".parte", MODELO)
        return True
    except Exception as erro:
        raise RuntimeError(f"Não consegui baixar o modelo. Baixe {URL_MODELO} "
                           f"e salve em {MODELO}. Erro: {erro}")


def criar_lanterna():
    obter_modelo()
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=MODELO)
    partes = {o.name.split("_")[-1].split(".")[0]: o for o in set(bpy.data.objects) - antes if o.type == "MESH"}
    raiz = next(o for o in set(bpy.data.objects) - antes if o.parent is None)
    bpy.context.view_layer.update()

    escala = 4.6 / 25.7
    base = Vector((0.0, 0.3, 0.2))
    raiz.scale = raiz.scale * escala
    raiz.location = base
    bpy.context.view_layer.update()

    topo_corrente = base + Vector((9.58, 0.0, 21.7)) * escala
    centro = base + Vector((9.58, 0.0, 17.7)) * escala

    # Pivô no topo da corrente para a lanterna balançar
    pivo = novo_obj("PivoLanterna", None, loc=topo_corrente)
    bpy.context.view_layer.update()
    for nome in ("Chain", "Lantern"):
        peca = partes.get(nome)
        if peca:
            mundo = peca.matrix_world.copy()
            peca.parent = pivo
            peca.matrix_parent_inverse = pivo.matrix_world.inverted()
            peca.matrix_world = mundo
            peca.visible_shadow = False   # deixa a luz interna iluminar a cena

    luz = bpy.data.lights.new("Chama", "POINT")
    luz.color, luz.shadow_soft_size = (1.0, 0.48, 0.14), 0.12
    chama = novo_obj("Chama", luz)
    chama.parent = pivo
    chama.location = centro - topo_corrente

    brilho = material("Brilho", (0, 0, 0), emis=(1.0, 0.5, 0.12), forca=0.0)
    nucleo = novo_obj("Nucleo", icosfera("Nucleo", 0.075, 3, escala=(1, 1, 1.5)), brilho)
    nucleo.parent = pivo
    nucleo.location = chama.location
    nucleo.visible_shadow = False

    # Nós de emissão do próprio modelo, para acender junto
    emissores = []
    for nome in ("Lantern",):
        peca = partes.get(nome)
        for slot in (peca.material_slots if peca else []):
            for n in slot.material.node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED":
                    emissores.append(n.inputs["Emission Strength"])

    piscadas = {50: 0.5, 51: 0.6, 52: 0.05, 53: 0.0, 54: 0.0, 55: 0.35, 56: 0.1,
                57: 0.0, 58: 0.0, 59: 0.0, 60: 0.7, 61: 0.25, 62: 0.15}
    for f in range(1, FRAMES + 1):
        t = (f - 1) / FPS
        acesa = piscadas.get(f, 0.0) if f < 63 else suave(2.55, 3.4, t) * 0.85 + 0.15
        tremor = 1 + noise.noise(Vector((t * 5.0, 0.3, 0))) * 0.22
        v = acesa * tremor
        luz.energy = 260 * v
        luz.keyframe_insert("energy", frame=f)
        s = brilho.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
        s.default_value = 22 * v
        s.keyframe_insert("default_value", frame=f)
        for e in emissores:
            e.default_value = 7 * v
            e.keyframe_insert("default_value", frame=f)
        pivo.rotation_euler = (math.radians(2.0) * math.sin(t * 1.9),
                               math.radians(4.5) * math.sin(t * 2.4 + 1.0), 0)
        pivo.keyframe_insert("rotation_euler", frame=f)
    return centro


# ---------------- VAGA-LUMES ----------------
def criar_vagalumes(n=110):
    mats = [material("VagaA", (0, 0, 0), emis=(0.75, 1.0, 0.22), forca=14),
            material("VagaB", (0, 0, 0), emis=(1.0, 0.68, 0.18), forca=14)]
    malhas = []
    for i, m in enumerate(mats):
        g = icosfera(f"Vaga{i}", 0.017, 1)
        g.materials.append(m)
        malhas.append(g)

    for i in range(n):
        o = novo_obj(f"Vagalume{i}", malhas[i % 2])
        inicio = random.uniform(2.8, 6.5)
        a0, r0 = random.uniform(0, math.tau), random.uniform(2.0, 7.0)
        r1 = random.uniform(0.9, 2.8)
        z1 = random.uniform(0.7, 4.8)
        vel = random.uniform(0.25, 0.7)
        fase = random.uniform(0, math.tau)
        livre = i % 4 == 0      # alguns ficam soltos sobre o lago
        for f in range(1, FRAMES + 1, 2):
            t = (f - 1) / FPS
            k = suave(inicio, inicio + 3.5, t)
            r = r0 if livre else r0 + (r1 - r0) * k
            a = a0 + t * vel * (0.15 if livre else 0.25 + k)
            z = 0.1 + (z1 - 0.1) * k + 0.18 * math.sin(t * 2.1 + fase)
            o.location = (0.8 + math.cos(a) * r, 0.3 + math.sin(a) * r, z)
            pisca = 0.65 + 0.35 * math.sin(t * 5 + fase)
            o.scale = (suave(inicio, inicio + 0.6, t) * pisca,) * 3
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)


# ---------------- NÉVOA ----------------
def criar_nevoa():
    if not NEVOA:
        return
    mat = bpy.data.materials.new("Nevoa")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.45, 0.62, 0.9, 1)
    vol.inputs["Density"].default_value = 0.016
    vol.inputs["Anisotropy"].default_value = 0.4
    saida = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(vol.outputs[0], saida.inputs["Volume"])
    x, y0, y1, z = 45, -20, 45, 3.2
    v = [(-x, y0, 0.01), (x, y0, 0.01), (x, y1, 0.01), (-x, y1, 0.01),
         (-x, y0, z), (x, y0, z), (x, y1, z), (-x, y1, z)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    novo_obj("Nevoa", malha("Nevoa", v, f), mat)


# ---------------- CÂMERA ----------------
def hermite(chaves, t):
    """Spline suave (Catmull-Rom) por chaves (tempo, Vector)."""
    n = len(chaves)
    i = 0
    while i < n - 2 and t > chaves[i + 1][0]:
        i += 1
    (t0, p0), (t1, p1) = chaves[i], chaves[i + 1]

    def tang(k):
        if k == 0 or k == n - 1:
            return Vector((0, 0, 0))
        return (chaves[k + 1][1] - chaves[k - 1][1]) / (chaves[k + 1][0] - chaves[k - 1][0])

    d = t1 - t0
    s = min(1, max(0, (t - t0) / d))
    s2, s3 = s * s, s * s * s
    return (p0 * (2 * s3 - 3 * s2 + 1) + tang(i) * d * (s3 - 2 * s2 + s)
            + p1 * (-2 * s3 + 3 * s2) + tang(i + 1) * d * (s3 - s2))


def criar_camera(centro):
    cam = bpy.data.cameras.new("Camera")
    obj = novo_obj("Camera", cam)
    bpy.context.scene.camera = obj
    cam.dof.use_dof = True
    cam.dof.aperture_fstop = 1.6

    pos = [(0.0, Vector((2.6, -17.0, 0.95))),
           (3.0, Vector((0.7, -12.0, 1.35))),
           (6.5, Vector((-2.6, -7.8, 2.1))),
           (10.0, Vector((0.1, -4.9, 2.75)))]
    olhar = [(0.0, Vector((0.2, 0.0, 2.6))),
             (3.0, Vector((0.8, 0.3, 2.6))),
             (6.5, Vector((0.9, 0.3, 2.7))),
             (10.0, Vector((1.35, 0.3, 3.05)))]
    for f in range(1, FRAMES + 1):
        t = (f - 1) / FPS
        p, a = hermite(pos, t), hermite(olhar, t)
        obj.location = p
        obj.rotation_euler = (a - p).to_track_quat("-Z", "Y").to_euler()
        cam.lens = 30 + 12 * suave(5.5, 10.0, t)
        cam.dof.focus_distance = (centro - p).length
        obj.keyframe_insert("location", frame=f)
        obj.keyframe_insert("rotation_euler", frame=f)
        cam.keyframe_insert("lens", frame=f)
        cam.dof.keyframe_insert("focus_distance", frame=f)


# ---------------- BLOOM (compositor) ----------------
def criar_bloom(cena):
    """Funciona no Blender 4.x e 5.x; se a API mudar, segue sem bloom."""
    try:
        if hasattr(cena, "compositing_node_group"):        # 5.x
            nt = bpy.data.node_groups.new("Comp", "CompositorNodeTree")
            cena.compositing_node_group = nt
            nt.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
            saida = nt.nodes.new("NodeGroupOutput")
        else:                                              # 4.x
            cena.use_nodes = True
            nt = cena.node_tree
            nt.nodes.clear()
            saida = nt.nodes.new("CompositorNodeComposite")
        rl = nt.nodes.new("CompositorNodeRLayers")
        g = nt.nodes.new("CompositorNodeGlare")
        if "Type" in g.inputs:                             # 4.5+/5.x
            for nome, valor in (("Type", "Bloom"), ("Threshold", 1.2),
                                ("Strength", 0.55), ("Size", 0.55)):
                if nome in g.inputs:
                    g.inputs[nome].default_value = valor
        else:
            g.glare_type, g.threshold, g.size, g.mix = "FOG_GLOW", 1.2, 7, -0.3
        nt.links.new(rl.outputs["Image"], g.inputs["Image"])
        nt.links.new(g.outputs["Image"], saida.inputs[0])
    except Exception as erro:
        print("Aviso: bloom não configurado:", erro)


def configurar_video(cena):
    img = cena.render.image_settings
    if hasattr(img, "media_type"):      # 5.x
        img.media_type = "VIDEO"
    img.file_format = "FFMPEG"
    cena.render.ffmpeg.format = "MPEG4"
    cena.render.ffmpeg.codec = "H264"
    cena.render.ffmpeg.constant_rate_factor = "HIGH"
    cena.render.filepath = "//ultima_lanterna.mp4"   # ao lado do .blend


# ---------------- MAIN ----------------
def main():
    random.seed(SEED)
    cena = preparar_cena()
    criar_ceu()
    criar_lua()
    criar_agua()
    criar_ilha_e_pier()
    criar_floresta()
    centro = criar_lanterna()
    criar_vagalumes()
    criar_nevoa()
    criar_camera(centro)
    criar_bloom(cena)
    configurar_video(cena)

    os.makedirs(SAIDA, exist_ok=True)
    cena.frame_set(1)
    blend = os.path.join(SAIDA, "ultima_lanterna.blend")
    try:
        bpy.ops.file.pack_all()          # embute as texturas no .blend
    except RuntimeError:
        pass
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    print(f"Cena salva em: {blend}  ({FRAMES} frames a {FPS} fps)")

    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--still" in args:
        cena.frame_set(int(args[args.index("--still") + 1]))
        if hasattr(cena.render.image_settings, "media_type"):
            cena.render.image_settings.media_type = "IMAGE"
        cena.render.image_settings.file_format = "PNG"
        cena.render.filepath = os.path.join(SAIDA, f"frame_{cena.frame_current:03d}.png")
        bpy.ops.render.render(write_still=True)
    elif "--render" in args:
        bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
