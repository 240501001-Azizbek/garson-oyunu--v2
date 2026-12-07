import json
import os
import math
import struct
import wave

import bpy


PROJE_KLASORU = os.path.dirname(os.path.abspath(__file__))


def malzeme_olustur(isim, renk, metalik=0.0, puruz=0.65):
    malzeme = bpy.data.materials.new(name=isim)
    malzeme.diffuse_color = renk
    if malzeme.node_tree is not None:
        shader = malzeme.node_tree.nodes.get("Principled BSDF")
        if shader is None:
            raise RuntimeError("Malzemede Principled BSDF dugumu bulunamadi.")
        shader.inputs["Base Color"].default_value = renk
        shader.inputs["Metallic"].default_value = metalik
        shader.inputs["Roughness"].default_value = puruz
    return malzeme


def emisyon_malzeme(isim, renk, guc=1.0):
    malzeme = bpy.data.materials.new(name=isim)
    malzeme.use_nodes = True
    malzeme.node_tree.nodes.clear()
    emisyon = malzeme.node_tree.nodes.new("ShaderNodeEmission")
    emisyon.inputs["Color"].default_value = renk
    emisyon.inputs["Strength"].default_value = guc
    cikis = malzeme.node_tree.nodes.new("ShaderNodeOutputMaterial")
    malzeme.node_tree.links.new(emisyon.outputs["Emission"], cikis.inputs["Surface"])
    return malzeme


def _koleksiyona_tasi(nesne, klasor, isim, renk, metalik, puruz):
    nesne.name = isim
    for mevcut_koleksiyon in list(nesne.users_collection):
        mevcut_koleksiyon.objects.unlink(nesne)
    klasor.objects.link(nesne)
    nesne.data.materials.append(
        malzeme_olustur(isim + "_malzeme", renk, metalik, puruz)
    )
    return nesne


def kutu(klasor, isim, konum, olcu, renk, metalik=0.0, puruz=0.65):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=konum)
    nesne = bpy.context.object
    nesne.dimensions = olcu
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return _koleksiyona_tasi(nesne, klasor, isim, renk, metalik, puruz)


def kure(klasor, isim, konum, yaricap, renk, metalik=0.0, puruz=0.65):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=16,
        ring_count=8,
        radius=yaricap,
        location=konum,
    )
    nesne = bpy.context.object
    for yuzey in nesne.data.polygons:
        yuzey.use_smooth = True
    return _koleksiyona_tasi(nesne, klasor, isim, renk, metalik, puruz)


def emisyonlu_kure(klasor, isim, konum, yaricap, renk, guc=1.5):
    nesne = kure(klasor, isim, konum, yaricap, renk, puruz=0.3)
    nesne.data.materials.clear()
    nesne.data.materials.append(emisyon_malzeme(isim + "_isik", renk, guc))
    return nesne


def elipsoid(klasor, isim, konum, boyutlar, renk, puruz=0.65):
    nesne = kure(klasor, isim, konum, 1.0, renk, puruz=puruz)
    nesne.scale = boyutlar
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return nesne


def silindir(klasor, isim, konum, yaricap, yukseklik, renk, metalik=0.0, puruz=0.65):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=32,
        radius=yaricap,
        depth=yukseklik,
        location=konum,
    )
    nesne = bpy.context.object
    return _koleksiyona_tasi(nesne, klasor, isim, renk, metalik, puruz)


def koni(klasor, isim, konum, alt_yaricap, ust_yaricap, yukseklik, renk):
    bpy.ops.mesh.primitive_cone_add(
        vertices=24,
        radius1=alt_yaricap,
        radius2=ust_yaricap,
        depth=yukseklik,
        location=konum,
    )
    nesne = bpy.context.object
    return _koleksiyona_tasi(nesne, klasor, isim, renk, 0.05, 0.55)


def halka(klasor, isim, konum, buyuk_yaricap, kucuk_yaricap, renk, metalik=0.0):
    bpy.ops.mesh.primitive_torus_add(
        major_segments=32,
        minor_segments=12,
        major_radius=buyuk_yaricap,
        minor_radius=kucuk_yaricap,
        location=konum,
    )
    nesne = bpy.context.object
    for yuzey in nesne.data.polygons:
        yuzey.use_smooth = True
    return _koleksiyona_tasi(nesne, klasor, isim, renk, metalik, 0.35)


def model_birlestir(isim, parcalar):
    if not parcalar:
        raise ValueError("Model birlestirmek icin en az bir parca gerekli.")
    bpy.ops.object.select_all(action="DESELECT")
    for parca in parcalar:
        parca.select_set(True)
    bpy.context.view_layer.objects.active = parcalar[0]
    bpy.ops.object.join()
    parcalar[0].name = isim
    return parcalar[0]


def dondur(nesne, x=0.0, y=0.0, z=0.0):
    nesne.rotation_euler = (x, y, z)
    return nesne


def prosedurel_doku_ekle(malzeme, renk1, renk2, yogunluk, kabartma):
    dugumler = malzeme.node_tree.nodes
    shader = dugumler.get("Principled BSDF")
    if shader is None:
        raise RuntimeError("Dokulu yuzey icin Principled BSDF dugumu bulunamadi.")
    koordinat = dugumler.new("ShaderNodeTexCoord")
    noise = dugumler.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = yogunluk
    noise.inputs["Detail"].default_value = 4.0
    noise.inputs["Roughness"].default_value = 0.72
    ramp = dugumler.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = renk1
    ramp.color_ramp.elements[1].color = renk2
    bump = dugumler.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = kabartma
    links = malzeme.node_tree.links
    links.new(koordinat.outputs["Generated"], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], shader.inputs["Base Color"])
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], shader.inputs["Normal"])


def ses_dosyasi_olustur(klasor, isim, baslangic, bitis, sure):
    ornekleme = 22050
    kare_sayisi = int(ornekleme * sure)
    veri = bytearray()
    for kare in range(kare_sayisi):
        oran = kare / max(1, kare_sayisi - 1)
        frekans = baslangic + (bitis - baslangic) * oran
        zar = min(1.0, kare / (ornekleme * 0.008), (kare_sayisi - kare) / (ornekleme * 0.035))
        ton = math.sin(2.0 * math.pi * frekans * kare / ornekleme)
        veri.extend(struct.pack("<h", int(ton * zar * 6000)))
    os.makedirs(klasor, exist_ok=True)
    yol = os.path.join(klasor, isim + ".wav")
    with wave.open(yol, "wb") as ses:
        ses.setnchannels(1)
        ses.setsampwidth(2)
        ses.setframerate(ornekleme)
        ses.writeframes(veri)


def ortam_sesi_olustur(klasor, isim):
    ornekleme = 22050
    sure = 6.0
    kare_sayisi = int(ornekleme * sure)
    veri = bytearray()
    for kare in range(kare_sayisi):
        zaman = kare / ornekleme
        dalga = math.sin(2.0 * math.pi * 0.5 * zaman)
        if isim == "bahce_ambiyans":
            ton = (
                0.52 * math.sin(2.0 * math.pi * 46 * zaman + 0.12 * dalga)
                + 0.28 * math.sin(2.0 * math.pi * 63 * zaman + 0.08 * dalga)
                + 0.12 * math.sin(2.0 * math.pi * 112 * zaman)
                + 0.04 * math.sin(2.0 * math.pi * 470 * zaman + 0.1 * dalga)
            )
        else:
            ton = (
                0.42 * math.sin(2.0 * math.pi * 760 * zaman + 0.2 * dalga)
                + 0.28 * math.sin(2.0 * math.pi * 980 * zaman + 0.1 * dalga)
                + 0.16 * math.sin(2.0 * math.pi * 1370 * zaman)
            )
        veri.extend(struct.pack("<h", int(ton * 1450)))
    os.makedirs(klasor, exist_ok=True)
    yol = os.path.join(klasor, isim + ".wav")
    with wave.open(yol, "wb") as ses:
        ses.setnchannels(1)
        ses.setsampwidth(2)
        ses.setframerate(ornekleme)
        ses.writeframes(veri)


