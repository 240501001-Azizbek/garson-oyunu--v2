import json
import math
import os
import sys
from collections import OrderedDict

import aud  # type: ignore[reportMissingImports]
import bge  # type: ignore[reportMissingImports]
from mathutils import Vector  # type: ignore[reportMissingImports]

PROJE_KLASORU = os.path.abspath(bge.logic.expandPath("//"))
if PROJE_KLASORU not in sys.path:
    sys.path.insert(0, PROJE_KLASORU)

import kurallar


def _veri_klasoru():
    ayar_yolu = os.path.join(PROJE_KLASORU, "oyun_ayar.json")
    if os.path.exists(ayar_yolu):
        with open(ayar_yolu, "r", encoding="utf-8-sig") as ayar_dosyasi:
            ayar = json.load(ayar_dosyasi)
        veri = ayar.get("veri_klasoru")
        if veri:
            yol = veri if os.path.isabs(veri) else os.path.join(PROJE_KLASORU, veri)
            if os.path.isdir(yol):
                return yol
    return os.path.join(PROJE_KLASORU, "deneme_verileri", "veri_1")


VERI_KLASORU = _veri_klasoru()
SES_KLASORU = os.path.join(PROJE_KLASORU, "sesler")
SIM_ADIMI = 0.2
_SES_CIHAZI = None
_SES_DOSYALARI = {}
_SES_TUTACAKLARI = []
_SES_ORTAM_TUTACAKLARI = []
_SES_ORTAM_SESLERI = []
_SES_SON_CALINMA = {}
_SES_KAPALI = False
_SES_BOSS_GERILIMI = False
_SES_ADIM_SAYACI = 0
SECILI_YUVA = None
ETKILESIM_YUVASI = None
ETKILESIM_DOLU = False
SON_MESAJ = "Hazir."
SON_MESAJ_SONU = 0.0
_HUD_SON_METNI = None
_HUD_SON_ALT_METNI = None
_HUD_SON_KISAYOL2 = None
_HUD_SON_OLAY_METNI = None
_SON_DALGA_NO = 0
OYUN_MODU = "MENU"
OYUNCU = None
_OYUNCU_SON_ZAMANI = 0.0
_OYUNCU_SON_ADIMI = -1000.0
_OYUNCU_HIZ_VEKTORU = [0.0, 0.0]
_GARSON_YONU = 0.0
_SON_SICAK_CAY = -1000.0
_SON_TEHDIT_UYARISI = -1000.0
_GARSON_SERVIS_BASLANGICI = -1000.0
_GARSON_SERVIS_TURU = None
_TEPSI_URUNU = "simit"
_TEPSI_URUNU_SONU = 0.0
_TEPSI_TABLASI = None
_TEPSI_URUN_NESNELERI = {}
_GARSON_BACAKLARI = {}
_GARSON_SAG_KOL = None
_GARSON_GOLGE = None
_SES_VARYASYON_SIRALARI = {}
_KAMERA_SARSINTI_BASLANGICI = -1000.0
_KAMERA_SARSINTI_GUCU = 0.0
ENGELLER = []
OYUN_EN_BOY_ORANI = 16.0 / 9.0

_SES_KAZANCLARI = {
    "bahce_ambiyans": 0.08,
    "semaver_tislama": 0.035,
    "kur_simit": 0.28,
    "kur_caydanlik": 0.23,
    "kur_lokum": 0.25,
    "simit_atis": 0.15,
    "caydanlik_atis": 0.13,
    "lokum_atis": 0.14,
    "yukselt": 0.22,
    "sat": 0.18,
    "sicak_cay": 0.22,
    "adim": 0.12,
    "etkilesim": 0.15,
    "darbe": 0.2,
    "tehdit": 0.12,
    "tepsi_bos": 0.14,
    "boss": 0.42,
    "dalga": 0.2,
    "servis": 0.17,
    "zafer": 0.25,
    "yenilgi": 0.25,
    "ses_ac": 0.12,
}
_SES_BEKLEMELERI = {
    "simit_atis": 0.32,
    "caydanlik_atis": 0.65,
    "lokum_atis": 0.48,
    "servis": 0.65,
    "dalga": 0.75,
    "adim": 0.2,
    "etkilesim": 0.32,
    "darbe": 0.45,
    "tehdit": 2.4,
    "tepsi_bos": 0.7,
}
SICAK_CAY_MENZILI = 5.0
SICAK_CAY_YAVASLATMA = 20
SICAK_CAY_COOLDOWN = 7.0


def _nesne_ekle(isim, konum):
    scene = bge.logic.getCurrentScene()
    sablon = scene.objectsInactive.get(isim)
    if sablon is None:
        raise RuntimeError("Sahne nesne sablonu bulunamadi: " + isim)
    nesne = scene.addObject(isim, scene.active_camera, 0)
    nesne["oyun_objesi"] = True
    if konum is not None:
        nesne.worldPosition = konum
    nesne.worldOrientation = (0.0, 0.0, 0.0)
    return nesne


def _sesleri_yukle():
    global _SES_CIHAZI, _SES_DOSYALARI
    global _SES_ORTAM_TUTACAKLARI, _SES_ORTAM_SESLERI

    _SES_CIHAZI = aud.Device()
    _SES_DOSYALARI = {}
    _SES_ORTAM_TUTACAKLARI = []
    _SES_ORTAM_SESLERI = []
    for ad in (
        "kur_simit",
        "kur_caydanlik",
        "kur_lokum",
        "simit_atis",
        "caydanlik_atis",
        "lokum_atis",
        "yukselt",
        "sat",
        "sicak_cay",
        "adim",
        "etkilesim",
        "darbe",
        "tehdit",
        "tepsi_bos",
        "boss",
        "dalga",
        "servis",
        "zafer",
        "yenilgi",
        "ses_ac",
    ):
        yol = os.path.join(SES_KLASORU, ad + ".wav")
        if not os.path.isfile(yol):
            raise FileNotFoundError("Oyun sesi bulunamadi: " + yol)
        _SES_DOSYALARI[ad] = aud.Sound.cache(aud.Sound(yol))
    for ad in ("bahce_ambiyans", "semaver_tislama"):
        yol = os.path.join(SES_KLASORU, ad + ".wav")
        if not os.path.isfile(yol):
            raise FileNotFoundError("Oyun ortami sesi bulunamadi: " + yol)
        ses = aud.Sound(yol).loop(-1)
        _SES_ORTAM_SESLERI.append(ses)
        tutacak = _SES_CIHAZI.play(ses)
        kazanc = _SES_KAZANCLARI[ad]
        tutacak.volume = 0.0 if _SES_KAPALI else kazanc
        _SES_ORTAM_TUTACAKLARI.append((tutacak, kazanc))


def _ses_cal(ad, pitch=1.0, volume_scale=1.0):
    if _SES_CIHAZI is None or ad not in _SES_DOSYALARI:
        raise RuntimeError("Oyun sesleri yuklenmeden ses calinamaz.")
    if _SES_KAPALI:
        return False
    simdi = bge.logic.getRealTime()
    bekleme = _SES_BEKLEMELERI.get(ad, 0.12)
    if simdi - _SES_SON_CALINMA.get(ad, -1000.0) < bekleme:
        return False
    _SES_SON_CALINMA[ad] = simdi
    _SES_TUTACAKLARI[:] = [
        (eski_tutacak, eski_kazanc)
        for eski_tutacak, eski_kazanc in _SES_TUTACAKLARI
        if eski_tutacak.status in (aud.STATUS_PLAYING, aud.STATUS_PAUSED)
    ]
    tutacak = _SES_CIHAZI.play(_SES_DOSYALARI[ad])
    kazanc = _SES_KAZANCLARI.get(ad, 0.2)
    tutacak.pitch = pitch
    tutacak.volume = min(1.0, kazanc * volume_scale)
    _SES_TUTACAKLARI.append(
        (tutacak, min(1.0, kazanc * volume_scale))
    )
    del _SES_TUTACAKLARI[:-24]
    return True


def _ses_ortamini_guncelle():
    gerilim_katsayisi = 0.68 if _SES_BOSS_GERILIMI else 1.0
    for tutacak, kazanc in _SES_ORTAM_TUTACAKLARI:
        if tutacak.status not in (aud.STATUS_PLAYING, aud.STATUS_PAUSED):
            raise RuntimeError("Dongulu bahce sesi beklenmedik sekilde durdu.")
        tutacak.volume = (
            0.0
            if _SES_KAPALI
            else kazanc * gerilim_katsayisi
        )


def _ses_tusunu_degistir():
    global _SES_KAPALI
    if bge.logic.keyboard.events[bge.events.MKEY] != bge.logic.KX_INPUT_JUST_ACTIVATED:
        return
    _SES_KAPALI = not _SES_KAPALI
    etkin_tutacaklar = []
    _SES_CIHAZI.lock()
    try:
        for tutacak, kazanc in _SES_TUTACAKLARI:
            if tutacak.status not in (aud.STATUS_PLAYING, aud.STATUS_PAUSED):
                continue
            tutacak.volume = 0.0 if _SES_KAPALI else kazanc
            etkin_tutacaklar.append((tutacak, kazanc))
    finally:
        _SES_CIHAZI.unlock()
    _SES_TUTACAKLARI[:] = etkin_tutacaklar
    _ses_ortamini_guncelle()
    _mesaj_yaz("Ses kapali." if _SES_KAPALI else "Ses acik.")
    if not _SES_KAPALI:
        _ses_cal("ses_ac")


def _mesaj_yaz(metin):
    global SON_MESAJ, SON_MESAJ_SONU
    SON_MESAJ = metin
    SON_MESAJ_SONU = bge.logic.getRealTime() + 2.5


def _varyan_ses_cal(ad, temel_perde=1.0, temel_seviye=1.0):
    sira = _SES_VARYASYON_SIRALARI.get(ad, 0)
    _SES_VARYASYON_SIRALARI[ad] = sira + 1
    perdeler = (0.96, 1.0, 1.04, 0.99)
    seviyeler = (0.92, 1.0, 0.96, 0.94)
    indeks = sira % len(perdeler)
    return _ses_cal(
        ad,
        pitch=temel_perde * perdeler[indeks],
        volume_scale=temel_seviye * seviyeler[indeks],
    )


