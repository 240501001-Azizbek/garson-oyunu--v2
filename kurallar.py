import csv
import json
import math
import os
import sys


def seviye_oku(yol):
    with open(yol, "r", encoding="utf-8-sig") as dosya:
        veri = json.load(dosya)
    return veri if isinstance(veri, dict) else {}


def ayarlari_oku(yol):
    with open(yol, "r", encoding="utf-8-sig") as dosya:
        veri = json.load(dosya)
    return veri if isinstance(veri, dict) else {}


def _tam_sayi_mi(deger):
    return isinstance(deger, int) and not isinstance(deger, bool)


def dalgalari_oku(yol, ayarlar):
    with open(yol, "r", encoding="utf-8-sig") as dosya:
        veri = json.load(dosya)

    gecerli = []
    hatalar = []
    if not isinstance(veri, list):
        return gecerli, [[1, "eksik alan"]]

    bilinen_tipler = set(ayarlar.get("dusmanlar", {}).keys()) if isinstance(ayarlar, dict) else set()
    for no, kayit in enumerate(veri, 1):
        if not isinstance(kayit, dict):
            hatalar.append([no, "eksik alan"])
            continue
        eksik = any(alan not in kayit for alan in ("tick", "tip", "adet", "aralik"))
        if eksik:
            hatalar.append([no, "eksik alan"])
            continue
        tick = kayit["tick"]
        adet = kayit["adet"]
        aralik = kayit["aralik"]
        tip = kayit["tip"]
        if not _tam_sayi_mi(tick) or not _tam_sayi_mi(adet) or not _tam_sayi_mi(aralik):
            hatalar.append([no, "gecersiz sayi"])
            continue
        if tick < 0 or adet < 1 or aralik < 1:
            hatalar.append([no, "gecersiz sayi"])
            continue
        if tip not in bilinen_tipler:
            hatalar.append([no, "bilinmeyen tip"])
            continue
        gecerli.append({
            "tick": tick,
            "tip": tip,
            "adet": adet,
            "aralik": aralik,
        })
    return gecerli, hatalar


def hamleleri_oku(yol, seviye, ayarlar):
    hamleler = []
    hatalar = []
    onceki_tick = None
    known_slots = set(range(1, len(seviye.get("yuvalar", [])) + 1))
    known_towers = set(ayarlar.get("kuleler", {}).keys()) if isinstance(ayarlar, dict) else set()

    with open(yol, "r", encoding="utf-8-sig") as dosya:
        satirlar = dosya.read().splitlines()

    for no, satir in enumerate(satirlar, 1):
        satir = satir.strip()
        if not satir:
            continue
        parcalar = satir.split()
        if len(parcalar) < 2:
            hatalar.append([no, "eksik parametre"])
            continue
        tick_metni = parcalar[0]
        komut = parcalar[1]
        if komut not in ("KUR",):
            hatalar.append([no, "bilinmeyen komut"])
            continue
        if len(parcalar) < 4:
            hatalar.append([no, "eksik parametre"])
            continue
        if len(parcalar) > 4:
            hatalar.append([no, "fazla parametre"])
            continue

        yuva_metni, tip = parcalar[2], parcalar[3]
        if (not tick_metni.lstrip("-").isdigit()
                or not yuva_metni.lstrip("-").isdigit()
                or "." in tick_metni or "." in yuva_metni):
            hatalar.append([no, "gecersiz sayi"])
            continue
        tick = int(tick_metni)
        yuva_no = int(yuva_metni)
        if tick < 0 or yuva_no < 0:
            hatalar.append([no, "gecersiz sayi"])
            continue
        if tip not in known_towers:
            hatalar.append([no, "bilinmeyen kule"])
            continue
        if yuva_no not in known_slots or yuva_no < 1:
            hatalar.append([no, "gecersiz yuva"])
            continue
        if onceki_tick is not None and tick < onceki_tick:
            hatalar.append([no, "sira hatasi"])
            continue

        hamleler.append({"tick": tick, "tip": tip, "yuva_no": yuva_no})
        onceki_tick = tick
    return hamleler, hatalar


