import csv
import json
import math
import os
import sys

GECERLI_UZAYLILAR = ("yesil", "ufo", "robot")
GECERLI_KULELER = ("simit", "caydanlik", "lokum")
MAKS_KULE_SEVIYESI = 3
PATRON_GECIKMESI = 15  # uyaridan kac tick sonra patron gelir


def _tam_sayi_mi(deger):
    if isinstance(deger, bool):
        return False
    if isinstance(deger, int):
        return True
    if isinstance(deger, str):
        s = deger.strip()
        if not s:
            return False
        if s.startswith(("+", "-")):
            return s[1:].isdigit()
        return s.isdigit()
    return False


def seviye_oku(yol):
    with open(yol, "r", encoding="utf-8-sig") as f:
        return json.load(f)


def ayarlari_oku(yol):
    with open(yol, "r", encoding="utf-8-sig") as f:
        ayarlar = json.load(f)
    dusmanlar = ayarlar.get("dusmanlar") or ayarlar.get("uzaylilar") or {}
    ayarlar["dusmanlar"] = ayarlar["uzaylilar"] = dusmanlar
    ayarlar.setdefault("kuleler", {})
    return ayarlar


def dalgalari_oku(yol, ayarlar):
    with open(yol, "r", encoding="utf-8-sig") as f:
        ham = json.load(f)

    gecerli = []
    hatalar = []
    uzayli_ayarlari = ayarlar.get("uzaylilar", {}) if isinstance(ayarlar, dict) else {}

    if not isinstance(ham, list):
        return gecerli, hatalar

    for idx, kayit in enumerate(ham, start=1):
        if not isinstance(kayit, dict) or not {"tick", "tip", "adet", "aralik"}.issubset(kayit.keys()):
            hatalar.append([idx, "eksik alan"])
            continue

        tip = kayit.get("tip")
        if tip not in GECERLI_UZAYLILAR and tip not in uzayli_ayarlari:
            hatalar.append([idx, "bilinmeyen tip"])
            continue

        tick_v, adet_v, aralik_v = kayit.get("tick"), kayit.get("adet"), kayit.get("aralik")
        if not (_tam_sayi_mi(tick_v) and _tam_sayi_mi(adet_v) and _tam_sayi_mi(aralik_v)):
            hatalar.append([idx, "gecersiz sayi"])
            continue

        tick, adet, aralik = int(tick_v), int(adet_v), int(aralik_v)
        if tick < 0 or adet < 1 or aralik < 1:
            hatalar.append([idx, "gecersiz sayi"])
            continue

        gecerli.append({
            "tick": tick,
            "tip": tip,
            "adet": adet,
            "aralik": aralik,
            "kayit_no": idx,
        })

    return gecerli, hatalar


def hamleleri_oku(yol, seviye, ayarlar):
    yuva_sayisi = len(seviye.get("yuvalar", [])) if isinstance(seviye, dict) else 0
    kule_ayarlari = ayarlar.get("kuleler", {}) if isinstance(ayarlar, dict) else {}
    hamleler = []
    hatalar = []
    son_gecerli_tick = None

    with open(yol, "r", encoding="utf-8-sig") as f:
        satirlar = f.read().splitlines()

    for satir_no, ham_satir in enumerate(satirlar, start=1):
        satir = ham_satir.strip()
        if not satir:
            continue

        parcalar = satir.split()
        if len(parcalar) == 1:
            hatalar.append([satir_no, "eksik parametre"])
            continue

        if parcalar[1] != "KUR":
            hatalar.append([satir_no, "bilinmeyen komut"])
            continue

        if len(parcalar) < 4:
            hatalar.append([satir_no, "eksik parametre"])
            continue
        if len(parcalar) > 4:
            hatalar.append([satir_no, "fazla parametre"])
            continue

        tick_str, _, yuva_str, kule_tipi = parcalar
        if not (_tam_sayi_mi(tick_str) and _tam_sayi_mi(yuva_str)):
            hatalar.append([satir_no, "gecersiz sayi"])
            continue

        tick, yuva_no = int(tick_str), int(yuva_str)
        if tick < 0 or yuva_no < 1:
            hatalar.append([satir_no, "gecersiz sayi"])
            continue

        if kule_tipi not in GECERLI_KULELER and kule_tipi not in kule_ayarlari:
            hatalar.append([satir_no, "bilinmeyen kule"])
            continue

        if yuva_no > yuva_sayisi:
            hatalar.append([satir_no, "gecersiz yuva"])
            continue

        if son_gecerli_tick is not None and tick < son_gecerli_tick:
            hatalar.append([satir_no, "sira hatasi"])
            continue

        son_gecerli_tick = tick
        hamleler.append({
            "tick": tick,
            "komut": "KUR",
            "yuva_no": yuva_no,
            "tip": kule_tipi,
            "satir_no": satir_no,
        })

    return hamleler, hatalar