def _tepsi_urununu_ayarla(tip, sure=None):
    global _TEPSI_URUNU, _TEPSI_URUNU_SONU
    if tip not in (None, "simit", "caydanlik", "lokum"):
        raise ValueError("Gecersiz tepsi urunu: " + str(tip))
    _TEPSI_URUNU = tip
    _TEPSI_URUNU_SONU = (
        bge.logic.getRealTime() + sure if sure is not None else 0.0
    )


def _garson_servis_hareketini_baslat(tur, urun=None):
    global _GARSON_SERVIS_BASLANGICI, _GARSON_SERVIS_TURU
    if tur not in ("ikram", "cay", "bos"):
        raise ValueError("Gecersiz garson servis hareketi: " + str(tur))
    _GARSON_SERVIS_BASLANGICI = bge.logic.getRealTime()
    _GARSON_SERVIS_TURU = tur
    if tur == "bos":
        _tepsi_urununu_ayarla(None, sure=0.9)
    elif urun is not None:
        _tepsi_urununu_ayarla(urun)


def _yerel_vektoru_dunya_yonune_cevir(vektor, yaw):
    cos_yaw = math.cos(yaw)
    sin_yaw = math.sin(yaw)
    return Vector((
        cos_yaw * vektor[0] - sin_yaw * vektor[1],
        sin_yaw * vektor[0] + cos_yaw * vektor[1],
        vektor[2],
    ))


def _yerel_noktayi_dunya_yonune_cevir(konum, yerel, yaw):
    return Vector(konum) + _yerel_vektoru_dunya_yonune_cevir(yerel, yaw)


def _tepsi_nesnelerini_olustur():
    global _TEPSI_TABLASI, _TEPSI_URUN_NESNELERI
    global _GARSON_BACAKLARI, _GARSON_SAG_KOL, _GARSON_GOLGE
    _TEPSI_TABLASI = _nesne_ekle("Bekci_Tepsi", None)
    _TEPSI_URUN_NESNELERI = {
        "bardak": _nesne_ekle("Bekci_Urun_Bardak", None),
        "cay": _nesne_ekle("Bekci_Urun_Cay", None),
        "simit": _nesne_ekle("Bekci_Urun_Simit", None),
        "caydanlik": _nesne_ekle("Bekci_Urun_Demlik", None),
        "lokum": _nesne_ekle("Bekci_Urun_Lokum", None),
    }
    for tur, nesne in _TEPSI_URUN_NESNELERI.items():
        nesne["tepsi_urun_turu"] = tur
        nesne.visible = False
    _GARSON_BACAKLARI = {
        "Sol": _nesne_ekle("Bekci_Bacak_Sol", None),
        "Sag": _nesne_ekle("Bekci_Bacak_Sag", None),
    }
    _GARSON_SAG_KOL = _nesne_ekle("Bekci_SagKol", None)
    _GARSON_GOLGE = _nesne_ekle("Bekci_Golge", None)
    _tepsi_gorselini_guncelle(bge.logic.getRealTime())


def _tepsi_gorselini_guncelle(simdi):
    global _TEPSI_URUNU, _TEPSI_URUNU_SONU, _GARSON_SERVIS_TURU
    if _TEPSI_TABLASI is None or OYUNCU is None:
        raise RuntimeError("Garsonun tepsi nesneleri hazir degil.")
    if _TEPSI_URUNU_SONU and simdi >= _TEPSI_URUNU_SONU:
        _TEPSI_URUNU = getattr(bge.logic, "secili_kule", "simit")
        _TEPSI_URUNU_SONU = 0.0

    servis_fazi = 0.0
    if _GARSON_SERVIS_TURU is not None:
        gecen = (simdi - _GARSON_SERVIS_BASLANGICI) / 0.72
        if gecen >= 1.0:
            _GARSON_SERVIS_TURU = None
        else:
            servis_fazi = math.sin(math.pi * max(0.0, gecen))

    oyuncu_konumu = Vector(OYUNCU.worldPosition)
    servis_uzatmasi = servis_fazi * (0.17 if _GARSON_SERVIS_TURU != "cay" else 0.12)
    tepsi_yereli = Vector((0.43, -0.12 - servis_uzatmasi, 0.24 + 0.1 * servis_fazi))
    tepsi_konumu = _yerel_noktayi_dunya_yonune_cevir(
        oyuncu_konumu,
        tepsi_yereli,
        _GARSON_YONU,
    )
    yaw_yonelimi = (0.0, 0.0, _GARSON_YONU)
    _TEPSI_TABLASI.worldPosition = tepsi_konumu
    _TEPSI_TABLASI.worldOrientation = yaw_yonelimi

    urun_yerelleri = {
        "bardak": (-0.08, -0.045, 0.075),
        "cay": (-0.08, -0.045, 0.118),
        "simit": (0.105, 0.025, 0.075),
        "caydanlik": (0.105, 0.025, 0.09),
        "lokum": (0.075, -0.005, 0.065),
    }
    cay_hazir = simdi - _SON_SICAK_CAY >= SICAK_CAY_COOLDOWN
    for tur, nesne in _TEPSI_URUN_NESNELERI.items():
        nesne.worldPosition = _yerel_noktayi_dunya_yonune_cevir(
            tepsi_konumu,
            urun_yerelleri[tur],
            _GARSON_YONU,
        )
        nesne.worldOrientation = yaw_yonelimi
        nesne.visible = (
            tur == "bardak"
            or (tur == "cay" and cay_hazir)
            or (tur != "cay" and tur == _TEPSI_URUNU)
        )

    _GARSON_GOLGE.worldPosition = (oyuncu_konumu.x, oyuncu_konumu.y, -0.18)
    _GARSON_GOLGE.worldOrientation = (0.0, 0.0, _GARSON_YONU)

    yurume_orani = min(1.0, math.hypot(*_OYUNCU_HIZ_VEKTORU) / 3.6)
    adim_fazi = simdi * 12.0
    for yan, x, faz_kaymasi in (("Sol", -0.12, 0.0), ("Sag", 0.12, math.pi)):
        bacak_fazi = math.sin(adim_fazi + faz_kaymasi) * yurume_orani
        bacak_yereli = (
            x,
            -0.12 * bacak_fazi,
            -0.54 + max(0.0, bacak_fazi) * 0.055,
        )
        bacak = _GARSON_BACAKLARI[yan]
        bacak.worldPosition = _yerel_noktayi_dunya_yonune_cevir(
            oyuncu_konumu,
            bacak_yereli,
            _GARSON_YONU,
        )
        bacak.worldOrientation = (0.32 * bacak_fazi, 0.0, _GARSON_YONU)

    omuz = _yerel_noktayi_dunya_yonune_cevir(
        oyuncu_konumu,
        (0.25, -0.02, 0.09),
        _GARSON_YONU,
    )
    el = _yerel_noktayi_dunya_yonune_cevir(
        tepsi_konumu,
        (0.0, -0.045, 0.02),
        _GARSON_YONU,
    )
    kol_vektoru = el - omuz
    kol_uzunlugu = kol_vektoru.length
    if kol_uzunlugu > 0.01:
        _GARSON_SAG_KOL.worldPosition = (omuz + el) * 0.5
        _GARSON_SAG_KOL.worldOrientation = kol_vektoru.to_track_quat(
            "Z",
            "Y",
        ).to_matrix()
        _GARSON_SAG_KOL.worldScale = (1.0, 1.0, kol_uzunlugu / 0.5)


def _noktaya_uzaklik(x, y, nokta):
    return math.hypot(x - nokta[0], y - nokta[1])


def _yola_yakin(x, y, yol, esik):
    for bas, son in zip(yol, yol[1:]):
        dx = son[0] - bas[0]
        dy = son[1] - bas[1]
        uzunluk2 = dx * dx + dy * dy
        if uzunluk2 == 0:
            continue
        oran = max(
            0.0,
            min(1.0, ((x - bas[0]) * dx + (y - bas[1]) * dy) / uzunluk2),
        )
        yakin_x = bas[0] + oran * dx
        yakin_y = bas[1] + oran * dy
        if math.hypot(x - yakin_x, y - yakin_y) < esik:
            return True
    return False


def _engelle_carpisiyor_mu(x, y):
    karakter_yaricapi = 0.3
    return any(
        math.hypot(x - engel_x, y - engel_y) < yaricap + karakter_yaricapi
        for engel_x, engel_y, yaricap in ENGELLER
    )


def _cevre_olustur(seviye):
    yol = seviye.get("yol", [])
    yuvalar = seviye.get("yuvalar", [])
    if not yol:
        return

    noktalar = yol + yuvalar
    min_x = math.floor(min(nokta[0] for nokta in noktalar) - 2)
    max_x = math.ceil(max(nokta[0] for nokta in noktalar) + 2)
    min_y = math.floor(min(nokta[1] for nokta in noktalar) - 2)
    max_y = math.ceil(max(nokta[1] for nokta in noktalar) + 2)
    adaylar = []
    for x in range(min_x, max_x + 1, 2):
        adaylar.extend(((x, min_y), (x, max_y)))
    for y in range(min_y + 2, max_y, 2):
        adaylar.extend(((min_x, y), (max_x, y)))

    for sira, (x, y) in enumerate(adaylar):
        if _yola_yakin(x, y, yol, 1.35):
            continue
        if any(_noktaya_uzaklik(x, y, yuva) < 1.5 for yuva in yuvalar):
            continue
        mobilya_yeri = sira % 5 == 1 and not _yola_yakin(x, y, yol, 2.4)
        model = "Cevre_Masa" if mobilya_yeri else (
            "Cevre_Agac" if sira % 3 else "Cevre_Kaya"
        )
        boyut = 0.82 + (sira % 4) * 0.08
        taban = {"Cevre_Agac": -0.3, "Cevre_Kaya": -0.28, "Cevre_Masa": -0.3}[model]
        nesne = _nesne_ekle(model, [x, y, -0.2 - taban * boyut])
        if nesne is not None:
            nesne.worldScale = (boyut, boyut, boyut)
            nesne.worldOrientation = (0.0, 0.0, (sira % 6) * 0.35)
            yaricap = {
                "Cevre_Agac": 0.5,
                "Cevre_Kaya": 0.38,
                "Cevre_Masa": 0.82,
            }[model] * boyut
            ENGELLER.append((x, y, yaricap))

    tabela = _nesne_ekle("Cevre_Tabela", [1.0, 9.0, 0.5])
    ENGELLER.append((1.0, 9.0, 0.75))
    tabela.worldOrientation = (0.0, 0.0, 0.0)
    tabela_yazi = _nesne_ekle("Cevre_Tabela_Yazi", [1.75, 8.92, 1.85])
    tabela_yazi.worldOrientation = bge.logic.getCurrentScene().active_camera.worldOrientation


