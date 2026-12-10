import ast
import importlib.util
import io
import json
import os
import re
import shutil
import sys
import tempfile
import threading
import zipfile

ZAMAN_ASIMI = 5  # saniye / test
EKRAN = sys.stdout  # öğrenci kodunun print'leri yutulur, sonuçlar buraya yazılır
DOSYALAR = (("seviye", "seviye.json"), ("ayarlar", "ayarlar.json"),
            ("dalgalar", "dalgalar.json"), ("hamleler", "hamleler.txt"))
BOLUMLER = ("seviye", "ayarlar", "dalgalar", "hamleler", "beklenen")
HATA_ALANLARI = ("hatali_hamleler", "hatali_dalgalar")
YASAKLI = re.compile(r"(?:^|[;:])[ \t]*(?:import[ \t]+(?:[\w.]+(?:[ \t]+as[ \t]+\w+)?[ \t]*,[ \t]*)*(?:bge|bpy)\b"
                     r"|from[ \t]+(?:bge|bpy)\b)", re.MULTILINE)  # ast ayrıştırılamazsa yedek


def _yasakli_mi(kaynak):
    """bge/bpy import eden kod mu? (ast; sözdizimi hatalıysa regex yedeği)"""
    def yasakli_ad(ad):
        return ad in ("bge", "bpy") or ad.startswith(("bge.", "bpy."))
    try:
        agac = ast.parse(kaynak)
    except (SyntaxError, ValueError):
        return bool(YASAKLI.search(kaynak))
    for d in ast.walk(agac):
        if isinstance(d, ast.Import) and any(yasakli_ad(a.name) for a in d.names):
            return True
        if isinstance(d, ast.ImportFrom) and d.level == 0 and d.module and yasakli_ad(d.module):
            return True
    return False


def _normalle(metin):
    """Sondaki boş satırlar atılır; klasör ve .txt paketleri aynı içeriği verir."""
    satirlar = metin.splitlines()
    while satirlar and not satirlar[-1].strip():
        satirlar.pop()
    return "\n".join(satirlar) + ("\n" if satirlar else "")


def yaz(metin=""):
    EKRAN.write(metin + "\n")
    EKRAN.flush()


# ------------------------------------------------------------ paket okuma

def _klasorden_yukle(kok):
    testler = []
    for dizin, _, dosyalar in sorted(os.walk(kok)):
        if "beklenen.json" not in dosyalar:
            continue

        def oku(ad):
            yol = os.path.join(dizin, ad)
            if not os.path.exists(yol):
                return ""
            with open(yol, encoding="utf-8-sig") as f:
                return _normalle(f.read())
        testler.append({
            "ad": os.path.basename(dizin),
            "aciklama": oku("aciklama.txt").strip(),
            "seviye": oku("seviye.json"),
            "ayarlar": oku("ayarlar.json"),
            "dalgalar": oku("dalgalar.json"),
            "hamleler": oku("hamleler.txt"),
            "beklenen": json.loads(oku("beklenen.json")),
        })
    testler.sort(key=lambda t: t["ad"])
    return testler


def _metinden_yukle(metin):
    testler, test, bolum = [], None, None
    baslik = re.compile(r"^=== (\S+)(?: \| (.*?))? ===$")
    ayirac = tuple("--- " + b for b in BOLUMLER)
    for satir in metin.splitlines():
        m = baslik.match(satir.rstrip())
        if m:
            test = {"ad": m.group(1), "aciklama": (m.group(2) or "").strip()}
            for b in BOLUMLER:
                test[b] = []
            testler.append(test)
            bolum = None
        elif test is not None and satir.rstrip() in ayirac:
            bolum = satir.rstrip()[4:]
        elif test is not None and bolum:
            test[bolum].append(satir)
    for t in testler:
        for b in BOLUMLER:
            t[b] = _normalle("\n".join(t[b]))
        t["beklenen"] = json.loads(t["beklenen"])
    return testler


def testleri_yukle(yol):
    if os.path.isdir(yol):
        return _klasorden_yukle(yol)
    if yol.lower().endswith(".zip"):
        hedef = tempfile.mkdtemp(prefix="paket_")
        try:
            with zipfile.ZipFile(yol) as z:
                z.extractall(hedef)
            return _klasorden_yukle(hedef)
        finally:
            shutil.rmtree(hedef, ignore_errors=True)
    if yol.lower().endswith(".txt"):
        with open(yol, encoding="utf-8-sig") as f:
            return _metinden_yukle(f.read())
    raise ValueError("Paket bir klasör, .zip veya .txt olmalı: " + yol)


# ------------------------------------------------------------ karşılaştırma

def _esit(a, b):
    """Sayılar 0,01 toleransla; liste/sözlükler özyinelemeli karşılaştırılır."""
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= 0.01
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_esit(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_esit(a[k], b[k]) for k in a)
    return a == b


def _nolar(liste):
    try:
        return [h[0] for h in liste]
    except (TypeError, IndexError, KeyError):
        return liste