def _yol_uzunlugu(yol):
    if not yol or len(yol) < 2:
        return 0.0
    return sum(
        math.hypot(float(yol[i + 1][0]) - float(yol[i][0]), float(yol[i + 1][1]) - float(yol[i][1]))
        for i in range(len(yol) - 1)
    )


def konum_hesapla(yol, ilerleme):
    if not yol:
        return (0.0, 0.0)
    if len(yol) == 1 or float(ilerleme) <= 0.0:
        return (float(yol[0][0]), float(yol[0][1]))

    kalan = float(ilerleme)
    for i in range(len(yol) - 1):
        x1, y1 = float(yol[i][0]), float(yol[i][1])
        x2, y2 = float(yol[i + 1][0]), float(yol[i + 1][1])
        seg = math.hypot(x2 - x1, y2 - y1)
        if seg > 0.0 and kalan <= seg:
            oran = kalan / seg
            return (x1 + (x2 - x1) * oran, y1 + (y2 - y1) * oran)
        kalan -= seg

    return (float(yol[-1][0]), float(yol[-1][1]))


def yeni_oyun(seviye, ayarlar, dalgalar):
    dogum_plani = {}
    for d in dalgalar:
        t0, adet, aralik, tip = int(d["tick"]), int(d["adet"]), int(d["aralik"]), d["tip"]
        for k in range(adet):
            dogum_plani.setdefault(t0 + k * aralik, []).append(tip)

    maks_dogum = max(dogum_plani.keys()) if dogum_plani else -1

    return {
        "seviye": seviye,
        "ayarlar": ayarlar,
        "yol_uzunlugu": _yol_uzunlugu(seviye.get("yol", [])),
        "para": int(seviye.get("para", 0)),
        "cay": int(seviye.get("cay", 0)),
        "tick": 0,
        "dogum_plani": dogum_plani,
        "maks_dogum_tick": maks_dogum,
        "sonraki_id": 1,
        "kuleler": {},
        "uzaylilar": [],
        "oldurulen": {"yesil": 0, "ufo": 0, "robot": 0},
        "kurulan_kuleler": {},
        "basarisiz_hamleler": 0,
        "durum": "DEVAM",
        "sonuc": None,
        "dalgalar": dalgalar,
        "patron_tick": None,
        "patron_geldi": False,
        "log": [],
    }


def kule_kur(durum, yuva_no, tip):
    if yuva_no in durum["kuleler"]:
        durum["basarisiz_hamleler"] += 1
        return "YUVA_DOLU"

    maliyet = int(durum["ayarlar"].get("kuleler", {}).get(tip, {}).get("maliyet", 0))
    if durum["para"] < maliyet:
        durum["basarisiz_hamleler"] += 1
        return "PARA_YETERSIZ"

    durum["para"] -= maliyet
    durum["kuleler"][yuva_no] = {"yuva_no": yuva_no, "tip": tip, "seviye": 1, "son_atis_tick": None}
    durum["kurulan_kuleler"][str(yuva_no)] = tip
    return "KURULDU"


def kule_istatistikleri(durum, kule):
    ayar = dict(durum["ayarlar"].get("kuleler", {}).get(kule["tip"], {}))
    ek = kule.get("seviye", 1) - 1
    ayar["menzil"] = float(ayar.get("menzil", 0.0)) * (1.0 + 0.15 * ek)
    ayar["hasar"] = float(ayar.get("hasar", 1)) * (1.0 + 0.5 * ek)
    return ayar


def _yukseltme_bedeli(maliyet, seviye):
    return math.ceil(maliyet * 0.5 * seviye)


def kule_yukselt(durum, yuva_no):
    kule = durum["kuleler"].get(yuva_no)
    if kule is None:
        return "KULE_YOK"
    if kule["seviye"] >= MAKS_KULE_SEVIYESI:
        return "SEVIYE_SINIRI"
    maliyet = int(durum["ayarlar"]["kuleler"][kule["tip"]].get("maliyet", 0))
    bedel = _yukseltme_bedeli(maliyet, kule["seviye"])
    if durum["para"] < bedel:
        return "PARA_YETERSIZ"
    durum["para"] -= bedel
    kule["seviye"] += 1
    return "YUKSELTILDI"