def _kule_gorsellerini_guncelle(scene, kule_nesneleri):
    etiketler = {
        nesne["kule_etiket_yuva"]: nesne
        for nesne in list(scene.objects)
        if "kule_etiket_yuva" in nesne
    }
    for yuva_no, kule in DURUM["kuleler"].items():
        seviye = kule.get("seviye", 1)
        etiket = etiketler.pop(yuva_no, None)
        if etiket is not None and etiket.get("kule_etiket_seviyesi") != seviye:
            etiket.endObject()
            etiket = None
        if etiket is None:
            etiket = _nesne_ekle("KuleSeviye_%d" % seviye, None)
            etiket["kule_etiket_yuva"] = yuva_no
            etiket["kule_etiket_seviyesi"] = seviye
        kule_nesnesi = kule_nesneleri.get(yuva_no)
        if kule_nesnesi is None:
            continue
        nokta = DURUM["seviye"]["yuvalar"][yuva_no - 1]
        etiket.worldPosition = [
            nokta[0] * KOORDINAT_CARPANI,
            nokta[1] * KOORDINAT_CARPANI,
            2.0 + 0.12 * (seviye - 1),
        ]
        etiket.worldOrientation = scene.active_camera.worldOrientation
        boyut = 0.75 + 0.1 * (seviye - 1)
        etiket.worldScale = (boyut, boyut, boyut)

    for etiket in etiketler.values():
        etiket.endObject()

    halkalar = [
        nesne for nesne in list(scene.objects) if "menzil_yuva_no" in nesne
    ]
    if SECILI_YUVA not in DURUM["kuleler"]:
        for halka in halkalar:
            halka.endObject()
        return

    halka = halkalar.pop(0) if halkalar else _nesne_ekle("Menzil_Halkasi", None)
    for eski_halka in halkalar:
        eski_halka.endObject()
    yuva_no = SECILI_YUVA
    nokta = DURUM["seviye"]["yuvalar"][yuva_no - 1]
    istatistik = kurallar.kule_istatistikleri(DURUM, DURUM["kuleler"][yuva_no])
    halka["menzil_yuva_no"] = yuva_no
    halka.worldPosition = [
        nokta[0] * KOORDINAT_CARPANI,
        nokta[1] * KOORDINAT_CARPANI,
        -0.175,
    ]
    halka.worldOrientation = (0.0, 0.0, 0.0)
    cap = istatistik["menzil"] * 2.0
    halka.worldScale = (cap, cap, 1.0)


def _etkilesim_vurgusunu_guncelle(scene, simdi):
    global ETKILESIM_YUVASI, ETKILESIM_DOLU
    pozisyon = OYUNCU.worldPosition
    adaylar = []
    for yuva_no, nokta in enumerate(DURUM["seviye"]["yuvalar"], 1):
        dolu = yuva_no in DURUM["kuleler"]
        uzaklik = math.hypot(pozisyon[0] - nokta[0], pozisyon[1] - nokta[1])
        erisim = 1.8 if dolu else 1.55
        if uzaklik <= erisim:
            adaylar.append((uzaklik, yuva_no, dolu))

    halkalar = [
        nesne for nesne in list(scene.objects) if "etkilesim_yuva_no" in nesne
    ]
    if not adaylar:
        for halka in halkalar:
            halka.endObject()
        ETKILESIM_YUVASI = None
        ETKILESIM_DOLU = False
        return

    _, yuva_no, dolu = min(adaylar)
    halka = halkalar.pop(0) if halkalar else _nesne_ekle("Etkilesim_Halasi", None)
    for eski_halka in halkalar:
        eski_halka.endObject()
    nokta = DURUM["seviye"]["yuvalar"][yuva_no - 1]
    halka["etkilesim_yuva_no"] = yuva_no
    halka.worldPosition = (nokta[0], nokta[1], -0.105)
    halka.worldOrientation = (0.0, 0.0, 0.0)
    buyukluk = 1.0 + math.sin(simdi * 4.0) * 0.06
    halka.worldScale = (buyukluk, buyukluk, 1.0)
    ETKILESIM_YUVASI = yuva_no
    ETKILESIM_DOLU = dolu


def _buhar_efektini_guncelle(scene, simdi):
    hedef = DURUM["seviye"]["yol"][-1]
    for nesne in list(scene.objects):
        if "buhar_no" in nesne:
            sira = nesne["buhar_no"]
            faz = (simdi * 0.45 + sira / 3.0) % 1.0
            nesne.worldPosition = [
                hedef[0] + math.sin(faz * math.tau) * 0.12,
                hedef[1],
                1.35 + faz * 0.48,
            ]
            boyut = 0.55 + faz * 0.35
            nesne.worldScale = (boyut, boyut, boyut)
        elif "semaver_parilti" in nesne:
            boyut = 0.82 + math.sin(simdi * 2.4) * 0.08
            nesne.worldPosition = [hedef[0], hedef[1], 1.48]
            nesne.worldScale = (boyut, boyut, boyut)


def _kamera_konumunu_sifirla(kamera, oyuncu):
    konum = Vector(oyuncu.worldPosition)
    kamera.worldPosition = konum + Vector((0.0, -9.0, 8.5))
    bakis = Vector((konum.x, konum.y, konum.z + 0.8))
    kamera.worldOrientation = (
        (bakis - Vector(kamera.worldPosition))
        .to_track_quat("-Z", "Y")
        .to_matrix()
    )


def _kamera_takip_et(delta):
    if OYUNCU is None:
        return
    scene = bge.logic.getCurrentScene()
    kamera = scene.active_camera
    konum = Vector(OYUNCU.worldPosition)
    bakis_noktasi = konum
    patron = next(
        (dusman for dusman in DURUM["uzaylilar"] if dusman.get("boss", False)),
        None,
    )
    if patron is not None:
        patron_nesnesi = next(
            (
                nesne
                for nesne in scene.objects
                if nesne.get("uzayli_id") == patron["id"]
            ),
            None,
        )
        if patron_nesnesi is not None:
            bakis_noktasi = konum.lerp(Vector(patron_nesnesi.worldPosition), 0.42)
    hedef_konum = bakis_noktasi + Vector((0.0, -9.0, 8.5))
    yumusama = 1.0 - math.exp(-6.2 * delta)
    kamera_konumu = Vector(kamera.worldPosition).lerp(hedef_konum, yumusama)
    sarsinti_yasi = bge.logic.getRealTime() - _KAMERA_SARSINTI_BASLANGICI
    sarsinti_suresi = 1.35
    if 0.0 <= sarsinti_yasi < sarsinti_suresi:
        zarf = 1.0 - sarsinti_yasi / sarsinti_suresi
        kamera_konumu.x += (
            math.sin(sarsinti_yasi * 38.0)
            * _KAMERA_SARSINTI_GUCU
            * zarf
        )
        kamera_konumu.z += (
            math.sin(sarsinti_yasi * 51.0)
            * _KAMERA_SARSINTI_GUCU
            * 0.55
            * zarf
        )
    kamera.worldPosition = kamera_konumu
    bakis = Vector((bakis_noktasi.x, bakis_noktasi.y, konum.z + 0.8))
    hedef_yonelim = (bakis - Vector(kamera.worldPosition)).to_track_quat("-Z", "Y")
    mevcut_yonelim = kamera.worldOrientation.to_quaternion()
    kamera.worldOrientation = mevcut_yonelim.slerp(
        hedef_yonelim,
        yumusama,
    ).to_matrix()


def _kamera_sarsintisi_baslat(guc):
    global _KAMERA_SARSINTI_BASLANGICI, _KAMERA_SARSINTI_GUCU
    _KAMERA_SARSINTI_BASLANGICI = bge.logic.getRealTime()
    _KAMERA_SARSINTI_GUCU = guc


def _atis_efekti_baslat(scene, olay, onceki_dusmanlar):
    _, _, ayrintilar = olay
    yuva_metni, tip, hedef_metni = ayrintilar.split(",")
    yuva_no = int(yuva_metni)
    hedef_id = int(hedef_metni)
    kule_nesnesi = next(
        (
            nesne for nesne in scene.objects
            if nesne.get("kule_yuva_no") == yuva_no
        ),
        None,
    )
    yuva = DURUM["seviye"]["yuvalar"][yuva_no - 1]
    kaynak = (
        Vector(kule_nesnesi.worldPosition)
        if kule_nesnesi is not None
        else Vector((yuva[0], yuva[1], -0.08))
    )
    if kule_nesnesi is not None:
        kule_nesnesi["kule_atis_zamani"] = bge.logic.getRealTime()
    dusman_nesnesi = next(
        (
            nesne for nesne in scene.objects
            if nesne.get("uzayli_id") == hedef_id
        ),
        None,
    )
    hedef = (
        Vector(dusman_nesnesi.worldPosition)
        if dusman_nesnesi is not None
        else onceki_dusmanlar.get(hedef_id)
    )
    if hedef is None:
        raise RuntimeError("Atis efekti icin hedef uzayli konumu bulunamadi.")
    hedef_durum = next(
        (dusman for dusman in DURUM["uzaylilar"] if dusman["id"] == hedef_id),
        None,
    )

    model = {
        "simit": "Atis_Simit",
        "caydanlik": "Atis_Cay",
        "lokum": "Atis_Lokum",
    }[tip]
    efekt = _nesne_ekle(model, kaynak + Vector((0.0, 0.0, 1.12)))
    hedef += Vector((0.0, 0.0, 0.78))
    efekt["atis_efekti"] = True
    efekt["atis_baslangic"] = bge.logic.getRealTime()
    efekt["atis_hedef_x"] = hedef.x
    efekt["atis_hedef_y"] = hedef.y
    efekt["atis_hedef_z"] = hedef.z
    efekt["atis_patron"] = bool(
        (hedef_durum is not None and hedef_durum.get("boss", False))
        or (dusman_nesnesi is not None and dusman_nesnesi.get("boss_gorsel", False))
    )
    efekt["atis_hedef_id"] = hedef_id
    efekt["atis_kaynak_x"] = kaynak.x
    efekt["atis_kaynak_y"] = kaynak.y
    efekt["atis_kaynak_z"] = kaynak.z + 1.12


