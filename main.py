from datetime import datetime
import time
import cv2
from tinydb import Query, TinyDB

# STM32 kartı elindeyken True yap; kart bağlı değilken test için False tut
STM32_AKTIF = False
SERI_PORT = "COM3"  # Aygıt Yöneticisi'nden STM32'nin COM portunu kontrol et
BAUD_RATE = 115200
BEKLEME_SURESI = 3.0  # Aynı QR kodun tekrar işlenmesi için bekleme süresi (saniye)

# --- Seri Port Bağlantısı ---
ser = None
if STM32_AKTIF:
  import serial

  try:
    ser = serial.Serial(SERI_PORT, BAUD_RATE, timeout=1)
    time.sleep(2)
    print(f"[INFO] {SERI_PORT} portuna bağlanıldı.")
  except serial.SerialException as e:
    print(f"[HATA] Seri port açılamadı: {e}")
    STM32_AKTIF = False


def stm32_komut_gonder(komut: str):
  """STM32'ye tek karakterlik komut ('1' veya '0') gönderir."""
  print(f"[STM32] Komut gönderildi: '{komut}'")
  if STM32_AKTIF and ser and ser.is_open:
    ser.write(komut.encode("utf-8"))


# --- NoSQL Veritabanı (TinyDB) ---
db = TinyDB("db.json")
izinliler_tablosu = db.table("izinli_kullanicilar")
kayitlar_tablosu = db.table("giris_kayitlari")
User = Query()


def log_kaydet(qr_veri: str, durum: str, kisi_adi: str):
  """Giriş denemesini zaman damgasıyla NoSQL veritabanına kaydeder."""
  kayit = {
      "qr_icerik": qr_veri,
      "kisi_adi": kisi_adi,
      "durum": durum,  # "IZINLI" veya "IZINSIZ"
      "tarih_saat": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
  }
  kayitlar_tablosu.insert(kayit)
  print(f"[DB KAYIT] {kayit}")


# --- Kamera ve QR Dedektörü ---
cap = cv2.VideoCapture(0)  # 0: varsayılan kamera
qr_detector = cv2.QRCodeDetector()

son_okunan_qr = None
son_okuma_zamani = 0.0

if not cap.isOpened():
  print("[HATA] Kamera açılamadı.")
  exit()

print("[INFO] Sistem çalışıyor. Çıkmak için 'q' tuşuna basın.")

while True:
  ret, frame = cap.read()
  if not ret:
    print("[HATA] Kameradan görüntü alınamadı.")
    break

  veri, points, _ = qr_detector.detectAndDecode(frame)
  mesaj = "QR Kod Bekleniyor..."
  renk = (255, 255, 0)

  if points is not None:
    pts = points.astype(int).reshape(-1, 2)
    for i in range(len(pts)):
      cv2.line(
          frame, tuple(pts[i]), tuple(pts[(i + 1) % len(pts)]), (0, 255, 255), 2
      )

  if veri:
    simdi = time.time()
    if veri != son_okunan_qr or (simdi - son_okuma_zamani) > BEKLEME_SURESI:
      son_okunan_qr = veri
      son_okuma_zamani = simdi

      eslesen = izinliler_tablosu.get(User.qr_icerik == veri)
      if eslesen:
        kisi_adi = eslesen.get("ad_soyad", "Bilinmeyen")
        mesaj = f"IZINLI: {kisi_adi}"
        renk = (0, 255, 0)
        log_kaydet(veri, "IZINLI", kisi_adi)
        stm32_komut_gonder("1")
      else:
        mesaj = f"IZINSIZ: {veri}"
        renk = (0, 0, 255)
        log_kaydet(veri, "IZINSIZ", "Tanimsiz")
        stm32_komut_gonder("0")
    else:
      eslesen = izinliler_tablosu.get(User.qr_icerik == veri)
      if eslesen:
        mesaj = f"IZINLI: {eslesen.get('ad_soyad', '')}"
        renk = (0, 255, 0)
      else:
        mesaj = f"IZINSIZ: {veri}"
        renk = (0, 0, 255)

  cv2.putText(frame, mesaj, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.9, renk, 2)
  cv2.imshow("QR Gecis Kontrol", frame)

  if cv2.waitKey(1) & 0xFF == ord("q"):
    break

cap.release()
cv2.destroyAllWindows()
if ser and ser.is_open:
  ser.close()