def kule_sat(durum, yuva_no):
    kule = durum["kuleler"].pop(yuva_no, None)
    if kule is None:
        return "KULE_YOK"
    maliyet = int(durum["ayarlar"]["kuleler"][kule["tip"]].get("maliyet", 0))
    toplam = maliyet + sum(_yukseltme_bedeli(maliyet, s) for s in range(1, kule["seviye"]))
    durum["para"] += toplam // 2
    durum["kurulan_kuleler"].pop(str(yuva_no), None)
    return "SATILDI"


def _hedeflenebilir(durum, uz):
    if uz.get("ulasti") or uz.get("can", 0) <= 0:
        return False
    # Oyun ekraninda yeni dogan uzaylinin nesnesi henuz yoktur; bir tick bekle.
    return not ("boss_after_tick" in durum and uz.get("dogum_tick") == durum["tick"])


def hedef_sec(durum, yuva_no):
    yuvalar = durum["seviye"].get("yuvalar", [])
    kule = durum["kuleler"].get(yuva_no)
    if not kule or yuva_no < 1 or yuva_no > len(yuvalar):
        return None

    yx, yy = float(yuvalar[yuva_no - 1][0]), float(yuvalar[yuva_no - 1][1])
    menzil = kule_istatistikleri(durum, kule)["menzil"]
    yol = durum["seviye"].get("yol", [])

    adaylar = []
    for uz in durum["uzaylilar"]:
        if not _hedeflenebilir(durum, uz):
            continue
        ux, uy = konum_hesapla(yol, uz["ilerleme"])
        if math.hypot(ux - yx, uy - yy) <= menzil + 1e-9:
            adaylar.append(uz)

    if not adaylar:
        return None

    adaylar.sort(key=lambda u: (-float(u["ilerleme"]), int(u["id"])))
    return adaylar[0]


def hasar_hesapla(kule_ayari, uzayli, ayarlar):
    temel = float(kule_ayari.get("hasar", 1))
    zirh = float(uzayli.get("zirh", 0))
    return max(1, int(math.floor(temel - zirh)))


def _log_ekle(durum, tick, olay, detay):
    durum["log"].append({"tick": tick, "olay": olay, "detay": detay})


def _dusman_ekle(durum, tick, tip, olaylar):
    ayar = durum["ayarlar"].get("dusmanlar", durum["ayarlar"].get("uzaylilar", {})).get(tip, {})
    uz_id = durum["sonraki_id"]
    durum["sonraki_id"] += 1
    durum["uzaylilar"].append({
        "id": uz_id,
        "tip": tip,
        "boss": tip == "boss",
        "can": float(ayar.get("can", 10)),
        "maks_can": float(ayar.get("can", 10)),
        "hiz": float(ayar.get("hiz", 1.0)),
        "zirh": float(ayar.get("zirh", 0.0)),
        "odul": int(ayar.get("odul", 0)),
        "ilerleme": 0.0,
        "yavaslama": 0,
        "dogum_tick": tick,
        "ulasti": False,
    })
    olaylar.append((tick, "DOGDU", f"{uz_id},{tip}"))
    _log_ekle(durum, tick, "DOGDU", f"id={uz_id},tip={tip}")


