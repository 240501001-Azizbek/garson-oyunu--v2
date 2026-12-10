#arasınav = float(input("Arasınav notunu giriniz: "))
#kisa_sinav = float(input("Kısa sınav notunu giriniz: "))
#donem_sonu = float(input("Dönem sonu sınav notunu giriniz: "))

#not_ortalamasi = arasınav * 0.20 + kisa_sinav * 0.40 + donem_sonu * 0.40

#print("Not ortalamanız:", not_ortalamasi)





#yumurta_sayisi = int(input("Toplanan yumurta sayısını giriniz: "))

#koli = yumurta_sayisi // 30
#acikta_yumurta = yumurta_sayisi % 30

#print("Dolan koli sayısı:", koli)
#print("Açıkta kalan yumurta sayısı:", acikta_yumurta)

#ad = input("Adınızı giriniz: ").strip()
#soyad = input("Soyadınızı giriniz: ").strip()

#kullanici_adi = (ad[0] + soyad).lower()

#print("Kullanıcı adınız:", kullanici_adi)

#plaka = input("Plakayı (41 ABC 123 biçiminde) giriniz: ")

#ilk_kod = plaka[:2]
#harf_grubu = plaka[3:6]
#sayi_grubu = plaka[-3:]

#print("İlk kod:", ilk_kod)
#print("Harf grubu:", harf_grubu)
#print("Sayı grubu:", sayi_grubu)
 
#kelime = str(input("Bir kelime giriniz: "))

#print("Kelimenin ilk harfi:", kelime[::-1])


#kisi_sayisi = int(input("Asansöre binecek kişi sayısını giriniz: "))
#toplam_yuk = kisi_sayisi * 75

#if toplam_yuk > 630:
    #print(f"Asansör kapasitesi aşıldı! Yük:", toplam_yuk, "kg")
#else:
    #print(f"Asansör yükü uygun:", toplam_yuk, "kg")

ortalama = float(input("Ortalamanızı giriniz: "))

if ortalama < 0 or ortalama > 100:
    print("Not 0 ile 100 arasında olmalıdır.")
elif ortalama >= 90:
    print("Harf notunuz: AA")
elif ortalama >= 85:
    print("Harf notunuz: BA")
elif ortalama >= 80:
    print("Harf notunuz: BB")
elif ortalama >= 75:
    print("Harf notunuz: CB")
elif ortalama >= 70:
    print("Harf notunuz: CC")
elif ortalama >= 65:
    print("Harf notunuz: DC")
elif ortalama >= 60:
    print("Harf notunuz: DD")
elif ortalama >= 50:
    print("Harf notunuz: FD")
else:
    print("Harf notunuz: FF")

#cevap =input ("Küphaneye üye misiniz? (E/H): ").strip().upper()
#uye = cevap == "E"
#geciken =int(input("Geciken kitap sayısını giriniz: "))

#if uye:  geciken == 0:
#print("Kitapları zamanında teslim ettiniz. Teşekkür ederiz.")
#elif not uye:
    #print("Üye değilsiniz. Lütfen üye olunuz.")
#elif uye and geciken > 0:
          #print(f"{geciken} kitap geciktirdiniz. Lütfen kitapları zamanında teslim ediniz.")  
x=str(7)
y=int(7)
z=float(7)

print(x)
print(y)
print(z)


sonuc = 14 % 4 + 2 ** 3 * (8 // 3)