def _atis_efektlerini_guncelle(scene, simdi):
    for efekt in list(scene.objects):
        if "darbe_baslangic" in efekt:
            faz = (simdi - efekt["darbe_baslangic"]) / efekt.get("darbe_suresi", 0.32)
            if faz >= 1.0:
                efekt.endObject()
            else:
                boyut = efekt.get("darbe_baslangic_boyutu", 0.28) + max(0.0, faz) * efekt.get("darbe_boyut_artisi", 0.75)
                efekt.worldScale = (boyut, boyut, boyut)
            continue
        if "semaver_darbe_baslangic" in efekt:
            faz = (simdi - efekt["semaver_darbe_baslangic"]) / 0.58
            if faz >= 1.0:
                efekt.endObject()
            else:
                boyut = 0.35 + max(0.0, faz) * 1.1
                efekt.worldScale = (boyut, boyut, boyut)
            continue
        if "cay_sicrama" in efekt:
            faz = (simdi - efekt["cay_sicrama_baslangic"]) / 0.48
            if faz >= 1.0:
                efekt.endObject()
            else:
                boyut = 0.3 + max(0.0, faz) * 1.35
                efekt.worldScale = (boyut, boyut, boyut)
            continue
        if "atis_efekti" not in efekt:
            continue
        dusman_hedefi = next(
            (
                nesne for nesne in scene.objects
                if nesne.get("uzayli_id") == efekt.get("atis_hedef_id")
            ),
            None,
        )
        if dusman_hedefi is not None:
            efekt["atis_hedef_x"] = dusman_hedefi.worldPosition.x
            efekt["atis_hedef_y"] = dusman_hedefi.worldPosition.y
            efekt["atis_hedef_z"] = dusman_hedefi.worldPosition.z + 0.78
        sure = efekt.get("atis_sure", 0.24)
        faz = (simdi - efekt["atis_baslangic"]) / sure
        if faz >= 1.0:
            darbe = _nesne_ekle(
                "Boss_Darbe" if efekt.get("atis_patron", False) else "Dusman_Darbe",
                efekt.worldPosition,
            )
            darbe["darbe_baslangic"] = simdi
            darbe["darbe_suresi"] = 0.32 if efekt.get("atis_patron", False) else 0.24
            darbe["darbe_baslangic_boyutu"] = 0.35 if efekt.get("atis_patron", False) else 0.22
            darbe["darbe_boyut_artisi"] = 0.75 if efekt.get("atis_patron", False) else 0.48
            darbe.worldOrientation = scene.active_camera.worldOrientation
            darbe.worldScale = (darbe["darbe_baslangic_boyutu"],) * 3
            efekt.endObject()
            continue
        faz = max(0.0, faz)
        efekt.worldPosition = (
            efekt["atis_kaynak_x"]
            + (efekt["atis_hedef_x"] - efekt["atis_kaynak_x"]) * faz,
            efekt["atis_kaynak_y"]
            + (efekt["atis_hedef_y"] - efekt["atis_kaynak_y"]) * faz,
            efekt["atis_kaynak_z"]
            + (efekt["atis_hedef_z"] - efekt["atis_kaynak_z"]) * faz
                + math.sin(math.pi * faz) * efekt.get("atis_yukseklik", 0.38),
        )
        boyut = 0.75 + math.sin(math.pi * faz) * 0.35
        efekt.worldScale = (boyut, boyut, boyut)


def _semaver_darbe_geri_bildirimi(scene, sayi):
    hedef = DURUM["seviye"]["yol"][-1]
    efekt = _nesne_ekle(
        "Semaver_Darbe",
        [hedef[0] * KOORDINAT_CARPANI, hedef[1] * KOORDINAT_CARPANI, -0.06],
    )
    simdi = bge.logic.getRealTime()
    efekt["semaver_darbe_baslangic"] = simdi
    efekt.worldScale = (0.35, 0.35, 0.35)
    _kamera_sarsintisi_baslat(0.055)
    if DURUM["sonuc"] == "KAYBETTI":
        _mesaj_yaz("SEMAVER DUSTU! SON CANI DA ALINDI.")
    else:
        _mesaj_yaz("UZAYLI SEMAVERE ULASTI! CAN -%s" % sayi)
    _ses_cal("darbe")


def _oyuncu_tehdidini_guncelle(scene, dusman_nesneleri, simdi):
    global _SON_TEHDIT_UYARISI
    en_yakin = None
    oyuncu_konumu = Vector(OYUNCU.worldPosition)
    for dusman in DURUM["uzaylilar"]:
        nesne = dusman_nesneleri.get(dusman["id"])
        if (
            nesne is None
            or dusman["can"] <= 0
            or dusman.get("ulasti", False)
        ):
            continue
        uzaklik = (Vector(nesne.worldPosition) - oyuncu_konumu).length
        if en_yakin is None or uzaklik < en_yakin[0]:
            en_yakin = (uzaklik, nesne)
    halka = next(
        (nesne for nesne in list(scene.objects) if "oyuncu_tehdit" in nesne),
        None,
    )
    if en_yakin is None or en_yakin[0] > 1.65:
        if halka is not None:
            halka.endObject()
        return
    if halka is None:
        halka = _nesne_ekle("Tehdit_Halasi", None)
        halka["oyuncu_tehdit"] = True
    pozisyon = OYUNCU.worldPosition
    halka.worldPosition = (pozisyon.x, pozisyon.y, -0.12)
    halka.worldOrientation = (0.0, 0.0, 0.0)
    titresim = 1.0 + 0.12 * math.sin(simdi * 9.0)
    halka.worldScale = (titresim, titresim, 1.0)
    if simdi - _SON_TEHDIT_UYARISI >= 2.6:
        _SON_TEHDIT_UYARISI = simdi
        _mesaj_yaz("DIKKAT! UZAYLI YAKIN - SPACE: SICAK CAY")
        _ses_cal("tehdit")


def _boss_can_cubugunu_ekrana_sigdir(scene, konum, genislik):
    kamera = scene.active_camera
    kamera_yonelimi = kamera.worldOrientation.to_quaternion()
    kamera_konumu = Vector(kamera.worldPosition)
    lokal = kamera_yonelimi.inverted() @ (Vector(konum) - kamera_konumu)
    uzaklik = max(0.1, -lokal.z)
    kamera_verisi = kamera.blenderObject.data
    lens = float(kamera_verisi.lens)
    sensor_genisligi = float(kamera_verisi.sensor_width)
    pencere_genisligi = bge.render.getWindowWidth()
    pencere_yuksekligi = bge.render.getWindowHeight()
    if lens <= 0.0 or sensor_genisligi <= 0.0:
        raise RuntimeError("Boss can cubugu icin kamera optigi gecersiz.")

    en_orani = (
        pencere_genisligi / float(pencere_yuksekligi)
        if pencere_genisligi > 0 and pencere_yuksekligi > 0
        else OYUN_EN_BOY_ORANI
    )
    yari_genislik = uzaklik * sensor_genisligi / (2.0 * lens)
    yari_yukseklik = yari_genislik / en_orani
    x_sinir = max(0.0, yari_genislik - genislik * 0.5 - 0.22)
    y_sinir = max(0.0, yari_yukseklik - 0.22)
    lokal.x = max(-x_sinir, min(x_sinir, lokal.x))
    lokal.y = max(-y_sinir, min(y_sinir, lokal.y + 0.12))
    return kamera_konumu + kamera_yonelimi @ lokal


def _dusman_can_cubuklarini_guncelle(scene, dusman_nesneleri):
    mevcut = {}
    for nesne in list(scene.objects):
        if "can_cubugu_id" in nesne:
            anahtar = (nesne["can_cubugu_id"], nesne["can_cubugu_tur"])
            mevcut[anahtar] = nesne

    etkin_anahtarlar = set()
    kamera = scene.active_camera
    saga = kamera.worldOrientation @ Vector((1.0, 0.0, 0.0))
    yukseklikler = {"yesil": 1.72, "ufo": 0.86, "robot": 1.55, "boss": 3.75}
    for dusman in DURUM["uzaylilar"]:
        nesne = dusman_nesneleri.get(dusman["id"])
        if nesne is None:
            continue
        oran = max(
            0.0,
            min(
                1.0,
                dusman["can"] / float(
                    DURUM["ayarlar"]["dusmanlar"][dusman["tip"]]["can"]
                ),
            ),
        )
        taban = Vector(nesne.worldPosition)
        taban.z += yukseklikler.get(dusman["tip"], 1.55)
        arka_anahtar = (dusman["id"], "arka")
        dolgu_anahtar = (dusman["id"], "dolgu")
        etkin_anahtarlar.update((arka_anahtar, dolgu_anahtar))
        patron = dusman.get("boss", False)
        arka_model = "CanBar_Boss_Arka" if patron else "CanBar_Arka"
        dolgu_model = "CanBar_Boss_Dolgu" if patron else "CanBar_Dolgu"
        genislik = 1.65 if patron else 0.82
        if patron:
            taban = _boss_can_cubugunu_ekrana_sigdir(scene, taban, genislik)

        arka = mevcut.pop(arka_anahtar, None)
        if arka is None:
            arka = _nesne_ekle(arka_model, taban)
            arka["can_cubugu_id"] = dusman["id"]
            arka["can_cubugu_tur"] = "arka"
        arka.worldPosition = taban
        arka.worldOrientation = kamera.worldOrientation

        dolgu = mevcut.pop(dolgu_anahtar, None)
        if dolgu is None:
            dolgu = _nesne_ekle(dolgu_model, taban)
            dolgu["can_cubugu_id"] = dusman["id"]
            dolgu["can_cubugu_tur"] = "dolgu"
        dolgu.worldPosition = taban - saga * (genislik * 0.5 * (1.0 - oran))
        dolgu.worldOrientation = kamera.worldOrientation
        dolgu.worldScale = (max(0.02, oran), 1.0, 1.0)

    for anahtar, nesne in mevcut.items():
        if anahtar not in etkin_anahtarlar:
            nesne.endObject()