def aktif_seviye_yolunu_oku():
    ayar_yolu = os.path.join(PROJE_KLASORU, "oyun_ayar.json")
    with open(ayar_yolu, "r", encoding="utf-8-sig") as dosya:
        ayar = json.load(dosya)
    veri_klasoru = ayar["veri_klasoru"]
    if not os.path.isabs(veri_klasoru):
        veri_klasoru = os.path.join(PROJE_KLASORU, veri_klasoru)
    with open(os.path.join(veri_klasoru, "seviye.json"), "r", encoding="utf-8-sig") as dosya:
        return json.load(dosya)["yol"]


def kavisli_yol_noktalari(noktalar, kivrim=0.98, adim=6):
    sonuc = [tuple(noktalar[0])]
    for sira in range(1, len(noktalar) - 1):
        onceki = noktalar[sira - 1]
        nokta = noktalar[sira]
        sonraki = noktalar[sira + 1]
        gelen = (nokta[0] - onceki[0], nokta[1] - onceki[1])
        giden = (sonraki[0] - nokta[0], sonraki[1] - nokta[1])
        gelen_uzunluk = math.hypot(*gelen)
        giden_uzunluk = math.hypot(*giden)
        if gelen_uzunluk == 0 or giden_uzunluk == 0:
            raise ValueError("Yol kontrol noktalari art arda ayni olamaz.")
        u = (gelen[0] / gelen_uzunluk, gelen[1] / gelen_uzunluk)
        v = (giden[0] / giden_uzunluk, giden[1] / giden_uzunluk)
        capraz = u[0] * v[1] - u[1] * v[0]
        noktasal = u[0] * v[0] + u[1] * v[1]
        aci = math.atan2(capraz, noktasal)
        if abs(aci) < 0.001:
            continue
        if abs(abs(aci) - math.pi) < 0.001:
            raise ValueError("Yol kontrol noktalari U donusu iceremez.")

        tanjant_katsayisi = math.tan(abs(aci) * 0.5)
        yaricap = min(
            kivrim,
            gelen_uzunluk * 0.45 / tanjant_katsayisi,
            giden_uzunluk * 0.45 / tanjant_katsayisi,
        )
        tanjant_uzakligi = yaricap * tanjant_katsayisi
        giris = (
            nokta[0] - u[0] * tanjant_uzakligi,
            nokta[1] - u[1] * tanjant_uzakligi,
        )
        cikis = (
            nokta[0] + v[0] * tanjant_uzakligi,
            nokta[1] + v[1] * tanjant_uzakligi,
        )
        if math.hypot(giris[0] - sonuc[-1][0], giris[1] - sonuc[-1][1]) > 0.01:
            sonuc.append(giris)
        yon = 1.0 if aci > 0 else -1.0
        merkez = (
            giris[0] - yon * u[1] * yaricap,
            giris[1] + yon * u[0] * yaricap,
        )
        baslangic_aci = math.atan2(
            giris[1] - merkez[1],
            giris[0] - merkez[0],
        )
        parca_sayisi = max(adim, math.ceil(abs(aci) * yaricap / 0.11))
        for parca in range(1, parca_sayisi + 1):
            ara_aci = baslangic_aci + aci * parca / parca_sayisi
            sonuc.append((
                merkez[0] + math.cos(ara_aci) * yaricap,
                merkez[1] + math.sin(ara_aci) * yaricap,
            ))
    if math.hypot(noktalar[-1][0] - sonuc[-1][0], noktalar[-1][1] - sonuc[-1][1]) > 0.01:
        sonuc.append(tuple(noktalar[-1]))
    return sonuc


def yol_meshini_olustur(nesne, kontrol_noktalari, yol_malzeme, kenar_malzeme):
    merkezler = kavisli_yol_noktalari(kontrol_noktalari)
    ofsetler = (-0.74, -0.59, 0.59, 0.74)
    ust_z = -0.15
    alt_z = -0.23
    satir_genisligi = len(ofsetler)
    vertices = []
    for z in (ust_z, alt_z):
        for sira, (x, y) in enumerate(merkezler):
            onceki = merkezler[max(0, sira - 1)]
            sonraki = merkezler[min(len(merkezler) - 1, sira + 1)]
            dx = sonraki[0] - onceki[0]
            dy = sonraki[1] - onceki[1]
            uzunluk = math.hypot(dx, dy)
            if uzunluk == 0:
                raise ValueError("Yuruyus yolu art arda ayni noktalari iceremez.")
            normal = (-dy / uzunluk, dx / uzunluk)
            for ofset in ofsetler:
                vertices.append((x + normal[0] * ofset, y + normal[1] * ofset, z))

    faces = []
    material_index = []
    for sira in range(len(merkezler) - 1):
        for serit in range(satir_genisligi - 1):
            a = sira * satir_genisligi + serit
            b = a + satir_genisligi
            faces.append((a, b, b + 1, a + 1))
            c = len(merkezler) * satir_genisligi + a
            d = c + satir_genisligi
            faces.append((c + 1, d + 1, d, c))
            kenar = 1 if serit in (0, 2) else 0
            material_index.extend((kenar, kenar))

        ust_sol = sira * satir_genisligi
        ust_sag = ust_sol + satir_genisligi - 1
        alt_sol = len(merkezler) * satir_genisligi + ust_sol
        alt_sag = len(merkezler) * satir_genisligi + ust_sag
        ust_sol_son = ust_sol + satir_genisligi
        ust_sag_son = ust_sag + satir_genisligi
        alt_sol_son = alt_sol + satir_genisligi
        alt_sag_son = alt_sag + satir_genisligi
        faces.extend((
            (ust_sol, ust_sol_son, alt_sol_son, alt_sol),
            (ust_sag_son, ust_sag, alt_sag, alt_sag_son),
        ))
        material_index.extend((1, 1))

    for column in (0, satir_genisligi - 1):
        alt = len(merkezler) * satir_genisligi + column
        faces.append((column, alt, alt + satir_genisligi, column + satir_genisligi))
        material_index.append(1)
        son = (len(merkezler) - 1) * satir_genisligi + column
        alt_son = len(merkezler) * satir_genisligi + son
        faces.append((son, son + satir_genisligi, alt_son + satir_genisligi, alt_son))
        material_index.append(1)

    mesh = bpy.data.meshes.new("CayBahcesi_YuruyusYolu")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    eski_mesh = nesne.data
    nesne.data = mesh
    bpy.data.meshes.remove(eski_mesh)
    nesne.location = (0, 0, 0)
    mesh.materials.append(yol_malzeme)
    mesh.materials.append(kenar_malzeme)
    for polygon, malzeme_no in zip(mesh.polygons, material_index):
        polygon.material_index = malzeme_no


scene = bpy.context.scene
for nesne in list(scene.objects):
    bpy.data.objects.remove(nesne, do_unlink=True)

eski_sablonlar = bpy.data.collections.get("Sablonlar")
if eski_sablonlar is not None:
    bpy.data.collections.remove(eski_sablonlar, do_unlink=True)