def tick_ilerlet(durum, hamleler):
    if durum["durum"] != "DEVAM":
        return []

    tick = durum["tick"]
    olaylar = []
    yol = durum["seviye"].get("yol", [])
    yol_uz = durum["yol_uzunlugu"]

    # 1. Hamleler
    for h in [x for x in hamleler if x["tick"] == tick]:
        sonuc_kodu = kule_kur(durum, h["yuva_no"], h["tip"])
        detay = f"yuva={h['yuva_no']},tip={h['tip']}"
        olaylar.append((tick, sonuc_kodu, f"{h['yuva_no']},{h['tip']}"))
        _log_ekle(durum, tick, sonuc_kodu, detay)

    # 2. Doğma
    for tip in durum["dogum_plani"].get(tick, []):
        _dusman_ekle(durum, tick, tip, olaylar)

    # Patron yalnizca oyun ekraninda (boss_after_tick verilince) gelir.
    sinir = durum.get("boss_after_tick")
    if sinir is not None and not durum["patron_geldi"]:
        if durum["patron_tick"] is None and tick > sinir:
            durum["patron_tick"] = tick + PATRON_GECIKMESI
            olaylar.append((tick, "PATRON_UYARI", ""))
        elif durum["patron_tick"] is not None and tick >= durum["patron_tick"]:
            durum["patron_geldi"] = True
            _dusman_ekle(durum, tick, "boss", olaylar)
            olaylar.append((tick, "PATRON", ""))

    # 3. Hareket
    for uz in durum["uzaylilar"]:
        if uz["ulasti"] or uz["can"] <= 0:
            continue
        efektif_hiz = float(uz["hiz"])
        if uz["yavaslama"] > 0:
            efektif_hiz *= 0.5
            uz["yavaslama"] -= 1
        uz["ilerleme"] = float(uz["ilerleme"]) + efektif_hiz
        if uz["ilerleme"] >= yol_uz - 1e-9:
            uz["ilerleme"] = yol_uz
            uz["ulasti"] = True

    # 4. Ateş
    for yuva_no in sorted(durum["kuleler"].keys()):
        kule = durum["kuleler"][yuva_no]
        k_tip = kule["tip"]
        k_ayar = kule_istatistikleri(durum, kule)
        bekleme = int(k_ayar.get("bekleme", 0))
        if kule["son_atis_tick"] is not None and (tick - kule["son_atis_tick"]) < bekleme:
            continue

        hedef = hedef_sec(durum, yuva_no)
        if hedef is None:
            continue

        kule["son_atis_tick"] = tick
        hx, hy = konum_hesapla(yol, hedef["ilerleme"])

        if k_tip == "caydanlik":
            alan = float(k_ayar.get("alan", 0.0))
            for uz in durum["uzaylilar"]:
                if not _hedeflenebilir(durum, uz):
                    continue
                ux, uy = konum_hesapla(yol, uz["ilerleme"])
                if math.hypot(ux - hx, uy - hy) <= alan + 1e-9:
                    miktar = hasar_hesapla(k_ayar, uz, durum["ayarlar"])
                    uz["can"] -= miktar
                    detay = f"yuva={yuva_no},tip={k_tip},hedef={uz['id']},hasar={miktar}"
                    olaylar.append((tick, "ATES", f"{yuva_no},{k_tip},{uz['id']}"))
                    _log_ekle(durum, tick, "ATES", detay)
        else:
            miktar = hasar_hesapla(k_ayar, hedef, durum["ayarlar"])
            hedef["can"] -= miktar
            if k_tip == "lokum":
                yavas_sure = int(k_ayar.get("yavaslatma", k_ayar.get("sure", 0)))
                hedef["yavaslama"] = max(int(hedef["yavaslama"]), yavas_sure)
            detay = f"yuva={yuva_no},tip={k_tip},hedef={hedef['id']},hasar={miktar}"
            olaylar.append((tick, "ATES", f"{yuva_no},{k_tip},{hedef['id']}"))
            _log_ekle(durum, tick, "ATES", detay)

    # 5. Ölüler
    kalan_uzaylilar = []
    for uz in durum["uzaylilar"]:
        if not uz["ulasti"] and uz["can"] <= 0:
            durum["para"] += int(uz["odul"])
            if uz["tip"] in durum["oldurulen"]:
                durum["oldurulen"][uz["tip"]] += 1
            detay = f"id={uz['id']},tip={uz['tip']},odul={uz['odul']}"
            olaylar.append((tick, "OLDU", f"{uz['id']},{uz['tip']}"))
            _log_ekle(durum, tick, "OLDU", detay)
        else:
            kalan_uzaylilar.append(uz)
    durum["uzaylilar"] = kalan_uzaylilar

    # 6. Semaver
    sonraki_uzaylilar = []
    for uz in durum["uzaylilar"]:
        if uz["ulasti"]:
            durum["cay"] = max(0, int(durum["cay"]) - 1)
            detay = f"id={uz['id']},tip={uz['tip']},cay={durum['cay']}"
            olaylar.append((tick, "ULASTI", detay))
            _log_ekle(durum, tick, "ULASTI", detay)
        else:
            sonraki_uzaylilar.append(uz)
    durum["uzaylilar"] = sonraki_uzaylilar

    if durum["cay"] <= 0:
        durum["durum"] = "KAYBETTI"
    elif (tick >= durum["maks_dogum_tick"] and len(durum["uzaylilar"]) == 0
          and (sinir is None or durum["patron_geldi"])):
        durum["durum"] = "KAZANDI"
    elif tick >= 1999:
        durum["durum"] = "SURE_DOLDU"
    else:
        durum["tick"] = tick + 1

    if durum["durum"] != "DEVAM":
        durum["sonuc"] = durum["durum"]
        olaylar.append((tick, durum["sonuc"], ""))

    return olaylar