def _dalga_bilgisi(durum):
    aktif_dalgalar = [
        dalga for dalga in durum["dalgalar"] if dalga["adet"] > 0
    ]
    baslayanlar = [
        (sira, dalga)
        for sira, dalga in enumerate(aktif_dalgalar, 1)
        if dalga["tick"] <= durum["tick"]
    ]
    return baslayanlar[-1] if baslayanlar else (0, None)


def _dusman_etiketi(tip):
    return {
        "yesil": "YESIL UZAYLI",
        "ufo": "UFO FILOSU",
        "robot": "UZAYLI ROBOT",
        "boss": "PATRON UZAYLI",
    }.get(tip, tip.upper())

def _rekor_kaydet():
    yol = os.path.join(PROJE_KLASORU, "rekor_tablosu.json")

    oldurulen = DURUM.get("oldurulen", {})
    toplam_oldurme = sum(oldurulen.values())

    altin = int(DURUM.get("para", 0))
    sonuc = DURUM.get("sonuc")

    bonus = 500 if sonuc == "KAZANDI" else 0
    skor = altin + toplam_oldurme * 10 + bonus

    try:
        with open(yol, "r", encoding="utf-8") as dosya:
            veri = json.load(dosya)
    except (FileNotFoundError, json.JSONDecodeError):
        veri = {"rekorlar": []}

    veri.setdefault("rekorlar", [])

    veri["rekorlar"].append({
        "oyuncu": "Oyuncu",
        "skor": skor,
        "altin": altin,
        "oldurulen": toplam_oldurme,
        "sonuc": sonuc
    })

    veri["rekorlar"] = sorted(
        veri["rekorlar"],
        key=lambda x: x["skor"],
        reverse=True
    )[:5]

    with open(yol, "w", encoding="utf-8") as dosya:
        json.dump(veri, dosya, ensure_ascii=False, indent=4)

def baslat():
    global DURUM, HAMLELER, SON_TICK_ZAMANI, KOORDINAT_CARPANI
    global SECILI_YUVA, SON_MESAJ, SON_MESAJ_SONU, _HUD_SON_METNI
    global _HUD_SON_ALT_METNI, _HUD_SON_KISAYOL2, _SON_DALGA_NO
    global _HUD_SON_OLAY_METNI, _SON_TEHDIT_UYARISI
    global OYUN_MODU, OYUNCU, _OYUNCU_SON_ZAMANI, _OYUNCU_HIZ_VEKTORU
    global ENGELLER, _SON_SICAK_CAY, _OYUNCU_SON_ADIMI
    global ETKILESIM_YUVASI, ETKILESIM_DOLU, _SES_BOSS_GERILIMI
    global _GARSON_YONU, _GARSON_SERVIS_BASLANGICI, _GARSON_SERVIS_TURU
    global _TEPSI_URUNU, _TEPSI_URUNU_SONU, _TEPSI_TABLASI
    global _TEPSI_URUN_NESNELERI, _GARSON_BACAKLARI
    global _GARSON_SAG_KOL, _GARSON_GOLGE
    global _SES_VARYASYON_SIRALARI

    scene = bge.logic.getCurrentScene()
    for nesne in list(scene.objects):
        if "oyun_objesi" in nesne:
            nesne.endObject()

    seviye = kurallar.seviye_oku(os.path.join(VERI_KLASORU, "seviye.json"))
    ayarlar = kurallar.ayarlari_oku(os.path.join(VERI_KLASORU, "ayarlar.json"))
    ayarlar["dusmanlar"]["boss"] = {
        "can": 220,
        "hiz": 0.62,
        "zirh": 4,
        "odul": 120,
    }
    dalgalar, _ = kurallar.dalgalari_oku(
        os.path.join(VERI_KLASORU, "dalgalar.json"),
        ayarlar,
    )
    HAMLELER, _ = kurallar.hamleleri_oku(
        os.path.join(VERI_KLASORU, "hamleler.txt"),
        seviye,
        ayarlar,
    )
    DURUM = kurallar.yeni_oyun(seviye, ayarlar, dalgalar)
    aktif_dalgalar = [dalga for dalga in dalgalar if dalga["adet"] > 0]
    if aktif_dalgalar:
        ucuncu_dalga = aktif_dalgalar[min(2, len(aktif_dalgalar) - 1)]
        DURUM["boss_after_tick"] = (
            ucuncu_dalga["tick"]
            + (ucuncu_dalga["adet"] - 1) * ucuncu_dalga["aralik"]
        )
    SON_TICK_ZAMANI = bge.logic.getRealTime() - SIM_ADIMI
    KOORDINAT_CARPANI = 1.0
    SECILI_YUVA = None
    ETKILESIM_YUVASI = None
    ETKILESIM_DOLU = False
    SON_MESAJ = ""
    SON_MESAJ_SONU = 0.0
    _HUD_SON_METNI = None
    _HUD_SON_ALT_METNI = None
    _HUD_SON_KISAYOL2 = None
    _HUD_SON_OLAY_METNI = None
    _SON_DALGA_NO = 0
    _OYUNCU_HIZ_VEKTORU = [0.0, 0.0]
    _OYUNCU_SON_ADIMI = -1000.0
    _SON_SICAK_CAY = -1000.0
    _SON_TEHDIT_UYARISI = -1000.0
    _GARSON_YONU = 0.0
    _GARSON_SERVIS_BASLANGICI = -1000.0
    _GARSON_SERVIS_TURU = None
    _TEPSI_URUNU = "simit"
    _TEPSI_URUNU_SONU = 0.0
    _TEPSI_TABLASI = None
    _TEPSI_URUN_NESNELERI = {}
    _GARSON_BACAKLARI = {}
    _GARSON_SAG_KOL = None
    _GARSON_GOLGE = None
    _SES_VARYASYON_SIRALARI = {}
    _SES_BOSS_GERILIMI = False
    _ses_ortamini_guncelle()
    ENGELLER = []
    OYUN_MODU = "OYUN"
    bge.logic.secili_kule = "simit"
    if _SES_CIHAZI is None:
        _sesleri_yukle()

    kamera = scene.objects.get("Camera")
    if kamera is None:
        raise RuntimeError("Sahnede Camera nesnesi bulunamadi.")
    scene.active_camera = kamera

    _nesne_ekle("Yol", [0.0, 0.0, 0.0])
    for no, yuva in enumerate(seviye["yuvalar"], 1):
        nesne = _nesne_ekle("Yuva", [yuva[0] * KOORDINAT_CARPANI, yuva[1] * KOORDINAT_CARPANI, -0.12])
        if nesne is not None:
            nesne["yuva_no"] = no
    hedef = seviye["yol"][-1]
    _nesne_ekle("Semaver", [hedef[0] * KOORDINAT_CARPANI, hedef[1] * KOORDINAT_CARPANI, -0.09])
    for sira in range(3):
        buhar = _nesne_ekle(
            "Semaver_Buhar",
            [hedef[0], hedef[1], 1.35 + sira * 0.18],
        )
        buhar["buhar_no"] = sira
    parilti = _nesne_ekle("Semaver_Parilti", [hedef[0], hedef[1], 1.48])
    parilti["semaver_parilti"] = True
    _cevre_olustur(seviye)
    baslangic = _nesne_ekle("Bekci", [2.0, 4.5, 0.68])
    baslangic["bekci"] = True
    OYUNCU = baslangic
    _tepsi_nesnelerini_olustur()
    _OYUNCU_SON_ZAMANI = bge.logic.getRealTime()
    _kamera_konumunu_sifirla(kamera, OYUNCU)