eski_dunya = scene.world
scene.world = None
if eski_dunya is not None and eski_dunya.users == 0:
    bpy.data.worlds.remove(eski_dunya)

for metin_adi in ("oyun_bge", "oyun_bge.py"):
    eski_metin = bpy.data.texts.get(metin_adi)
    if eski_metin is not None:
        bpy.data.texts.remove(eski_metin)

for malzeme in list(bpy.data.materials):
    if malzeme.name.endswith("_malzeme") and malzeme.users == 0:
        bpy.data.materials.remove(malzeme)

scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_percentage = 100
scene.eevee.taa_samples = 64
scene.eevee.taa_render_samples = 96
scene.eevee.shadow_pool_size = "1024"
scene.world = bpy.data.worlds.new("Dunya")
scene.world.color = (0.025, 0.045, 0.09)
scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (
    0.018,
    0.028,
    0.065,
    1.0,
)
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.2

bpy.ops.mesh.primitive_plane_add(size=32, location=(9, 4, -0.2))
zemin = bpy.context.object
zemin.name = "Zemin"
zemin_mat = malzeme_olustur(
    "Zemin_malzeme",
    (0.055, 0.19, 0.105, 1.0),
    puruz=0.95,
)
prosedurel_doku_ekle(
    zemin_mat,
    (0.025, 0.09, 0.045, 1.0),
    (0.095, 0.25, 0.105, 1.0),
    38.0,
    0.035,
)
zemin.data.materials.append(zemin_mat)

bpy.ops.object.light_add(type="SUN", location=(8, -8, 18))
isik = bpy.context.object
isik.name = "Gunes"
isik.data.energy = 1.2
isik.data.color = (1.0, 0.72, 0.48)
isik.data.angle = math.radians(22)
isik.data.use_shadow = True
isik.rotation_euler = (math.radians(62), 0.0, math.radians(22))

bpy.ops.object.light_add(type="AREA", location=(1, -3, 10))
dolgu_isigi = bpy.context.object
dolgu_isigi.name = "Dolgu_Isigi"
dolgu_isigi.data.energy = 280
dolgu_isigi.data.color = (1.0, 0.79, 0.61)
dolgu_isigi.data.shape = "DISK"
dolgu_isigi.data.size = 12
dolgu_isigi.data.use_shadow = False
dolgu_isigi.rotation_euler = (math.radians(20), 0.0, math.radians(-18))

_yol_noktalari = aktif_seviye_yolunu_oku()
_min_x = min(nokta[0] for nokta in _yol_noktalari)
_max_x = max(nokta[0] for nokta in _yol_noktalari)
_min_y = min(nokta[1] for nokta in _yol_noktalari)
_max_y = max(nokta[1] for nokta in _yol_noktalari)
_isiklik_noktalari = (
    (_min_x + 1.5, _min_y - 1.0, 3.2),
    ((_min_x + _max_x) * 0.5, _min_y - 1.0, 3.4),
    (_max_x - 1.5, _min_y + 0.5, 3.2),
    (_min_x + 1.5, _max_y + 1.0, 3.2),
    ((_min_x + _max_x) * 0.5, _max_y + 1.0, 3.4),
    (_yol_noktalari[-1][0], _yol_noktalari[-1][1], 2.5),
)
for _sira, _konum in enumerate(_isiklik_noktalari, 1):
    bpy.ops.object.light_add(type="POINT", location=_konum)
    _isik = bpy.context.object
    _isik.name = "Bahce_Isik_%02d" % _sira
    _isik.data.color = (1.0, 0.62, 0.31)
    _isik.data.energy = 145 if _sira < 6 else 210
    _isik.data.shadow_soft_size = 1.65
    _isik.data.use_shadow = False

bpy.ops.object.camera_add(location=(9, -11, 13))
kamera = bpy.context.object
kamera.name = "Camera"
kamera.data.lens = 32
kamera.data.clip_end = 200
kamera.rotation_euler = (math.radians(50), 0.0, 0.0)
scene.camera = kamera
if bpy.context.screen is not None:
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_perspective = "CAMERA"

template_collection = bpy.data.collections.new("Sablonlar")
scene.collection.children.link(template_collection)

yol_sablonu = kutu(
    template_collection,
    "Yol",
    (0, 0, 0),
    (1, 1, 0.2),
    (0.34, 0.23, 0.13, 1),
    puruz=0.9,
)
yol_mat = yol_sablonu.data.materials[0]
prosedurel_doku_ekle(
    yol_mat,
    (0.18, 0.11, 0.055, 1.0),
    (0.48, 0.33, 0.2, 1.0),
    24.0,
    0.025,
)
kenar_mat = malzeme_olustur(
    "Yol_kenar_malzeme",
    (0.72, 0.52, 0.28, 1.0),
    puruz=0.8,
)
prosedurel_doku_ekle(
    kenar_mat,
    (0.42, 0.25, 0.1, 1.0),
    (0.78, 0.58, 0.32, 1.0),
    30.0,
    0.012,
)
yol_meshini_olustur(yol_sablonu, aktif_seviye_yolunu_oku(), yol_mat, kenar_mat)
halka(
    template_collection,
    "Menzil_Halkasi",
    (0, 0, 0),
    0.5,
    0.018,
    (0.3, 0.9, 0.56, 1.0),
    metalik=0.15,
)
etkilesim_halkasi = halka(
    template_collection,
    "Etkilesim_Halasi",
    (0, 0, 0),
    0.46,
    0.055,
    (1.0, 0.72, 0.22, 1.0),
    metalik=0.1,
)
etkilesim_halkasi.data.materials.clear()
etkilesim_halkasi.data.materials.append(
    emisyon_malzeme(
        "Etkilesim_Halasi_isik",
        (1.0, 0.62, 0.12, 1.0),
        guc=2.1,
    )
)
model_birlestir(
    "Yuva",
    [
        silindir(
            template_collection,
            "Yuva_taban",
            (0, 0, 0.05),
            0.43,
            0.16,
            (0.08, 0.12, 0.18, 1),
            metalik=0.7,
        ),
        halka(
            template_collection,
            "Yuva_halka",
            (0, 0, 0.16),
            0.32,
            0.045,
            (0.9, 0.57, 0.15, 1),
            metalik=0.55,
        ),
    ],
)

model_birlestir(
    "Cevre_Kaya",
    [
        kure(template_collection, "Kaya_ana", (0, 0, 0.13), 0.28, (0.25, 0.3, 0.29, 1), puruz=0.92),
        kure(template_collection, "Kaya_kucuk1", (0.22, 0.06, 0.09), 0.17, (0.34, 0.36, 0.31, 1), puruz=0.95),
        kure(template_collection, "Kaya_kucuk2", (-0.19, 0.03, 0.08), 0.14, (0.18, 0.23, 0.22, 1), puruz=0.92),
    ],
)

model_birlestir(
    "Cevre_Agac",
    [
        silindir(template_collection, "Agac_govde", (0, 0, 0.3), 0.11, 0.6, (0.24, 0.1, 0.035, 1), puruz=0.9),
        koni(template_collection, "Agac_alt_dal", (0, 0, 0.62), 0.52, 0.08, 0.78, (0.035, 0.25, 0.13, 1)),
        koni(template_collection, "Agac_orta_dal", (0, 0, 1.0), 0.39, 0.05, 0.72, (0.045, 0.34, 0.17, 1)),
        koni(template_collection, "Agac_ust_dal", (0, 0, 1.35), 0.26, 0.02, 0.62, (0.07, 0.43, 0.2, 1)),
    ],
)