def _yuvarla_2(veri):
    if isinstance(veri, float):
        return round(veri, 2)
    if isinstance(veri, list):
        return [_yuvarla_2(x) for x in veri]
    if isinstance(veri, dict):
        return {k: _yuvarla_2(v) for k, v in veri.items()}
    return veri


def oyunu_oynat(seviye, ayarlar, dalgalar, hamleler, hatalar):
    durum = yeni_oyun(seviye, ayarlar, dalgalar)
    hatali_hamleler = hatalar.get("hamle", []) if isinstance(hatalar, dict) else []
    hatali_dalgalar = hatalar.get("dalga", []) if isinstance(hatalar, dict) else []

    while durum["durum"] == "DEVAM":
        tick_ilerlet(durum, hamleler)

    sonuc = {
        "durum": durum["durum"],
        "tick": int(durum["tick"]),
        "para": _yuvarla_2(durum["para"]),
        "cay": _yuvarla_2(durum["cay"]),
        "oldurulen": {
            "yesil": int(durum["oldurulen"].get("yesil", 0)),
            "ufo": int(durum["oldurulen"].get("ufo", 0)),
            "robot": int(durum["oldurulen"].get("robot", 0)),
        },
        "kurulan_kuleler": dict(durum["kurulan_kuleler"]),
        "basarisiz_hamleler": int(durum["basarisiz_hamleler"]),
        "hatali_hamleler": [[int(x[0]), str(x[1])] for x in hatali_hamleler],
        "hatali_dalgalar": [[int(x[0]), str(x[1])] for x in hatali_dalgalar],
    }
    return _yuvarla_2(sonuc), list(durum["log"])


def sonuc_yaz(sonuc, yol):
    with open(yol, "w", encoding="utf-8") as f:
        json.dump(_yuvarla_2(sonuc), f, ensure_ascii=False, indent=2)


def log_yaz(log, yol):
    with open(yol, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["tick", "olay", "detay"])
        for satir in log:
            if isinstance(satir, dict):
                writer.writerow([satir.get("tick", 0), satir.get("olay", ""), satir.get("detay", "")])
            else:
                writer.writerow([satir[0], satir[1], satir[2]])


def klasorden_calistir(veri_klasoru):
    seviye = seviye_oku(os.path.join(veri_klasoru, "seviye.json"))
    ayarlar = ayarlari_oku(os.path.join(veri_klasoru, "ayarlar.json"))
    dalgalar, hatali_dalgalar = dalgalari_oku(os.path.join(veri_klasoru, "dalgalar.json"), ayarlar)
    hamleler, hatali_hamleler = hamleleri_oku(os.path.join(veri_klasoru, "hamleler.txt"), seviye, ayarlar)

    sonuc, log = oyunu_oynat(
        seviye,
        ayarlar,
        dalgalar,
        hamleler,
        {"hamle": hatali_hamleler, "dalga": hatali_dalgalar},
    )
    sonuc_yaz(sonuc, os.path.join(veri_klasoru, "sonuc.json"))
    log_yaz(log, os.path.join(veri_klasoru, "log.csv"))
    return sonuc, log


if __name__ == "__main__":
    if len(sys.argv) > 1:
        klasor = sys.argv[1]
    elif os.path.exists("seviye.json"):
        klasor = "."
    else:
        klasor = os.path.dirname(os.path.abspath(__file__))

    try:
        sonuc, _ = klasorden_calistir(klasor)
    except FileNotFoundError as e:
        sys.exit(f"HATA: Dosya bulunamadi: {e.filename}")
    except json.JSONDecodeError as e:
        sys.exit(f"HATA: JSON dosyasi bozuk (satir {e.lineno}, sutun {e.colno}): {e.msg}")

    print(f"Oyun bitti: {sonuc['durum']} (tick={sonuc['tick']}, para={sonuc['para']}, cay={sonuc['cay']})")