def yol_uzunlugu(yol):
    uzunluk = 0.0
    for bas, son in zip(yol, yol[1:]):
        uzunluk += math.hypot(son[0] - bas[0], son[1] - bas[1])
    return uzunluk


def yeni_oyun(seviye, ayarlar, dalgalar):
    dusmanlar = ayarlar.get("dusmanlar", {})
    return {
        "seviye": seviye,
        "ayarlar": ayarlar,
        "dalgalar": dalgalar,
        "tick": 0,
        "_next_tick": 0,
        "para": seviye.get("para", 0),
        "cay": seviye.get("cay", 0),
        "uzaylilar": [],
        "_sonraki_uzayli_id": 1,
        "kuleler": {},
        "kurulan_kuleler": {},
        "oldurulen": {
            "yesil": 0,
            "ufo": 0,
            "robot": 0,
            **{tip: 0 for tip in dusmanlar},
        },
        "basarisiz_hamleler": 0,
        "sonuc": None,
        "boss_after_tick": None,
        "boss_spawned": False,
        "boss_intro_until": None,
    }


def kule_kur(durum, yuva_no, tip):
    seviye = durum["seviye"]
    ayarlar = durum["ayarlar"]
    yuvalar = seviye.get("yuvalar", [])
    kuleler = ayarlar.get("kuleler", {})
    if yuva_no < 1 or yuva_no > len(yuvalar):
        return "GECERSIZ_YUVA"
    if yuva_no in durum["kuleler"]:
        return "YUVA_DOLU"
    if tip not in kuleler:
        return "BILINMEYEN_KULE"
    ayar = kuleler[tip]
    maliyet = ayar["maliyet"]
    if durum["para"] < maliyet:
        return "PARA_YETERSIZ"

    durum["para"] -= maliyet
    durum["kuleler"][yuva_no] = {
        "tip": tip,
        "seviye": 1,
        "son_atıs": None,
    }
    durum["kurulan_kuleler"][str(yuva_no)] = tip
    return "KURULDU"


def kule_yukselt(durum, yuva_no):
    yuvalar = durum["seviye"].get("yuvalar", [])
    if yuva_no < 1 or yuva_no > len(yuvalar):
        return "GECERSIZ_YUVA"
    kule = durum["kuleler"].get(yuva_no)
    if kule is None:
        return "KULE_YOK"
    seviye = kule.get("seviye", 1)
    if seviye >= 3:
        return "MAKS_SEVIYE"

    temel_ayar = durum["ayarlar"]["kuleler"][kule["tip"]]
    maliyet = math.ceil(temel_ayar["maliyet"] * 0.5 * seviye)
    if durum["para"] < maliyet:
        return "PARA_YETERSIZ"

    durum["para"] -= maliyet
    kule["seviye"] = seviye + 1
    return "YUKSELTILDI"


def kule_sat(durum, yuva_no):
    yuvalar = durum["seviye"].get("yuvalar", [])
    if not _tam_sayi_mi(yuva_no) or yuva_no < 1 or yuva_no > len(yuvalar):
        return "GECERSIZ_YUVA"
    kule = durum["kuleler"].get(yuva_no)
    if kule is None:
        return "KULE_YOK"

    temel_maliyet = durum["ayarlar"]["kuleler"][kule["tip"]]["maliyet"]
    harcanan = temel_maliyet
    for seviye in range(1, kule.get("seviye", 1)):
        harcanan += math.ceil(temel_maliyet * 0.5 * seviye)
    iade = harcanan // 2
    durum["para"] += iade
    del durum["kuleler"][yuva_no]
    return "SATILDI"


def kule_istatistikleri(durum, kule):
    ayar = durum["ayarlar"]["kuleler"][kule["tip"]].copy()
    bonus = max(0, kule.get("seviye", 1) - 1)
    ayar["hasar"] = math.ceil(ayar["hasar"] * (1 + 0.25 * bonus))
    ayar["menzil"] = float(ayar["menzil"]) + 0.5 * bonus
    return ayar