model_birlestir(
    "Cevre_Masa",
    [
        silindir(template_collection, "Masa_ayak", (0, 0, 0.3), 0.075, 0.6, (0.22, 0.12, 0.055, 1), puruz=0.8),
        silindir(template_collection, "Masa_taban", (0, 0, 0.06), 0.34, 0.12, (0.18, 0.09, 0.035, 1), puruz=0.82),
        silindir(template_collection, "Masa_tabla", (0, 0, 0.78), 0.58, 0.12, (0.36, 0.18, 0.07, 1), puruz=0.72),
        silindir(template_collection, "Cay_tabagi", (0.22, 0, 0.85), 0.16, 0.025, (0.9, 0.82, 0.62, 1), puruz=0.35),
        silindir(template_collection, "Cay_bardagi", (0.22, 0, 0.96), 0.085, 0.2, (0.72, 0.22, 0.055, 1), metalik=0.12, puruz=0.28),
        kutu(template_collection, "Sandalye_oturak", (0.82, 0, 0.46), (0.52, 0.52, 0.12), (0.29, 0.15, 0.065, 1), puruz=0.78),
        kutu(template_collection, "Sandalye_sirt", (1.04, 0, 0.75), (0.12, 0.52, 0.58), (0.34, 0.18, 0.075, 1), puruz=0.78),
        silindir(template_collection, "Semsiye_direk", (0, 0, 1.52), 0.045, 1.48, (0.16, 0.18, 0.14, 1), metalik=0.35),
        koni(template_collection, "Semsiye_tente", (0, 0, 2.3), 0.98, 0.04, 0.48, (0.57, 0.12, 0.09, 1)),
        kure(template_collection, "Semsiye_tepe", (0, 0, 2.56), 0.075, (0.9, 0.68, 0.24, 1), metalik=0.2),
        emisyonlu_kure(
            template_collection,
            "Masa_feneri",
            (-0.25, 0, 1.02),
            0.075,
            (1.0, 0.55, 0.16, 1),
            guc=2.2,
        ),
    ],
)

model_birlestir(
    "Cevre_Tabela",
    [
        silindir(template_collection, "Tabela_direk_sol", (0, 0, 0.7), 0.06, 1.4, (0.22, 0.12, 0.055, 1), puruz=0.8),
        silindir(template_collection, "Tabela_direk_sag", (1.5, 0, 0.7), 0.06, 1.4, (0.22, 0.12, 0.055, 1), puruz=0.8),
        kutu(template_collection, "Tabela_tahta", (0.75, 0, 1.35), (1.9, 0.12, 0.58), (0.34, 0.17, 0.065, 1), puruz=0.8),
    ],
)
tabela_curve = bpy.data.curves.new("Cevre_Tabela_yazi_egrisi", type="FONT")
tabela_curve.body = "CAY BAHCESI"
tabela_curve.align_x = "CENTER"
tabela_curve.align_y = "CENTER"
tabela_curve.size = 0.24
tabela_yazi = bpy.data.objects.new("Cevre_Tabela_Yazi", tabela_curve)
template_collection.objects.link(tabela_yazi)
tabela_yazi.data.materials.append(
    emisyon_malzeme("Cevre_Tabela_yazi_malzeme", (1.0, 0.86, 0.52, 1.0), guc=1.2)
)

model_birlestir(
    "Semaver",
    [
        silindir(
            template_collection, "Semaver_alt", (0, 0, 0.12), 0.52, 0.22,
            (0.28, 0.095, 0.025, 1), metalik=0.68,
        ),
        silindir(
            template_collection, "Semaver_govde", (0, 0, 0.68), 0.37, 0.85,
            (0.62, 0.22, 0.045, 1), metalik=0.55,
        ),
        halka(
            template_collection, "Semaver_serit", (0, 0, 0.42), 0.38, 0.045,
            (0.95, 0.62, 0.15, 1), metalik=0.7,
        ),
        silindir(
            template_collection, "Semaver_boyun", (0, 0, 1.18), 0.21, 0.2,
            (0.64, 0.26, 0.055, 1), metalik=0.55,
        ),
        koni(
            template_collection, "Semaver_kapak", (0, 0, 1.38), 0.23, 0.04,
            0.24, (0.88, 0.5, 0.09, 1),
        ),
        dondur(
            halka(
                template_collection, "Semaver_kulp", (-0.48, 0, 0.72), 0.23, 0.055,
                (0.12, 0.16, 0.2, 1), metalik=0.65,
            ),
            x=math.pi / 2,
        ),
        dondur(silindir(
            template_collection, "Semaver_agiz", (0.44, 0, 0.79), 0.09, 0.42,
            (0.78, 0.31, 0.055, 1), metalik=0.5,
        ), y=math.pi / 2),
    ],
)

model_birlestir(
    "Semaver_Buhar",
    [
        elipsoid(template_collection, "Buhar_alt", (0, 0, 0.1), (0.11, 0.11, 0.16), (0.82, 0.9, 0.92, 1), puruz=0.28),
        elipsoid(template_collection, "Buhar_orta", (0.07, 0, 0.28), (0.1, 0.1, 0.14), (0.9, 0.94, 0.94, 1), puruz=0.25),
        elipsoid(template_collection, "Buhar_ust", (-0.04, 0, 0.44), (0.08, 0.08, 0.12), (0.95, 0.97, 0.96, 1), puruz=0.22),
    ],
)

model_birlestir(
    "Uzayli_yesil",
    [
        elipsoid(template_collection, "Uzayli_yesil_govde", (0, 0, 0.38), (0.28, 0.24, 0.4), (0.08, 0.5, 0.16, 1)),
        kure(template_collection, "Uzayli_yesil_kafa", (0, -0.03, 0.96), 0.36, (0.12, 0.72, 0.22, 1)),
        kure(template_collection, "Uzayli_yesil_goz_sol", (-0.14, -0.32, 1.0), 0.105, (0.95, 0.98, 1, 1)),
        kure(template_collection, "Uzayli_yesil_goz_sag", (0.14, -0.32, 1.0), 0.105, (0.95, 0.98, 1, 1)),
        kure(template_collection, "Uzayli_yesil_gozbebek_sol", (-0.14, -0.41, 1.0), 0.05, (0.01, 0.025, 0.035, 1)),
        kure(template_collection, "Uzayli_yesil_gozbebek_sag", (0.14, -0.41, 1.0), 0.05, (0.01, 0.025, 0.035, 1)),
        elipsoid(template_collection, "Uzayli_yesil_kol_sol", (-0.36, -0.02, 0.48), (0.12, 0.13, 0.29), (0.08, 0.58, 0.17, 1)),
        elipsoid(template_collection, "Uzayli_yesil_kol_sag", (0.36, -0.02, 0.48), (0.12, 0.13, 0.29), (0.08, 0.58, 0.17, 1)),
        silindir(template_collection, "Uzayli_yesil_anten", (0, 0, 1.36), 0.035, 0.24, (0.95, 0.7, 0.12, 1)),
        kure(template_collection, "Uzayli_yesil_antenucu", (0, 0, 1.5), 0.09, (1.0, 0.28, 0.12, 1)),
    ],
)