def tick():
    global SON_TICK_ZAMANI, _HUD_SON_METNI, _HUD_SON_ALT_METNI
    global _HUD_SON_KISAYOL2, _HUD_SON_OLAY_METNI, _SON_DALGA_NO, _SES_BOSS_GERILIMI
    simdi = bge.logic.getRealTime()
    scene = bge.logic.getCurrentScene()
    if simdi - SON_TICK_ZAMANI >= SIM_ADIMI:
        SON_TICK_ZAMANI = simdi
        onceki_dusmanlar = {
            nesne["uzayli_id"]: Vector(nesne.worldPosition)
            for nesne in list(scene.objects)
            if "uzayli_id" in nesne
        }
        olaylar = kurallar.tick_ilerlet(DURUM, HAMLELER)
        semavere_ulasanlar = sum(olay[1] == "ULASTI" for olay in olaylar)
        for olay in olaylar:
            if olay[1] == "KURULDU":
                _, tip = olay[2].split(",")
                _ses_cal("kur_" + tip)
            elif olay[1] == "ATES":
                _, tip, _ = olay[2].split(",")
                _ses_cal(tip + "_atis")
                _atis_efekti_baslat(scene, olay, onceki_dusmanlar)
            elif olay[1] == "PATRON":
                _mesaj_yaz("PATRON SAHNEDE!")
                _kamera_sarsintisi_baslat(0.12)
            elif olay[1] == "PATRON_UYARI":
                _mesaj_yaz("DALGA 3/3 TAMAMLANDI - PATRON GELIYOR!")
                _kamera_sarsintisi_baslat(0.2)
                _SES_BOSS_GERILIMI = True
                _ses_ortamini_guncelle()
                _ses_cal("boss")
            elif olay[1] == "OLDU" and olay[2].split(",")[1] == "boss":
                _SES_BOSS_GERILIMI = False
                _ses_ortamini_guncelle()
                _mesaj_yaz("PATRON YENILDI!")
        if any(olay[1] == "PATRON" for olay in olaylar):
            _ses_cal("dalga")
        if any(olay[1] == "SERVIS" for olay in olaylar):
            _ses_cal("servis")
        if any(olay[1] == "KAZANDI" for olay in olaylar):
            _ses_cal("zafer")
        if any(olay[1] in ("KAYBETTI", "SURE_DOLDU") for olay in olaylar):
            _ses_cal("yenilgi")
        dalga_no, dalga = _dalga_bilgisi(DURUM)
        if dalga_no > _SON_DALGA_NO:
            _SON_DALGA_NO = dalga_no
            _mesaj_yaz("DALGA %s: %s" % (dalga_no, _dusman_etiketi(dalga["tip"])))
            _ses_cal("dalga")
        if semavere_ulasanlar:
            _semaver_darbe_geri_bildirimi(scene, semavere_ulasanlar)
    _buhar_efektini_guncelle(scene, simdi)
    _atis_efektlerini_guncelle(scene, simdi)

    animasyon = min(1.0, max(0.0, (simdi - SON_TICK_ZAMANI) / SIM_ADIMI))
    var_olan_uzaylilar = {
        nesne["uzayli_id"]: nesne
        for nesne in list(scene.objects)
        if "uzayli_id" in nesne
    }
    dusman_nesneleri = {}
    for uzayli in DURUM["uzaylilar"]:
        yol = DURUM["seviye"]["yol"]
        nesne = var_olan_uzaylilar.pop(uzayli["id"], None)
        if nesne is None:
            model = "Uzayli_boss" if uzayli.get("boss", False) else "Uzayli_" + uzayli["tip"]
            nesne = _nesne_ekle(model, None)
            if nesne is not None:
                nesne["uzayli_id"] = uzayli["id"]
        if nesne is None:
            continue
        boss = uzayli.get("boss", False)
        if boss and "boss_giris_zamani" not in nesne:
            nesne["boss_giris_zamani"] = simdi
            nesne["boss_gorsel"] = True
        if boss:
            giris_fazi = min(
                1.0,
                max(0.0, (simdi - nesne["boss_giris_zamani"]) / 1.35),
            )
            giris_yumusamasi = 1.0 - (1.0 - giris_fazi) ** 2
            boyut = 1.35 * (0.72 + 0.28 * giris_yumusamasi)
            nesne.worldScale = (boyut, boyut, boyut)
        hiz = uzayli["hiz"] * (0.5 if uzayli["yavaslama"] > 0 else 1.0)
        ilerleme = uzayli["ilerleme"] + hiz * animasyon
        x, y = kurallar.konum_hesapla(yol, ilerleme)
        bob = math.sin(simdi * 6.0 + uzayli["id"]) * 0.035
        yukseklik = {"yesil": 0.24, "ufo": 0.38, "robot": -0.08, "boss": 0.45}.get(
            uzayli["tip"],
            0.24,
        )
        nesne.worldPosition = [
            x * KOORDINAT_CARPANI,
            y * KOORDINAT_CARPANI,
            yukseklik + bob + (
                (1.0 - giris_yumusamasi) * 0.55 if boss else 0.0
            ),
        ]
        dusman_nesneleri[uzayli["id"]] = nesne

    for nesne in var_olan_uzaylilar.values():
        nesne.endObject()
    _dusman_can_cubuklarini_guncelle(scene, dusman_nesneleri)
    _oyuncu_tehdidini_guncelle(scene, dusman_nesneleri, simdi)

    var_olan_kuleler = {}
    for nesne in list(scene.objects):
        if "kule_yuva_no" in nesne:
            var_olan_kuleler[nesne["kule_yuva_no"]] = nesne

    kule_nesneleri = {}
    for yuva_no, kule in DURUM["kuleler"].items():
        nokta = DURUM["seviye"]["yuvalar"][yuva_no - 1]
        konum = [nokta[0] * KOORDINAT_CARPANI,
                  nokta[1] * KOORDINAT_CARPANI,
                  -0.08]
        nesne = var_olan_kuleler.pop(yuva_no, None)
        if nesne is None:
            nesne = _nesne_ekle("Kule_" + kule["tip"], konum)
            if nesne is not None:
                nesne["kule_yuva_no"] = yuva_no
                nesne["kule_gorsel_seviyesi"] = 0
        elif nesne is not None:
            nesne.worldPosition = konum
        if nesne is not None:
            seviye = kule.get("seviye", 1)
            temel_boyut = 1.0 + 0.18 * (seviye - 1)
            atis_yasi = simdi - nesne.get("kule_atis_zamani", -1000.0)
            atis_parlamasi = (
                0.16 * max(0.0, 1.0 - atis_yasi / 0.18)
                if 0.0 <= atis_yasi < 0.18
                else 0.0
            )
            boyut = temel_boyut * (1.0 + atis_parlamasi)
            nesne.worldScale = (boyut, boyut, boyut)
            nesne["kule_gorsel_seviyesi"] = seviye
            kule_nesneleri[yuva_no] = nesne

    for nesne in var_olan_kuleler.values():
        nesne.endObject()

    _kule_gorsellerini_guncelle(scene, kule_nesneleri)
    _etkilesim_vurgusunu_guncelle(scene, simdi)

    hud = scene.objects.get("HUD")
    hud_alt = scene.objects.get("HUD_DURUM")
    if hud is None or hud_alt is None:
        raise RuntimeError("Sahnede HUD bilgi cubugu bulunamadi.")
    dalga_no, dalga = _dalga_bilgisi(DURUM)
    boss_sahnede = any(dusman.get("boss", False) for dusman in DURUM["uzaylilar"])
    if boss_sahnede:
        dalga_etiketi = "PATRON"
    elif dalga is None:
        dalga_etiketi = "HAZIR"
    else:
        etkin_dalga_sayisi = sum(
            dalga_kaydi["adet"] > 0 for dalga_kaydi in DURUM["dalgalar"]
        )
        dalga_etiketi = "%s/%s %s" % (
            dalga_no,
            etkin_dalga_sayisi,
            _dusman_etiketi(dalga["tip"]),
        )
    hud_metni = "ALTIN %s  |  CAN %s  |  DALGA %s" % (
        DURUM["para"],
        DURUM["cay"],
        dalga_etiketi,
    )
    if ETKILESIM_YUVASI is not None and ETKILESIM_DOLU:
        kule = DURUM["kuleler"][ETKILESIM_YUVASI]
        istatistik = kurallar.kule_istatistikleri(DURUM, kule)
        hud_alt_metni = "%s Lv.%s  MENZIL %.1f  U: GELISTIR  |  E: SAT" % (
            kule["tip"].upper(),
            kule.get("seviye", 1),
            istatistik["menzil"],
        )
    elif ETKILESIM_YUVASI is not None:
        hud_alt_metni = "YAKIN YUVA  |  1: SIMIT  2: CAYDANLIK  3: LOKUM"
    elif SECILI_YUVA is not None and SECILI_YUVA in DURUM["kuleler"]:
        kule = DURUM["kuleler"][SECILI_YUVA]
        kule_seviyesi = kule.get("seviye", 1)
        istatistik = kurallar.kule_istatistikleri(DURUM, kule)
        temel_maliyet = DURUM["ayarlar"]["kuleler"][kule["tip"]]["maliyet"]
        if kule_seviyesi < 3:
            yukseltme_bedeli = math.ceil(temel_maliyet * 0.5 * kule_seviyesi)
            hud_alt_metni = "%s Lv.%s  MENZIL %.1f  U: %s" % (
                kule["tip"].upper(),
                kule_seviyesi,
                istatistik["menzil"],
                yukseltme_bedeli,
            )
        else:
            hud_alt_metni = "%s Lv.MAX  MENZIL %.1f" % (
                kule["tip"].upper(),
                istatistik["menzil"],
            )
    else:
        hud_alt_metni = "WASD ile gez  |  Yuvaya yaklas, 1/2/3 ile kule kur"

    if hud_metni != _HUD_SON_METNI:
        hud.blenderObject.data.body = hud_metni
        _HUD_SON_METNI = hud_metni
    if hud_alt_metni != _HUD_SON_ALT_METNI:
        hud_alt.blenderObject.data.body = hud_alt_metni
        _HUD_SON_ALT_METNI = hud_alt_metni
    hud_kisayol2 = scene.objects.get("HUD_KISAYOL2")
    hud_olay = scene.objects.get("HUD_OLAY")
    hud_olay_panel = scene.objects.get("HUD_OLAY_PANEL")
    if hud_kisayol2 is None or hud_olay is None or hud_olay_panel is None:
        raise RuntimeError("HUD kisayol veya olay bildirimi nesnesi bulunamadi.")
    cay_kalani = max(
        0.0,
        SICAK_CAY_COOLDOWN - (simdi - _SON_SICAK_CAY),
    )
    cay_durumu = "HAZIR" if cay_kalani <= 0.0 else "%d SN" % math.ceil(cay_kalani)
    kisayol2_metni = "E: SAT  |  SPACE: CAY %s  |  R: REHBER  |  M: SES %s" % (
        cay_durumu,
        "KAPALI" if _SES_KAPALI else "ACIK",
    )
    if kisayol2_metni != _HUD_SON_KISAYOL2:
        hud_kisayol2.blenderObject.data.body = kisayol2_metni
        _HUD_SON_KISAYOL2 = kisayol2_metni
    olay_aktif = bool(SON_MESAJ and simdi < SON_MESAJ_SONU)
    hud_olay.visible = olay_aktif
    hud_olay_panel.visible = olay_aktif
    if olay_aktif and SON_MESAJ != _HUD_SON_OLAY_METNI:
        hud_olay.blenderObject.data.body = SON_MESAJ.upper()
        _HUD_SON_OLAY_METNI = SON_MESAJ


