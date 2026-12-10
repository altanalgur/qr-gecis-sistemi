from tinydb import Query, TinyDB

# db.json dosyası oluşturulur (NoSQL doküman tabanlı yapı)
db = TinyDB("db.json")
izinliler_tablosu = db.table("izinli_kullanicilar")

# İzinli kullanıcı listesi (test için bu metinleri QR koda dönüştürebilirsin)
ornek_kullanicilar = [
    {"qr_icerik": "OGR_2025_001", "ad_soyad": "Altan Algur", "yetki": "Ogrenci"},
    {"qr_icerik": "ADMIN_01", "ad_soyad": "Lab Sorumlusu", "yetki": "Yonetici"},
]

User = Query()
for kisi in ornek_kullanicilar:
  if not izinliler_tablosu.contains(User.qr_icerik == kisi["qr_icerik"]):
    izinliler_tablosu.insert(kisi)

print("İzinli kullanıcılar veritabanına eklendi.")
print("Mevcut izinli kayıtlar:", izinliler_tablosu.all())