model_birlestir(
    "Uzayli_ufo",
    [
        silindir(template_collection, "UFO_govde", (0, 0, 0.28), 0.5, 0.18, (0.12, 0.24, 0.62, 1), metalik=0.72),
        halka(template_collection, "UFO_isik_seridi", (0, 0, 0.29), 0.4, 0.055, (0.1, 0.9, 1, 1), metalik=0.2),
        kure(template_collection, "UFO_kubbe", (0, 0, 0.48), 0.3, (0.22, 0.72, 0.95, 1), metalik=0.35, puruz=0.22),
        kure(template_collection, "UFO_isik1", (-0.3, 0, 0.21), 0.065, (1, 0.25, 0.12, 1)),
        kure(template_collection, "UFO_isik2", (0.3, 0, 0.21), 0.065, (1, 0.25, 0.12, 1)),
        kure(template_collection, "UFO_isik3", (0, -0.3, 0.21), 0.065, (0.2, 1, 0.45, 1)),
        kure(template_collection, "UFO_isik4", (0, 0.3, 0.21), 0.065, (0.2, 1, 0.45, 1)),
    ],
)

model_birlestir(
    "Uzayli_robot",
    [
        silindir(template_collection, "Robot_taban", (0, 0, 0.12), 0.3, 0.2, (0.19, 0.22, 0.27, 1), metalik=0.75),
        kutu(template_collection, "Robot_govde", (0, 0, 0.5), (0.48, 0.36, 0.52), (0.56, 0.61, 0.68, 1), metalik=0.75),
        kutu(template_collection, "Robot_kafa", (0, 0, 0.94), (0.53, 0.42, 0.36), (0.72, 0.76, 0.8, 1), metalik=0.68),
        kure(template_collection, "Robot_goz1", (-0.13, -0.23, 1.0), 0.07, (0.15, 0.95, 1, 1)),
        kure(template_collection, "Robot_goz2", (0.13, -0.23, 1.0), 0.07, (0.15, 0.95, 1, 1)),
        silindir(template_collection, "Robot_anten", (0, 0, 1.2), 0.035, 0.2, (0.82, 0.55, 0.12, 1), metalik=0.5),
        kure(template_collection, "Robot_antenucu", (0, 0, 1.31), 0.07, (1.0, 0.24, 0.1, 1)),
    ],
)

model_birlestir(
    "Uzayli_boss",
    [
        elipsoid(template_collection, "Boss_govde", (0, 0, 0.62), (0.72, 0.58, 0.82), (0.32, 0.08, 0.24, 1), puruz=0.42),
        kure(template_collection, "Boss_kafa", (0, -0.02, 1.48), 0.62, (0.55, 0.14, 0.39, 1), metalik=0.12, puruz=0.34),
        kure(template_collection, "Boss_goz_sol", (-0.24, -0.53, 1.55), 0.14, (1.0, 0.68, 0.12, 1), puruz=0.22),
        kure(template_collection, "Boss_goz_sag", (0.24, -0.53, 1.55), 0.14, (1.0, 0.68, 0.12, 1), puruz=0.22),
        kure(template_collection, "Boss_gozbebek_sol", (-0.24, -0.65, 1.55), 0.065, (0.035, 0.015, 0.04, 1)),
        kure(template_collection, "Boss_gozbebek_sag", (0.24, -0.65, 1.55), 0.065, (0.035, 0.015, 0.04, 1)),
        dondur(koni(template_collection, "Boss_boynuz_sol", (-0.37, 0, 2.04), 0.2, 0.03, 0.56, (0.92, 0.47, 0.15, 1)), x=0.18),
        dondur(koni(template_collection, "Boss_boynuz_sag", (0.37, 0, 2.04), 0.2, 0.03, 0.56, (0.92, 0.47, 0.15, 1)), x=0.18),
        elipsoid(template_collection, "Boss_kol_sol", (-0.68, 0, 0.72), (0.2, 0.22, 0.48), (0.42, 0.1, 0.3, 1)),
        elipsoid(template_collection, "Boss_kol_sag", (0.68, 0, 0.72), (0.2, 0.22, 0.48), (0.42, 0.1, 0.3, 1)),
        halka(template_collection, "Boss_gogus_isigi", (0, -0.4, 0.77), 0.2, 0.065, (1.0, 0.26, 0.12, 1)),
    ],
)

for isim, renk in (
    ("CanBar_Arka", (0.24, 0.035, 0.045, 1.0)),
    ("CanBar_Dolgu", (0.18, 0.88, 0.28, 1.0)),
):
    can_bar = kutu(
        template_collection,
        isim,
        (0, 0, 0),
        (0.82, 0.085, 0.035),
        renk,
    )
    can_bar.data.materials.clear()
    can_bar.data.materials.append(
        emisyon_malzeme(isim + "_isik", renk, guc=1.2)
    )

for isim, renk in (
    ("CanBar_Boss_Arka", (0.10, 0.015, 0.08, 1.0)),
    ("CanBar_Boss_Dolgu", (1.0, 0.56, 0.12, 1.0)),
):
    can_bar = kutu(
        template_collection,
        isim,
        (0, 0, 0),
        (1.65, 0.15, 0.05),
        renk,
    )
    can_bar.data.materials.clear()
    can_bar.data.materials.append(
        emisyon_malzeme(isim + "_isik", renk, guc=1.8)
    )

for isim, tur, renk in (
    ("Atis_Simit", "halka", (1.0, 0.58, 0.12, 1.0)),
    ("Atis_Cay", "kure", (0.36, 0.86, 1.0, 1.0)),
    ("Atis_Lokum", "kutu", (1.0, 0.34, 0.68, 1.0)),
):
    if tur == "halka":
        atis = halka(template_collection, isim, (0, 0, 0), 0.16, 0.055, renk)
    elif tur == "kure":
        atis = kure(template_collection, isim, (0, 0, 0), 0.14, renk)
    else:
        atis = kutu(template_collection, isim, (0, 0, 0), (0.23, 0.23, 0.23), renk)
    atis.data.materials.clear()
    atis.data.materials.append(
        emisyon_malzeme(isim + "_isik", renk, guc=2.0)
    )

sicak_cay = kure(
    template_collection,
    "Yetenek_Cay",
    (0, 0, 0),
    0.19,
    (1.0, 0.72, 0.25, 1.0),
    puruz=0.2,
)
sicak_cay.data.materials.clear()
sicak_cay.data.materials.append(
    emisyon_malzeme("Yetenek_Cay_isik", (1.0, 0.58, 0.16, 1.0), guc=2.8)
)
sicak_cay_sicrama = halka(
    template_collection,
    "Cay_Sicrama",
    (0, 0, 0),
    1.35,
    0.045,
    (1.0, 0.58, 0.16, 1.0),
)
sicak_cay_sicrama.data.materials.clear()
sicak_cay_sicrama.data.materials.append(
    emisyon_malzeme("Cay_Sicrama_isik", (1.0, 0.52, 0.12, 1.0), guc=2.2)
)
boss_darbe_efekti = halka(
    template_collection,
    "Boss_Darbe",
    (0, 0, 0),
    0.52,
    0.09,
    (1.0, 0.42, 0.16, 1.0),
)
boss_darbe_efekti.data.materials.clear()
boss_darbe_efekti.data.materials.append(
    emisyon_malzeme("Boss_Darbe_isik", (1.0, 0.36, 0.12, 1.0), guc=2.8)
)
dusman_darbe_efekti = halka(
    template_collection,
    "Dusman_Darbe",
    (0, 0, 0),
    0.28,
    0.06,
    (1.0, 0.86, 0.42, 1.0),
)
dusman_darbe_efekti.data.materials.clear()
dusman_darbe_efekti.data.materials.append(
    emisyon_malzeme("Dusman_Darbe_isik", (1.0, 0.75, 0.24, 1.0), guc=2.4)
)
semaver_darbe_efekti = halka(
    template_collection,
    "Semaver_Darbe",
    (0, 0, 0),
    1.05,
    0.075,
    (1.0, 0.18, 0.08, 1.0),
)
semaver_darbe_efekti.data.materials.clear()
semaver_darbe_efekti.data.materials.append(
    emisyon_malzeme("Semaver_Darbe_isik", (1.0, 0.12, 0.04, 1.0), guc=2.8)
)
tehdit_halkasi = halka(
    template_collection,
    "Tehdit_Halasi",
    (0, 0, 0),
    0.46,
    0.055,
    (1.0, 0.18, 0.1, 1.0),
)
tehdit_halkasi.data.materials.clear()
tehdit_halkasi.data.materials.append(
    emisyon_malzeme("Tehdit_Halasi_isik", (1.0, 0.12, 0.06, 1.0), guc=2.4)
)