def _arayuz_goster(mod):
    scene = bge.logic.getCurrentScene()
    bge.logic.mouse.visible = True
    menuyu_goster = mod == "MENU"
    sonucu_goster = mod == "SONUC"
    for ad in ("MENU_PANEL", "MENU_BASLIK", "MENU_ALT", "MENU_OYNAT", "MENU_OYNAT_YAZI"):
        nesne = scene.objects.get(ad)
        if nesne is None:
            raise RuntimeError("Baslangic menusu nesnesi bulunamadi: " + ad)
        nesne.visible = menuyu_goster
    for ad in ("SONUC_PANEL", "SONUC_BASLIK", "SONUC_ALT", "SONUC_TEKRAR", "SONUC_TEKRAR_YAZI"):
        nesne = scene.objects.get(ad)
        if nesne is None:
            raise RuntimeError("Tekrar oynama menusu nesnesi bulunamadi: " + ad)
        nesne.visible = sonucu_goster
    for ad in (
        "HUD",
        "HUD_DURUM",
        "HUD_KISAYOL",
        "HUD_KISAYOL2",
        "HUD_PANEL",
        "HUD_SERIT",
        "HUD_OLAY",
        "HUD_OLAY_PANEL",
    ):
        nesne = scene.objects.get(ad)
        if nesne is None:
            raise RuntimeError("Sahnede HUD nesnesi bulunamadi: " + ad)
        nesne.visible = mod == "OYUN"
    for ad in ("REHBER_PANEL", "REHBER_BASLIK", "REHBER_METIN", "REHBER_ALT"):
        nesne = scene.objects.get(ad)
        if nesne is None:
            raise RuntimeError("Oyun rehberi nesnesi bulunamadi: " + ad)
        nesne.visible = mod == "REHBER"
    if sonucu_goster:
        kazanma = DURUM["sonuc"] == "KAZANDI"
        baslik = scene.objects.get("SONUC_BASLIK")
        alt_yazi = scene.objects.get("SONUC_ALT")
        sonuc = DURUM["sonuc"]
        baslik.blenderObject.data.body = {
            "KAZANDI": "BAHCEYI KURTARDIN!",
            "KAYBETTI": "SEMAVER DUSTU!",
            "SURE_DOLDU": "SURE DOLDU!",
        }.get(sonuc, "OYUN TAMAMLANDI!")
        alt_yazi.blenderObject.data.body = (
            "Caylar yeniden demlensin mi?"
            if kazanma
            else "R: Yeniden baslat  |  Savunmayi tekrar kur."
        )


def _menu_tusu_kontrol(mode):
    keyboard = bge.logic.keyboard
    tiklandi = (
        bge.logic.mouse.events[bge.events.LEFTMOUSE]
        == bge.logic.KX_INPUT_JUST_ACTIVATED
    )
    x, y = bge.logic.mouse.position
    dikey_bolge = 0.28 <= y <= 0.48 or 0.52 <= y <= 0.72
    butona_basildi = tiklandi and 0.28 <= x <= 0.72 and dikey_bolge
    r_ile_tekrar = (
        mode == "SONUC"
        and keyboard.events[bge.events.RKEY] == bge.logic.KX_INPUT_JUST_ACTIVATED
    )
    if not butona_basildi and not r_ile_tekrar:
        return
    baslat()
    _mesaj_yaz("Yeni servis basladi.")
    _arayuz_goster("OYUN")
    _ses_cal("servis")


def _oyuncu_hareket_et():
    global _OYUNCU_SON_ZAMANI, _OYUNCU_HIZ_VEKTORU, _OYUNCU_SON_ADIMI
    global _GARSON_YONU, _GARSON_SERVIS_TURU, _SES_ADIM_SAYACI
    if OYUNCU is None:
        raise RuntimeError("Bekci karakteri sahneye yerlestirilmedi.")
    keyboard = bge.logic.keyboard

    def basili(tus):
        return keyboard.events[tus] in (
            bge.logic.KX_INPUT_ACTIVE,
            bge.logic.KX_INPUT_JUST_ACTIVATED,
        )

    dx = int(basili(bge.events.DKEY)) - int(basili(bge.events.AKEY))
    dy = int(basili(bge.events.WKEY)) - int(basili(bge.events.SKEY))
    simdi = bge.logic.getRealTime()
    delta = min(0.1, max(0.0, simdi - _OYUNCU_SON_ZAMANI))
    _OYUNCU_SON_ZAMANI = simdi
    uzunluk = math.hypot(dx, dy)
    if uzunluk:
        dx /= uzunluk
        dy /= uzunluk
    hedef_hiz = (dx * 3.6, dy * 3.6)
    ivme = 13.0 if uzunluk else 20.0
    yumusama = 1.0 - math.exp(-ivme * delta)
    _OYUNCU_HIZ_VEKTORU[0] += (
        hedef_hiz[0] - _OYUNCU_HIZ_VEKTORU[0]
    ) * yumusama
    _OYUNCU_HIZ_VEKTORU[1] += (
        hedef_hiz[1] - _OYUNCU_HIZ_VEKTORU[1]
    ) * yumusama
    if not uzunluk and math.hypot(*_OYUNCU_HIZ_VEKTORU) < 0.025:
        _OYUNCU_HIZ_VEKTORU = [0.0, 0.0]

    seviye = DURUM["seviye"]
    noktalar = seviye["yol"] + seviye["yuvalar"]
    min_x = min(nokta[0] for nokta in noktalar) - 1.0
    max_x = max(nokta[0] for nokta in noktalar) + 1.0
    min_y = min(nokta[1] for nokta in noktalar) - 1.0
    max_y = max(nokta[1] for nokta in noktalar) + 1.0
    pozisyon = OYUNCU.worldPosition
    onceki_x, onceki_y = pozisyon[0], pozisyon[1]
    hedef_x = onceki_x + _OYUNCU_HIZ_VEKTORU[0] * delta
    hedef_y = onceki_y + _OYUNCU_HIZ_VEKTORU[1] * delta
    x = min(max(hedef_x, min_x), max_x)
    if x != hedef_x or _engelle_carpisiyor_mu(x, onceki_y):
        x = onceki_x
        _OYUNCU_HIZ_VEKTORU[0] = 0.0
    y = min(max(hedef_y, min_y), max_y)
    if y != hedef_y or _engelle_carpisiyor_mu(x, y):
        y = onceki_y
        _OYUNCU_HIZ_VEKTORU[1] = 0.0
    OYUNCU.worldPosition = (x, y, 0.68)
    hiz = math.hypot(*_OYUNCU_HIZ_VEKTORU)
    if hiz > 0.08:
        hedef_yon = math.atan2(
            _OYUNCU_HIZ_VEKTORU[0],
            -_OYUNCU_HIZ_VEKTORU[1],
        )
        yon_farki = (hedef_yon - _GARSON_YONU + math.pi) % (2.0 * math.pi) - math.pi
        yon_yumusamasi = 1.0 - math.exp(-12.0 * delta)
        _GARSON_YONU += yon_farki * yon_yumusamasi
    if hiz > 0.75 and simdi - _OYUNCU_SON_ADIMI >= max(0.3, 0.54 - hiz * 0.05):
        pitchler = (0.94, 1.04, 0.98, 1.07)
        ses_seviyeleri = (0.88, 1.0, 0.92, 0.96)
        sira = _SES_ADIM_SAYACI % len(pitchler)
        _ses_cal(
            "adim",
            pitch=pitchler[sira],
            volume_scale=ses_seviyeleri[sira],
        )
        _SES_ADIM_SAYACI += 1
        _OYUNCU_SON_ADIMI = simdi
    yurume_orani = min(1.0, hiz / 3.6)
    adim_fazi = simdi * 12.0
    servis_fazi = 0.0
    if _GARSON_SERVIS_TURU is not None:
        servis_suresi = (simdi - _GARSON_SERVIS_BASLANGICI) / 0.72
        if servis_suresi >= 1.0:
            _GARSON_SERVIS_TURU = None
        else:
            servis_fazi = math.sin(math.pi * max(0.0, servis_suresi))
    idle_sway = 1.0 - yurume_orani
    ziplama = (
        abs(math.sin(adim_fazi)) * 0.045 * yurume_orani
        + math.sin(simdi * 2.2) * 0.012 * idle_sway
    )
    yalpa = (
        math.sin(adim_fazi) * 0.035 * yurume_orani
        + math.sin(simdi * 1.7) * 0.018 * idle_sway
    )
    one_yatma = -0.045 * yurume_orani - 0.03 * servis_fazi
    OYUNCU.worldPosition = (x, y, 0.68 + ziplama)
    OYUNCU.worldOrientation = (yalpa, one_yatma, _GARSON_YONU)
    _tepsi_gorselini_guncelle(simdi)
    _kamera_takip_et(delta)


def _sicak_cay_at():
    global _SON_SICAK_CAY
    simdi = bge.logic.getRealTime()
    kalan = SICAK_CAY_COOLDOWN - (simdi - _SON_SICAK_CAY)
    if kalan > 0.0:
        _mesaj_yaz("Sicak cay %.1f sn sonra hazir." % kalan)
        _varyan_ses_cal("tepsi_bos", temel_seviye=0.72)
        return

    oyuncu_konumu = Vector(OYUNCU.worldPosition)
    dusmanlar = []
    for dusman in DURUM["uzaylilar"]:
        if dusman["can"] <= 0 or dusman.get("ulasti", False):
            continue
        x, y = kurallar.konum_hesapla(
            DURUM["seviye"]["yol"],
            dusman["ilerleme"],
        )
        uzaklik = math.hypot(x - oyuncu_konumu.x, y - oyuncu_konumu.y)
        if uzaklik <= SICAK_CAY_MENZILI:
            dusmanlar.append((uzaklik, dusman, Vector((x, y, 0.0))))
    if not dusmanlar:
        _mesaj_yaz("Sicak cay icin yakinda uzayli yok.")
        _varyan_ses_cal("tepsi_bos")
        return

    _, _, hedef_konumu = min(dusmanlar, key=lambda kayit: kayit[0])
    yavaslatilan = 0
    for _, dusman, konum in dusmanlar:
        if (konum - hedef_konumu).length > 2.7:
            continue
        sure = SICAK_CAY_YAVASLATMA // (2 if dusman.get("boss", False) else 1)
        dusman["yavaslama"] = max(dusman.get("yavaslama", 0), sure)
        yavaslatilan += 1

    el_konumu = _yerel_noktayi_dunya_yonune_cevir(
        oyuncu_konumu,
        (0.43, -0.12, 0.34),
        _GARSON_YONU,
    )
    hedef_gorsel_konumu = hedef_konumu + Vector((0.0, 0.0, 0.78))
    efekt = _nesne_ekle("Yetenek_Cay", el_konumu)
    efekt["atis_efekti"] = True
    efekt["atis_baslangic"] = simdi
    efekt["atis_sure"] = 0.34
    efekt["atis_yukseklik"] = 0.5
    efekt["atis_kaynak_x"] = el_konumu.x
    efekt["atis_kaynak_y"] = el_konumu.y
    efekt["atis_kaynak_z"] = el_konumu.z
    efekt["atis_hedef_x"] = hedef_gorsel_konumu.x
    efekt["atis_hedef_y"] = hedef_gorsel_konumu.y
    efekt["atis_hedef_z"] = hedef_gorsel_konumu.z
    sicrama = _nesne_ekle("Cay_Sicrama", [hedef_konumu.x, hedef_konumu.y, 0.03])
    sicrama["cay_sicrama"] = True
    sicrama["cay_sicrama_baslangic"] = simdi
    _SON_SICAK_CAY = simdi
    _garson_servis_hareketini_baslat("cay")
    _mesaj_yaz("Sicak cay %s uzayliyi yavaslatti." % yavaslatilan)
    _varyan_ses_cal("sicak_cay")