def karsilastir(beklenen, bulunan):
    farklar = []
    for anahtar, b in beklenen.items():
        if anahtar not in bulunan:
            farklar.append(f"'{anahtar}' alanı sonuçta yok")
            continue
        v = bulunan[anahtar]
        if anahtar in HATA_ALANLARI:
            if _nolar(v) != _nolar(b):
                ipucu = ", ".join(f"{h[0]}: {h[1]}" for h in b if isinstance(h, list) and len(h) > 1)
                farklar.append(f"{anahtar}: beklenen numaralar {json.dumps(_nolar(b))}, "
                               f"bulunan {json.dumps(_nolar(v), default=str)}"
                               + (f"  (ipucu - beklenen nedenler: {ipucu})" if ipucu else ""))
        elif not _esit(v, b):
            farklar.append(f"{anahtar}: beklenen {json.dumps(b, ensure_ascii=False)}, "
                           f"bulunan {json.dumps(v, ensure_ascii=False, default=str)}")
    return farklar


def _testi_calistir(kur, test):
    """Fark listesi döner; boş liste = GEÇTİ."""
    klasor = tempfile.mkdtemp(prefix="test_")
    try:
        return _testi_klasorde_calistir(kur, test, klasor)
    finally:
        shutil.rmtree(klasor, ignore_errors=True)


def _testi_klasorde_calistir(kur, test, klasor):
    yollar = {}
    for ad, dosya in DOSYALAR:
        yollar[ad] = os.path.join(klasor, dosya)
        with open(yollar[ad], "w", encoding="utf-8") as f:
            f.write(test[ad])

    seviye = kur.seviye_oku(yollar["seviye"])
    ayarlar = kur.ayarlari_oku(yollar["ayarlar"])
    dalgalar, d_hata = kur.dalgalari_oku(yollar["dalgalar"], ayarlar)
    hamleler, h_hata = kur.hamleleri_oku(yollar["hamleler"], seviye, ayarlar)
    sonuc, _log = kur.oyunu_oynat(seviye, ayarlar, dalgalar, hamleler,
                                  {"hamle": h_hata, "dalga": d_hata})
    sonuc = json.loads(json.dumps(sonuc, default=list))
    if not isinstance(sonuc, dict):
        return [f"oyunu_oynat sonuç olarak sözlük döndürmeliydi, {type(sonuc).__name__} döndürdü"]
    return karsilastir(test["beklenen"], sonuc)


def _zaman_sinirli(kur, test):
    kutu = {}

    def is_parcacigi():
        try:
            kutu["farklar"] = _testi_calistir(kur, test)
        except BaseException as e:  # sys.exit() / SystemExit de bir test hatasıdır
            kutu["farklar"] = [f"program HATA verdi: {type(e).__name__}: {e}"]

    t = threading.Thread(target=is_parcacigi, daemon=True)
    t.start()
    t.join(ZAMAN_ASIMI)
    if t.is_alive():
        return [f"zaman aşımı ({ZAMAN_ASIMI} sn) - sonsuz döngü olabilir"]
    return kutu.get("farklar", ["program beklenmedik biçimde durdu"])


# ------------------------------------------------------------ ana akış

def ogrenci_modulunu_yukle(klasor):
    yol = os.path.join(klasor, "kurallar.py")
    if not os.path.exists(yol):
        raise FileNotFoundError(f"kurallar.py bulunamadı: {klasor}")
    with open(yol, encoding="utf-8-sig") as f:
        kaynak = f.read()
    if _yasakli_mi(kaynak):
        return None
    sys.path.insert(0, klasor)
    spec = importlib.util.spec_from_file_location("kurallar", yol)
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


def main(argv):
    try:
        EKRAN.reconfigure(errors="replace")
    except AttributeError:
        pass
    sys.stdout = io.StringIO()  # öğrenci kodunun ekran çıktısını gizle
    if len(argv) != 2:
        yaz("Kullanım: python test_calistir.py <paket klasörü | paket.zip | paket.txt>")
        return 2

    paket = argv[1]
    try:
        testler = testleri_yukle(paket)
    except (OSError, ValueError) as e:
        yaz(f"Paket okunamadı: {e}")
        return 2
    if not testler:
        yaz(f"Pakette test bulunamadı: {paket}")
        return 2

    try:
        kur = ogrenci_modulunu_yukle(os.getcwd())
    except BaseException as e:  # modül düzeyinde sys.exit() de yakalanır
        yaz(f"kurallar.py yüklenemedi: {type(e).__name__}: {e}")
        yaz(f"SONUÇ: 0/{len(testler)} test geçti")
        return 1
    if kur is None:
        yaz("KURAL İHLALİ: kurallar.py içinde bge/bpy import edilmiş.")
        yaz("Oyun kuralları Blender'dan bağımsız olmalı. Hiçbir test çalıştırılmadı.")
        yaz("SONUÇ: KURAL İHLALİ (bge/bpy import)")
        return 1

    yaz(f"Paket: {os.path.basename(os.path.normpath(paket))}   ({len(testler)} test)\n")
    gecen = 0
    for test in testler:
        farklar = _zaman_sinirli(kur, test)
        etiket = f"{test['ad']} {test['aciklama']}"[:44]
        if farklar:
            yaz(f"{etiket:.<46} KALDI")
            for fark in farklar:
                yaz(f"      - {fark}")
        else:
            gecen += 1
            yaz(f"{etiket:.<46} GEÇTİ")

    yaz(f"\nSONUÇ: {gecen}/{len(testler)} test geçti")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