semaver_parilti = halka(
    template_collection,
    "Semaver_Parilti",
    (0, 0, 1.48),
    0.48,
    0.035,
    (1.0, 0.64, 0.18, 1.0),
)
semaver_parilti.data.materials.clear()
semaver_parilti.data.materials.append(
    emisyon_malzeme(
        "Semaver_Parilti_isik",
        (1.0, 0.56, 0.12, 1.0),
        guc=1.5,
    )
)

model_birlestir(
    "Kule_simit",
    [
        silindir(template_collection, "Simit_kule_taban", (0, 0, 0.12), 0.36, 0.22, (0.12, 0.15, 0.18, 1), metalik=0.72),
        silindir(template_collection, "Simit_kule_direk", (0, 0, 0.6), 0.11, 0.78, (0.77, 0.43, 0.08, 1), metalik=0.7),
        halka(template_collection, "Simit_kule_halka", (0, 0, 1.04), 0.32, 0.12, (0.78, 0.36, 0.055, 1), metalik=0.05),
        *[
            kure(
                template_collection,
                "Simit_susam_%02d" % sira,
                (
                    0.32 * math.cos(2 * math.pi * sira / 10),
                    0.32 * math.sin(2 * math.pi * sira / 10),
                    1.145,
                ),
                0.026,
                (0.98, 0.82, 0.48, 1),
                puruz=0.5,
            )
            for sira in range(10)
        ],
    ],
)

model_birlestir(
    "Kule_caydanlik",
    [
        silindir(template_collection, "Caydanlik_taban", (0, 0, 0.1), 0.39, 0.18, (0.12, 0.16, 0.2, 1), metalik=0.7),
        silindir(template_collection, "Caydanlik_govde", (0, 0, 0.55), 0.34, 0.62, (0.52, 0.68, 0.76, 1), metalik=0.72),
        halka(template_collection, "Caydanlik_alt_serit", (0, 0, 0.34), 0.345, 0.025, (0.88, 0.59, 0.2, 1), metalik=0.72),
        halka(template_collection, "Caydanlik_ust_serit", (0, 0, 0.77), 0.345, 0.025, (0.88, 0.59, 0.2, 1), metalik=0.72),
        kure(template_collection, "Caydanlik_ust", (0, 0, 0.84), 0.32, (0.62, 0.78, 0.84, 1), metalik=0.6),
        koni(template_collection, "Caydanlik_kapak", (0, 0, 1.03), 0.19, 0.04, 0.18, (0.9, 0.62, 0.17, 1)),
        dondur(
            halka(template_collection, "Caydanlik_kulp", (-0.38, 0, 0.61), 0.19, 0.045, (0.14, 0.19, 0.24, 1), metalik=0.6),
            x=math.pi / 2,
        ),
        dondur(
            koni(template_collection, "Caydanlik_agiz", (0.42, 0, 0.76), 0.13, 0.025, 0.42, (0.6, 0.75, 0.83, 1)),
            y=math.pi / 2,
        ),
    ],
)

model_birlestir(
    "Kule_lokum",
    [
        silindir(template_collection, "Lokum_tepsi", (0, 0, 0.22), 0.48, 0.08, (0.82, 0.78, 0.66, 1), metalik=0.38),
        silindir(template_collection, "Lokum_taban", (0, 0, 0.1), 0.38, 0.18, (0.13, 0.14, 0.2, 1), metalik=0.7),
        silindir(template_collection, "Lokum_direk", (0, 0, 0.58), 0.1, 0.78, (0.72, 0.31, 0.52, 1), metalik=0.35),
        kutu(template_collection, "Lokum_kat1", (0, 0, 0.48), (0.55, 0.55, 0.24), (0.92, 0.35, 0.55, 1)),
        kutu(template_collection, "Lokum_kat2", (0, 0, 0.86), (0.48, 0.48, 0.24), (0.98, 0.66, 0.77, 1)),
        kure(template_collection, "Lokum_seker_tozu1", (-0.12, -0.3, 0.63), 0.035, (1, 0.93, 0.77, 1)),
        kure(template_collection, "Lokum_seker_tozu2", (0.12, 0.3, 1.0), 0.035, (1, 0.93, 0.77, 1)),
        kure(template_collection, "Lokum_parilti", (0, 0, 1.12), 0.12, (1, 0.86, 0.35, 1)),
    ],
)

model_birlestir(
    "Bekci",
    [
        elipsoid(template_collection, "Bekci_govde", (0, 0, 0.92), (0.28, 0.22, 0.4), (0.94, 0.89, 0.76, 1)),
        elipsoid(template_collection, "Bekci_yuz", (0, -0.025, 1.48), (0.22, 0.2, 0.24), (0.79, 0.53, 0.34, 1)),
        elipsoid(template_collection, "Bekci_onluk", (0, -0.2, 0.88), (0.27, 0.075, 0.38), (0.025, 0.075, 0.09, 1)),
        elipsoid(template_collection, "Bekci_yelek_sol", (-0.11, -0.17, 1.02), (0.13, 0.06, 0.27), (0.035, 0.11, 0.13, 1)),
        elipsoid(template_collection, "Bekci_yelek_sag", (0.11, -0.17, 1.02), (0.13, 0.06, 0.27), (0.035, 0.11, 0.13, 1)),
        elipsoid(template_collection, "Bekci_gomlek_yaka_sol", (-0.07, -0.19, 1.25), (0.07, 0.035, 0.08), (0.95, 0.91, 0.79, 1)),
        elipsoid(template_collection, "Bekci_gomlek_yaka_sag", (0.07, -0.19, 1.25), (0.07, 0.035, 0.08), (0.95, 0.91, 0.79, 1)),
        dondur(elipsoid(template_collection, "Bekci_kol_sol", (-0.34, -0.02, 0.98), (0.11, 0.12, 0.34), (0.9, 0.84, 0.71, 1)), y=-0.18),
        silindir(template_collection, "Bekci_fes", (0, 0, 1.72), 0.22, 0.18, (0.58, 0.08, 0.07, 1)),
        kure(template_collection, "Bekci_fes_puskul", (0, 0, 1.84), 0.07, (0.95, 0.77, 0.35, 1)),
        dondur(elipsoid(template_collection, "Bekci_biyik_sol", (-0.068, -0.214, 1.42), (0.083, 0.035, 0.038), (0.055, 0.028, 0.018, 1)), y=-0.18),
        dondur(elipsoid(template_collection, "Bekci_biyik_sag", (0.068, -0.214, 1.42), (0.083, 0.035, 0.038), (0.055, 0.028, 0.018, 1)), y=0.18),
        kure(template_collection, "Bekci_goz_sol", (-0.08, -0.21, 1.51), 0.025, (0.04, 0.025, 0.018, 1)),
        kure(template_collection, "Bekci_goz_sag", (0.08, -0.21, 1.51), 0.025, (0.04, 0.025, 0.018, 1)),
    ],
)