def _kule_kur(yuva_no, tip):
    global SECILI_YUVA
    sonuc = kurallar.kule_kur(DURUM, yuva_no, tip)
    if sonuc == "KURULDU":
        SECILI_YUVA = yuva_no
        _mesaj_yaz("%s Lv.1 kuruldu. U ile gelistir." % tip.upper())
        _ses_cal("kur_" + tip)
        return True
    _mesaj_yaz("Kule kurulamadi: %s" % sonuc.replace("_", " ").lower())
    return False


def _yakina_kule_kur(tip):
    if OYUNCU is None:
        return False
    pozisyon = OYUNCU.worldPosition
    bos_yuvalar = []
    for yuva_no, nokta in enumerate(DURUM["seviye"]["yuvalar"], 1):
        if yuva_no in DURUM["kuleler"]:
            continue
        uzaklik = math.hypot(pozisyon[0] - nokta[0], pozisyon[1] - nokta[1])
        if uzaklik <= 1.55:
            bos_yuvalar.append((uzaklik, yuva_no))
    if not bos_yuvalar:
        return False
    _, yuva_no = min(bos_yuvalar)
    _kule_kur(yuva_no, tip)
    return True


def _yakindaki_kule():
    if OYUNCU is None:
        return None
    pozisyon = OYUNCU.worldPosition
    yakindakiler = []
    for yuva_no in DURUM["kuleler"]:
        nokta = DURUM["seviye"]["yuvalar"][yuva_no - 1]
        uzaklik = math.hypot(pozisyon[0] - nokta[0], pozisyon[1] - nokta[1])
        if uzaklik <= 1.8:
            yakindakiler.append((uzaklik, yuva_no))
    return min(yakindakiler)[1] if yakindakiler else None


def _kule_yukselt(yuva_no):
    sonuc = kurallar.kule_yukselt(DURUM, yuva_no)
    if sonuc == "YUKSELTILDI":
        kule = DURUM["kuleler"][yuva_no]
        _mesaj_yaz("%s Lv.%s: gorunum ve servis guclendi." % (kule["tip"].upper(), kule["seviye"]))
        _ses_cal("yukselt")
        return True
    _mesaj_yaz("Yukseltme yapilamadi: %s" % sonuc.replace("_", " ").lower())
    return False


def _kule_sat(yuva_no):
    global SECILI_YUVA
    kule = DURUM["kuleler"].get(yuva_no)
    if kule is None:
        _mesaj_yaz("Satmak icin yakininda kule yok.")
        return False
    sonuc = kurallar.kule_sat(DURUM, yuva_no)
    if sonuc == "SATILDI":
        temel_maliyet = DURUM["ayarlar"]["kuleler"][kule["tip"]]["maliyet"]
        toplam_harcama = temel_maliyet + sum(
            math.ceil(temel_maliyet * 0.5 * seviye)
            for seviye in range(1, kule.get("seviye", 1))
        )
        iade = toplam_harcama // 2
        if SECILI_YUVA == yuva_no:
            SECILI_YUVA = None
        _mesaj_yaz("%s satildi. %s altin iade." % (kule["tip"].upper(), iade))
        _garson_servis_hareketini_baslat("ikram", kule["tip"])
        _varyan_ses_cal("sat")
        return True
    _mesaj_yaz("Kule satilamadi: %s" % sonuc.replace("_", " ").lower())
    return False


def fare_kontrol():
    if DURUM["sonuc"] is not None:
        return
    mouse = bge.logic.mouse
    if mouse.events[bge.events.LEFTMOUSE] != bge.logic.KX_INPUT_JUST_ACTIVATED:
        return
    hit = bge.logic.getCurrentScene().active_camera.getScreenRay(
        mouse.position[0],
        mouse.position[1],
        1000,
    )
    nesne = hit
    if nesne is None:
        return
    if "kule_yuva_no" in nesne:
        yuva_no = nesne["kule_yuva_no"]
    elif "yuva_no" in nesne:
        yuva_no = nesne["yuva_no"]
    else:
        return

    global SECILI_YUVA
    if yuva_no in DURUM["kuleler"]:
        SECILI_YUVA = yuva_no
        kule = DURUM["kuleler"][yuva_no]
        _mesaj_yaz(
            "%s seviye %s secildi. U ile yukselt."
            % (kule["tip"].capitalize(), kule.get("seviye", 1))
        )
        _ses_cal("etkilesim")
        return

    tip = getattr(bge.logic, "secili_kule", "simit")
    _kule_kur(yuva_no, tip)


def _bos_tepsi_uyarisi():
    _garson_servis_hareketini_baslat("bos")
    _mesaj_yaz("Tepsi bos. Once bir urun hazirla veya kuleye yaklas.")
    _varyan_ses_cal("tepsi_bos")


def tus_kontrol():
    global SECILI_YUVA
    keyboard = bge.logic.keyboard
    if DURUM["sonuc"] is not None:
        return
    if keyboard.events[bge.events.ONEKEY] == bge.logic.KX_INPUT_JUST_ACTIVATED:
        bge.logic.secili_kule = "simit"
        _tepsi_urununu_ayarla("simit")
        if not _yakina_kule_kur("simit"):
            _mesaj_yaz("Simit: hizli atis + altin uretimi. Yuvaya yaklas.")
            _ses_cal("etkilesim")
    elif keyboard.events[bge.events.TWOKEY] == bge.logic.KX_INPUT_JUST_ACTIVATED:
        bge.logic.secili_kule = "caydanlik"
        _tepsi_urununu_ayarla("caydanlik")
        if not _yakina_kule_kur("caydanlik"):
            _mesaj_yaz("Caydanlik: alan buhari + servis geliri. Yuvaya yaklas.")
            _ses_cal("etkilesim")
    elif keyboard.events[bge.events.THREEKEY] == bge.logic.KX_INPUT_JUST_ACTIVATED:
        bge.logic.secili_kule = "lokum"
        _tepsi_urununu_ayarla("lokum")
        if not _yakina_kule_kur("lokum"):
            _mesaj_yaz("Lokum uzayliyi yavaslatir. Yuvaya yaklas.")
            _ses_cal("etkilesim")
    if keyboard.events[bge.events.UKEY] == bge.logic.KX_INPUT_JUST_ACTIVATED:
        yuva_no = _yakindaki_kule()
        if yuva_no is None:
            _mesaj_yaz("U ile gelistirmek icin kulenin yanina yaklas.")
            return
        SECILI_YUVA = yuva_no
        _kule_yukselt(yuva_no)
    if (
        keyboard.events[bge.events.EKEY] == bge.logic.KX_INPUT_JUST_ACTIVATED
        or keyboard.events[bge.events.XKEY] == bge.logic.KX_INPUT_JUST_ACTIVATED
    ):
        yuva_no = _yakindaki_kule()
        if yuva_no is None:
            _bos_tepsi_uyarisi()
        else:
            _kule_sat(yuva_no)
    if keyboard.events[bge.events.SPACEKEY] == bge.logic.KX_INPUT_JUST_ACTIVATED:
        _sicak_cay_at()


def ana():
    global basladi, OYUN_MODU
    if not globals().get("basladi", False):
        basladi = True
        baslat()
        OYUN_MODU = (
            "OYUN"
            if os.environ.get("OYUN_DIREKT_BASLAT") == "1"
            else "MENU"
        )
        _arayuz_goster(OYUN_MODU)
    _ses_tusunu_degistir()
    if OYUN_MODU == "OYUN" and (
        bge.logic.keyboard.events[bge.events.RKEY]
        == bge.logic.KX_INPUT_JUST_ACTIVATED
    ):
        OYUN_MODU = "REHBER"
        _arayuz_goster("REHBER")
        _ses_cal("etkilesim")
        return
    if OYUN_MODU == "REHBER":
        if (
            bge.logic.keyboard.events[bge.events.RKEY]
            == bge.logic.KX_INPUT_JUST_ACTIVATED
        ):
            OYUN_MODU = "OYUN"
            _arayuz_goster("OYUN")
            _mesaj_yaz("Oyuna devam.")
            _ses_cal("etkilesim")
        return
    if OYUN_MODU in ("MENU", "SONUC"):
        _menu_tusu_kontrol(OYUN_MODU)
        return
    _oyuncu_hareket_et()
    tus_kontrol()
    fare_kontrol()
    tick()
    if DURUM["sonuc"] is not None:
        OYUN_MODU = "SONUC"
        _arayuz_goster("SONUC")


def main():
    while True:
        ana()
        bge.logic.NextFrame()


class OyunKontrol(bge.types.KX_PythonComponent):
    args = OrderedDict([])

    def start(self, args):
        global basladi
        basladi = False

    def update(self):
        ana()