def konum_hesapla(yol, ilerleme):
    ilerleme = max(0.0, float(ilerleme))
    if not yol:
        return (0.0, 0.0)
    kalan = ilerleme
    for bas, son in zip(yol, yol[1:]):
        parca = math.hypot(son[0] - bas[0], son[1] - bas[1])
        if kalan <= parca:
            oran = 0.0 if parca == 0 else kalan / parca
            return (
                round(bas[0] + (son[0] - bas[0]) * oran, 2),
                round(bas[1] + (son[1] - bas[1]) * oran, 2),
            )
        kalan -= parca
    return (round(yol[-1][0], 2), round(yol[-1][1], 2))


def hedef_sec(durum, yuva_no):
    if yuva_no not in durum["kuleler"]:
        return None
    yuvalar = durum["seviye"].get("yuvalar", [])
    if yuva_no < 1 or yuva_no > len(yuvalar):
        return None
    yuva = yuvalar[yuva_no - 1]
    kule = durum["kuleler"][yuva_no]
    menzil = kule_istatistikleri(durum, kule)["menzil"]
    yol = durum["seviye"].get("yol", [])
    adaylar = []
    for uzayli in durum["uzaylilar"]:
        if uzayli["can"] <= 0 or uzayli.get("ulasti", False):
            continue
        x, y = konum_hesapla(yol, uzayli["ilerleme"])
        if math.hypot(x - yuva[0], y - yuva[1]) <= menzil:
            adaylar.append(uzayli)
    if not adaylar:
        return None
    return min(adaylar, key=lambda u: (-u["ilerleme"], u["id"]))


def hasar_hesapla(kule_ayari, uzayli, ayarlar):
    zirh = uzayli.get("zirh", ayarlar.get("dusmanlar", {}).get(uzayli["tip"], {}).get("zirh", 0))
    return max(1, int(kule_ayari["hasar"]) - int(zirh))


def _yeni_dogmalar(durum, tick):
    dogmalar = []
    for dalga in durum["dalgalar"]:
        fark = tick - dalga["tick"]
        if fark >= 0 and fark % dalga["aralik"] == 0:
            sira = fark // dalga["aralik"]
            if sira < dalga["adet"]:
                dogmalar.append(dalga)
    return dogmalar


def _dalgalar_bitti(durum, tick):
    for dalga in durum["dalgalar"]:
        son_tick = dalga["tick"] + (dalga["adet"] - 1) * dalga["aralik"]
        if son_tick > tick:
            return False
    return True


def _servis_geliri(durum, tick, log):
    servis_ayarlari = durum["ayarlar"].get("servis_ekonomisi", {})
    if not isinstance(servis_ayarlari, dict):
        raise ValueError("servis_ekonomisi sozluk olmalidir.")

    for yuva_no, kule in sorted(durum["kuleler"].items()):
        servis = servis_ayarlari.get(kule["tip"])
        if servis is None:
            continue
        if not isinstance(servis, dict):
            raise ValueError("Kule servis ayari sozluk olmalidir: " + kule["tip"])
        aralik = servis.get("aralik")
        altin = servis.get("altin")
        if not _tam_sayi_mi(aralik) or aralik < 1:
            raise ValueError("Kule servis araligi pozitif tam sayi olmalidir: " + kule["tip"])
        if not _tam_sayi_mi(altin) or altin < 1:
            raise ValueError("Kule servis altini pozitif tam sayi olmalidir: " + kule["tip"])

        seviye = kule.get("seviye", 1)
        bonus = max(0, seviye - 1)
        gelir_araligi = max(6, aralik - bonus * 2)
        if tick > 0 and tick % gelir_araligi == 0:
            gelir = altin + bonus
            durum["para"] += gelir
            log.append((tick, "SERVIS", "%s,%s,%s" % (yuva_no, kule["tip"], gelir)))