for yan in ("Sol", "Sag"):
    model_birlestir(
        "Bekci_Bacak_" + yan,
        [
            elipsoid(template_collection, "Bekci_Bacak_govde_" + yan, (0, 0, 0), (0.095, 0.12, 0.31), (0.17, 0.2, 0.24, 1)),
            elipsoid(template_collection, "Bekci_Ayakkabi_" + yan, (0, -0.07, -0.36), (0.14, 0.2, 0.1), (0.12, 0.09, 0.06, 1)),
        ],
    )

model_birlestir(
    "Bekci_Tepsi",
    [
        silindir(template_collection, "Bekci_Tepsi_tabani", (0, 0, 0), 0.25, 0.045, (0.66, 0.42, 0.17, 1), metalik=0.48),
        halka(template_collection, "Bekci_Tepsi_kenari", (0, 0, 0.028), 0.235, 0.018, (0.91, 0.69, 0.34, 1), metalik=0.52),
    ],
)

model_birlestir(
    "Bekci_Urun_Bardak",
    [
        koni(template_collection, "Bekci_Bardak_govde", (-0.08, -0.045, 0.075), 0.055, 0.043, 0.15, (0.64, 0.24, 0.045, 1)),
        halka(template_collection, "Bekci_Bardak_kenari", (-0.08, -0.045, 0.15), 0.047, 0.009, (0.95, 0.86, 0.67, 1)),
    ],
)

bekci_cayi = silindir(
    template_collection,
    "Bekci_Bardak_cay",
    (0, 0, 0.006),
    0.043,
    0.012,
    (0.96, 0.39, 0.055, 1),
)
bekci_cayi.data.materials.clear()
bekci_cayi.data.materials.append(
    emisyon_malzeme("Bekci_Bardak_cay_isik", (1.0, 0.34, 0.06, 1.0), guc=0.8)
)
model_birlestir("Bekci_Urun_Cay", [bekci_cayi])

model_birlestir(
    "Bekci_Urun_Simit",
    [
        halka(template_collection, "Bekci_Tepsi_simit", (0.105, 0.025, 0.075), 0.09, 0.027, (0.78, 0.36, 0.055, 1), metalik=0.08),
        kure(template_collection, "Bekci_Tepsi_simit_susam1", (0.05, 0.01, 0.096), 0.012, (0.94, 0.8, 0.48, 1)),
        kure(template_collection, "Bekci_Tepsi_simit_susam2", (0.14, 0.04, 0.096), 0.012, (0.94, 0.8, 0.48, 1)),
    ],
)

model_birlestir(
    "Bekci_Urun_Demlik",
    [
        silindir(template_collection, "Bekci_Demlik_govde", (0.105, 0.025, 0.09), 0.07, 0.13, (0.56, 0.68, 0.72, 1), metalik=0.65),
        kure(template_collection, "Bekci_Demlik_kapak", (0.105, 0.025, 0.16), 0.045, (0.75, 0.79, 0.73, 1), metalik=0.6),
        kure(template_collection, "Bekci_Demlik_topuz", (0.105, 0.025, 0.205), 0.018, (0.86, 0.58, 0.2, 1), metalik=0.45),
        dondur(koni(template_collection, "Bekci_Demlik_agiz", (0.18, 0.025, 0.115), 0.038, 0.012, 0.13, (0.68, 0.72, 0.66, 1)), y=math.pi / 2),
        halka(template_collection, "Bekci_Demlik_sap", (0.025, 0.025, 0.095), 0.07, 0.012, (0.61, 0.42, 0.2, 1)),
    ],
)

model_birlestir(
    "Bekci_Urun_Lokum",
    [
        kutu(template_collection, "Bekci_Lokum_1", (0.075, -0.005, 0.065), (0.075, 0.075, 0.065), (0.96, 0.43, 0.62, 1)),
        kutu(template_collection, "Bekci_Lokum_2", (0.145, 0.055, 0.065), (0.07, 0.07, 0.06), (0.96, 0.8, 0.54, 1)),
    ],
)

model_birlestir(
    "Bekci_SagKol",
    [
        elipsoid(template_collection, "Bekci_SagKol_kol", (0, 0, 0), (0.075, 0.075, 0.25), (0.91, 0.86, 0.74, 1)),
        elipsoid(template_collection, "Bekci_SagKol_bilek", (0, 0, 0.18), (0.078, 0.078, 0.055), (0.04, 0.12, 0.14, 1)),
    ],
)

model_birlestir(
    "Bekci_Golge",
    [
        elipsoid(template_collection, "Bekci_Golge_yumusak", (0, 0, 0), (0.37, 0.25, 0.018), (0.035, 0.028, 0.022, 1), puruz=1.0),
    ],
)

for seviye in range(1, 4):
    etiket_curve = bpy.data.curves.new("KuleSeviye_%d_yazi" % seviye, type="FONT")
    etiket_curve.body = "Lv.%d" % seviye
    etiket_curve.align_x = "CENTER"
    etiket_curve.align_y = "CENTER"
    etiket_curve.size = 0.3
    etiket = bpy.data.objects.new("KuleSeviye_%d" % seviye, etiket_curve)
    template_collection.objects.link(etiket)
    etiket.data.materials.append(
        emisyon_malzeme(
            "KuleSeviye_%d_malzeme" % seviye,
            (1.0, 0.86, 0.48, 1.0),
            guc=1.4,
        )
    )

for nesne in template_collection.objects:
    nesne.hide_render = True
    nesne.hide_viewport = True


def ui_kutu(isim, olcu, konum, renk, metalik=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    nesne = bpy.context.object
    nesne.name = isim
    nesne.dimensions = olcu
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    nesne.parent = kamera
    nesne.location = konum
    nesne.data.materials.append(
        malzeme_olustur(isim + "_malzeme", renk, metalik=metalik, puruz=0.48)
    )
    return nesne


def ui_yazi(isim, yazi, konum, boyut, renk, hizala_x="CENTER"):
    egri = bpy.data.curves.new(isim + "_egrisi", type="FONT")
    egri.body = yazi
    egri.align_x = hizala_x
    egri.align_y = "CENTER"
    egri.size = boyut
    egri.materials.append(emisyon_malzeme(isim + "_malzeme", renk, guc=1.35))
    nesne = bpy.data.objects.new(isim, egri)
    nesne.parent = kamera
    nesne.location = konum
    scene.collection.objects.link(nesne)
    return nesne


ui_kutu("MENU_PANEL", (3.25, 2.0, 0.06), (0, 0, -4.9), (0.025, 0.045, 0.065, 1))
ui_yazi("MENU_BASLIK", "UZAYLILAR CAY BAHCESINDE", (0, 0.58, -4.72), 0.16, (1.0, 0.84, 0.48, 1))
ui_yazi("MENU_ALT", "WASD Gez | 1/2/3 Kur | U Gelistir | E Sat", (0, 0.18, -4.72), 0.056, (0.83, 0.91, 0.84, 1))
ui_kutu("MENU_OYNAT", (1.55, 0.48, 0.09), (0, -0.38, -4.72), (0.52, 0.12, 0.075, 1), metalik=0.18)
ui_yazi("MENU_OYNAT_YAZI", "OYNAT", (0, -0.38, -4.65), 0.14, (1.0, 0.94, 0.76, 1))

ui_kutu("SONUC_PANEL", (3.25, 2.0, 0.06), (0, 0, -4.9), (0.025, 0.045, 0.065, 1))
ui_yazi("SONUC_BASLIK", "SEMAVER DUSTU!", (0, 0.43, -4.72), 0.17, (1.0, 0.65, 0.45, 1))
ui_yazi("SONUC_ALT", "Bekci savunmayi yeniden kursun mu?", (0, 0.08, -4.72), 0.075, (0.83, 0.91, 0.84, 1))
ui_kutu("SONUC_TEKRAR", (1.8, 0.48, 0.09), (0, -0.4, -4.72), (0.52, 0.12, 0.075, 1), metalik=0.18)
ui_yazi("SONUC_TEKRAR_YAZI", "TEKRAR OYNA", (0, -0.4, -4.65), 0.12, (1.0, 0.94, 0.76, 1))

bpy.ops.mesh.primitive_cube_add(size=1.0)
hud_panel = bpy.context.object
hud_panel.name = "HUD_PANEL"
hud_panel.dimensions = (5.0, 0.58, 0.05)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
hud_panel.parent = kamera
hud_panel.location = (0.0, 1.02, -5.0)
hud_panel.data.materials.append(
    malzeme_olustur("HUD_panel_malzeme", (0.012, 0.028, 0.052, 1.0), metalik=0.15, puruz=0.4)
)

bpy.ops.mesh.primitive_cube_add(size=1.0)
hud_serit = bpy.context.object
hud_serit.name = "HUD_SERIT"
hud_serit.dimensions = (0.055, 0.48, 0.025)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
hud_serit.parent = kamera
hud_serit.location = (-2.43, 1.02, -4.95)
hud_serit.data.materials.append(
    malzeme_olustur("HUD_serit_malzeme", (0.95, 0.55, 0.12, 1.0), metalik=0.45, puruz=0.35)
)

curve = bpy.data.curves.new("HUD_yazi", type="FONT")
curve.body = "ALTIN 157  |  CAN 8  |  DALGA HAZIR"
curve.align_x = "LEFT"
curve.size = 0.08
curve.space_line = 1.0
curve.materials.append(
    emisyon_malzeme("HUD_yazi_malzeme", (1.0, 0.92, 0.72, 1.0), guc=1.5)
)
hud = bpy.data.objects.new("HUD", curve)
hud.parent = kamera
hud.location = (-2.3, 1.17, -4.5)
hud.rotation_euler = (0, 0, 0)
scene.collection.objects.link(hud)

ui_yazi(
    "HUD_KISAYOL",
    "1: Simit | 2: Caydanlik | 3: Lokum | U: Yukselt",
    (2.25, 1.17, -4.5),
    0.05,
    (1.0, 0.78, 0.38, 1.0),
    hizala_x="RIGHT",
)
ui_yazi(
    "HUD_DURUM",
    "WASD: Gez | Yuvaya yaklas, kuleleri savun",
    (-2.3, 0.86, -4.5),
    0.056,
    (0.83, 0.91, 0.84, 1.0),
    hizala_x="LEFT",
)
ui_yazi(
    "HUD_KISAYOL2",
    "E: Sat | Space: Cay | R: Rehber | M: Ses Acik",
    (2.3, 0.86, -4.5),
    0.048,
    (1.0, 0.78, 0.38, 1.0),
    hizala_x="RIGHT",
)
ui_kutu(
    "HUD_OLAY_PANEL",
    (3.8, 0.34, 0.045),
    (0, 0.43, -4.92),
    (0.12, 0.035, 0.02, 1),
)
ui_yazi(
    "HUD_OLAY",
    "",
    (0, 0.43, -4.5),
    0.064,
    (1.0, 0.82, 0.56, 1.0),
)

ui_kutu(
    "REHBER_PANEL",
    (4.05, 2.45, 0.07),
    (0, 0, -4.9),
    (0.025, 0.045, 0.065, 1),
)
ui_yazi(
    "REHBER_BASLIK",
    "CAY BAHCESI REHBERI",
    (0, 0.8, -4.7),
    0.16,
    (1.0, 0.84, 0.48, 1),
)
rehber_metin = ui_yazi(
    "REHBER_METIN",
    "WASD: Garsonu hareket ettir\n"
    "1 / 2 / 3: Yakin yuvaya kule kur\n"
    "U: Yakinindaki kuleyi gelistir\n"
    "E: Yakinindaki kuleyi sat\n"
    "SPACE: Sicak cayla uzaylilari yavaslat\n"
    "M: Sesi ac / kapat",
    (0, 0.08, -4.7),
    0.075,
    (0.9, 0.94, 0.88, 1),
)
rehber_metin.data.space_line = 1.35
ui_yazi(
    "REHBER_ALT",
    "R: REHBERI KAPAT VE DEVAM ET",
    (0, -0.91, -4.7),
    0.064,
    (1.0, 0.72, 0.3, 1),
)

ses_klasoru = os.path.join(PROJE_KLASORU, "sesler")
for ad, baslangic, bitis, sure in (
    ("kur_simit", 560, 900, 0.16),
    ("kur_caydanlik", 360, 720, 0.2),
    ("kur_lokum", 720, 1180, 0.17),
    ("simit_atis", 740, 330, 0.085),
    ("caydanlik_atis", 260, 510, 0.12),
    ("lokum_atis", 980, 620, 0.09),
    ("yukselt", 420, 1180, 0.24),
    ("sat", 620, 240, 0.18),
    ("sicak_cay", 840, 220, 0.22),
    ("adim", 210, 105, 0.105),
    ("etkilesim", 740, 980, 0.11),
    ("tepsi_bos", 190, 130, 0.12),
    ("darbe", 230, 120, 0.18),
    ("tehdit", 310, 260, 0.16),
    ("boss", 180, 55, 0.72),
    ("servis", 760, 1320, 0.11),
    ("dalga", 280, 920, 0.3),
    ("zafer", 520, 1040, 0.38),
    ("yenilgi", 360, 95, 0.48),
    ("ses_ac", 440, 880, 0.13),
):
    ses_dosyasi_olustur(ses_klasoru, ad, baslangic, bitis, sure)
for ad in ("bahce_ambiyans", "semaver_tislama"):
    ortam_sesi_olustur(ses_klasoru, ad)

oyun_metni = bpy.data.texts.load(
    os.path.join(PROJE_KLASORU, "oyun_bge.py"),
)
oyun_metni.name = "oyun_bge.py"

if bpy.app.background:
    print(
        "Arka plan modunda Python bileseni eklenmedi; oyuncuyu "
        "-p oyun_bge.py ile baslatin."
    )
else:
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = zemin
    zemin.select_set(True)
    window = bpy.context.window
    screen = bpy.context.screen
    view_area = next((area for area in screen.areas if area.type == "VIEW_3D"), None)
    if window is None or view_area is None:
        raise RuntimeError("Oyun bilesenini eklemek icin UPBGE arayuzunde calistirin.")
    view_region = next(region for region in view_area.regions if region.type == "WINDOW")
    with bpy.context.temp_override(
        window=window,
        screen=screen,
        area=view_area,
        region=view_region,
        active_object=zemin,
        object=zemin,
        selected_objects=[zemin],
    ):
        bpy.ops.logic.python_component_register(component_name="oyun_bge.OyunKontrol")
        bpy.ops.logic.python_component_create(component_name="oyun_bge.OyunKontrol")

blend_yolu = os.path.join(PROJE_KLASORU, "oyun.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend_yolu)
print("Olusturuldu:", blend_yolu)