def tick_ilerlet(durum, hamleler):
    if durum.get("sonuc") is not None:
        return []

    tick = durum["_next_tick"]
    log = []

    for hamle in hamleler:
        if hamle["tick"] != tick:
            continue
        olay = kule_kur(durum, hamle["yuva_no"], hamle["tip"])
        if olay in ("YUVA_DOLU", "PARA_YETERSIZ", "GECERSIZ_YUVA"):
            durum["basarisiz_hamleler"] += 1
        log.append((tick, olay, "%s,%s" % (hamle["yuva_no"], hamle["tip"])))

    for dalga in durum["dalgalar"]:
        fark = tick - dalga["tick"]
        if fark >= 0 and fark % dalga["aralik"] == 0:
            sira = fark // dalga["aralik"]
            if sira < dalga["adet"]:
                ayar = durum["ayarlar"]["dusmanlar"][dalga["tip"]]
                uzayli = {
                    "id": durum["_sonraki_uzayli_id"],
                    "tip": dalga["tip"],
                    "can": ayar["can"],
                    "hiz": ayar["hiz"],
                    "zirh": ayar.get("zirh", 0),
                    "odul": ayar["odul"],
                    "ilerleme": 0.0,
                    "yavaslama": 0,
                    "ulasti": False,
                }
                durum["_sonraki_uzayli_id"] += 1
                durum["uzaylilar"].append(uzayli)
                log.append((tick, "DOGDU", "%s,%s" % (uzayli["id"], dalga["tip"])))

    toplam_yol = yol_uzunlugu(durum["seviye"].get("yol", []))
    for uzayli in durum["uzaylilar"]:
        if uzayli["can"] <= 0 or uzayli["ulasti"]:
            continue
        hiz = float(uzayli["hiz"])
        if uzayli["yavaslama"] > 0:
            hiz *= 0.5
            uzayli["yavaslama"] -= 1
        uzayli["ilerleme"] += hiz
        if uzayli["ilerleme"] >= toplam_yol:
            uzayli["ulasti"] = True

    for yuva_no in sorted(durum["kuleler"].keys()):
        kule = durum["kuleler"][yuva_no]
        tip = kule["tip"]
        ayar = kule_istatistikleri(durum, kule)
        son_atıs = kule["son_atıs"]
        bekleme = int(ayar["bekleme"])
        if son_atıs is not None and tick - son_atıs < bekleme:
            continue

        hedef = hedef_sec(durum, yuva_no)
        if hedef is None:
            continue

        if tip == "caydanlik":
            yol = durum["seviye"].get("yol", [])
            hedef_x, hedef_y = konum_hesapla(yol, hedef["ilerleme"])
            alan = float(ayar.get("alan", 0))
            for uzayli in durum["uzaylilar"]:
                if uzayli["can"] <= 0 or uzayli["ulasti"]:
                    continue
                x, y = konum_hesapla(yol, uzayli["ilerleme"])
                if math.hypot(x - hedef_x, y - hedef_y) <= alan:
                    uzayli["can"] -= hasar_hesapla(ayar, uzayli, durum["ayarlar"])
        else:
            hedef["can"] -= hasar_hesapla(ayar, hedef, durum["ayarlar"])
            if tip == "lokum":
                hedef["yavaslama"] = max(
                    hedef["yavaslama"],
                    int(ayar.get("yavaslatma", 0)),
                )
        kule["son_atıs"] = tick
        log.append((tick, "ATES", "%s,%s,%s" % (yuva_no, tip, hedef["id"])))

    for uzayli in list(durum["uzaylilar"]):
        if uzayli["can"] <= 0:
            durum["uzaylilar"].remove(uzayli)
            durum["para"] += uzayli["odul"]
            tip = uzayli["tip"]
            if tip not in durum["oldurulen"]:
                durum["oldurulen"][tip] = 0
            durum["oldurulen"][tip] += 1
            log.append((tick, "OLDU", "%s,%s" % (uzayli["id"], tip)))

    for uzayli in list(durum["uzaylilar"]):
        if uzayli["ulasti"]:
            durum["uzaylilar"].remove(uzayli)
            durum["cay"] = max(0, durum["cay"] - 1)
            log.append((tick, "ULASTI", "%s,%s" % (uzayli["id"], uzayli["tip"])))

    patron_zamani = durum.get("boss_after_tick")
    patron_hazir = (
        patron_zamani is not None
        and not durum.get("boss_spawned", False)
        and tick >= patron_zamani
        and not any(not uzayli.get("boss", False) for uzayli in durum["uzaylilar"])
    )
    if patron_hazir and durum.get("boss_intro_until") is None:
        durum["boss_intro_until"] = tick + 8
        log.append((tick, "PATRON_UYARI", ""))
    if patron_hazir and tick >= durum.get("boss_intro_until", tick + 1):
        ayar = durum["ayarlar"]["dusmanlar"]["boss"]
        patron = {
            "id": durum["_sonraki_uzayli_id"],
            "tip": "boss",
            "boss": True,
            "can": ayar["can"],
            "hiz": ayar["hiz"],
            "zirh": ayar["zirh"],
            "odul": ayar["odul"],
            "ilerleme": 0.0,
            "yavaslama": 0,
            "ulasti": False,
        }
        durum["_sonraki_uzayli_id"] += 1
        durum["uzaylilar"].append(patron)
        durum["boss_spawned"] = True
        durum["boss_intro_until"] = None
        log.append((tick, "PATRON", str(patron["id"])))

    _servis_geliri(durum, tick, log)

    if durum["cay"] <= 0:
        durum["sonuc"] = "KAYBETTI"
        log.append((tick, "KAYBETTI", ""))
    elif (
        not durum["uzaylilar"]
        and _dalgalar_bitti(durum, tick)
        and (patron_zamani is None or durum.get("boss_spawned", False))
    ):
        durum["sonuc"] = "KAZANDI"
        log.append((tick, "KAZANDI", ""))
    elif tick >= 1999:
        durum["sonuc"] = "SURE_DOLDU"
        log.append((tick, "SURE_DOLDU", ""))

    durum["tick"] = tick
    durum["_next_tick"] = tick + 1
    return log


def oyunu_oynat(seviye, ayarlar, dalgalar, hamleler, hatalar):
    durum = yeni_oyun(seviye, ayarlar, dalgalar)
    log = []

    for tick in range(2000):
        if durum["sonuc"] is not None:
            break
        durum["_next_tick"] = tick
        log.extend(tick_ilerlet(durum, hamleler))

    sonuc = {
        "durum": durum["sonuc"] if durum["sonuc"] is not None else "SURE_DOLDU",
        "tick": durum["tick"],
        "para": round(durum["para"], 2),
        "cay": round(durum["cay"], 2),
        "oldurulen": {},
        "kurulan_kuleler": durum["kurulan_kuleler"],
        "basarisiz_hamleler": durum["basarisiz_hamleler"],
        "hatali_hamleler": hatalar.get("hamle", []),
        "hatali_dalgalar": hatalar.get("dalga", []),
    }
    for tip in ("yesil", "ufo", "robot"):
        sonuc["oldurulen"][tip] = durum["oldurulen"].get(tip, 0)
    return sonuc, log


def _onda_basamakli(metin):
    try:
        return round(float(metin), 2)
    except (TypeError, ValueError):
        return metin


def sonuc_yaz(sonuc, yol):
    temiz = json.loads(json.dumps(sonuc, ensure_ascii=False))
    with open(yol, "w", encoding="utf-8") as dosya:
        json.dump(temiz, dosya, ensure_ascii=False)


def log_yaz(log, yol):
    with open(yol, "w", encoding="utf-8", newline="") as dosya:
        yazici = csv.writer(dosya)
        yazici.writerow(["tick", "olay", "detay"])
        for satir in log:
            yazici.writerow(satir)


def _ana():
    if len(sys.argv) != 4:
        print("Kullanim: python kurallar.py <veri-klasoru> <sonuc.json> <log.csv>")
        return 2
    veri_klasoru, sonuc_yolu, log_yolu = sys.argv[1], sys.argv[2], sys.argv[3]
    seviye = seviye_oku(os.path.join(veri_klasoru, "seviye.json"))
    ayarlar = ayarlari_oku(os.path.join(veri_klasoru, "ayarlar.json"))
    dalgalar, dalga_hatalari = dalgalari_oku(os.path.join(veri_klasoru, "dalgalar.json"), ayarlar)
    hamleler, hamle_hatalari = hamleleri_oku(os.path.join(veri_klasoru, "hamleler.txt"), seviye, ayarlar)
    sonuc, log = oyunu_oynat(
        seviye,
        ayarlar,
        dalgalar,
        hamleler,
        {"hamle": hamle_hatalari, "dalga": dalga_hatalari},
    )
    sonuc_yaz(sonuc, sonuc_yolu)
    log_yaz(log, log_yolu)
    return 0


if __name__ == "__main__":
    raise SystemExit(_ana())
