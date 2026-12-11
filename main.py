from datetime import datetime
import os
import time
import cv2
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait
from tinydb import Query, TinyDB
from seri_baglanti import STM32SeriBaglanti

# ==========================================
# EGE DERS & SSO AYARLARI
# ==========================================
EGE_DERS_URL = "https://egeders.ege.edu.tr/login/index.php"
OGRENCI_KULLANICI_ADI = "OGRENCI_NUMARAN"
EGE_SIFRE = "SIFREN"

BAUD_RATE = 115200
BEKLEME_SURESI = 10.0

stm32 = STM32SeriBaglanti(baudrate=BAUD_RATE, timeout=1.0)
if stm32.baglan():
    print(f"[INFO] STM32 seri portu bulundu ve baglanildi: {stm32.port}")
else:
    print("[INFO] Su an bagli STM32/COM portu bulunamadi.")


def stm32_komut_gonder(komut: str):
    yanit = stm32.komut_gonder(komut)
    if yanit is not None:
        print(f"[STM32] '{komut}' gonderildi ({stm32.port}) -> Yanit: {yanit}")
    else:
        print(f"[STM32] '{komut}' gonderilemedi (port bagli degil).")


aktif_tarayici = None


def ege_ders_giris_yap():
    """Ege Ders'i acar, SSO ekraninda bilgileri doldurup #login-submit butonuna basar."""
    global aktif_tarayici
    try:
        options = webdriver.ChromeOptions()
        options.add_experimental_option("detach", True)
        options.add_argument("--start-maximized")

        aktif_tarayici = webdriver.Chrome(options=options)
        aktif_tarayici.get(EGE_DERS_URL)
        wait = WebDriverWait(aktif_tarayici, 15)

        # Ege Ders giris sayfasindaki SSO / Ege Kimlik yonlendirme linkine tikla
        try:
            sso_link = WebDriverWait(aktif_tarayici, 4).until(
                EC.element_to_be_clickable(
                    (
                        By.XPATH,
                        "//a[contains(@href, 'kimlik.ege.edu.tr') or contains(@href, 'auth/saml') or contains(text(), 'Ege Kimlik') or contains(text(), 'Tek Şifre')]",
                    )
                )
            )
            sso_link.click()
        except Exception:
            pass

        # kimlik.ege.edu.tr SSO sayfasindaki elementleri bekle
        kullanici_kutusu = wait.until(EC.visibility_of_element_located((By.ID, "username")))
        sifre_kutusu = aktif_tarayici.find_element(By.ID, "password")
        giris_butonu = aktif_tarayici.find_element(By.ID, "login-submit")

        # Domain secimini ogrenci.ege.edu.tr olarak garantile
        try:
            domain_select = Select(aktif_tarayici.find_element(By.ID, "Input_Domain"))
            domain_select.select_by_value("ogrenci.ege.edu.tr")
        except Exception:
            pass

        kullanici_kutusu.clear()
        kullanici_kutusu.send_keys(OGRENCI_KULLANICI_ADI)

        sifre_kutusu.clear()
        sifre_kutusu.send_keys(EGE_SIFRE)

        # Dogrudan id="login-submit" butonuna tikla
        aktif_tarayici.execute_script("arguments[0].click();", giris_butonu)
        print("[WEB] Ege SSO giris bilgileri girildi ve 'Giris' (#login-submit) butonuna basildi.")

    except Exception as e:
        print(f"[WEB HATA] Giris sirasinda hata: {e}")


# --- NoSQL Veritabani (TinyDB) ---
db = TinyDB("db.json")
izinliler_tablosu = db.table("izinli_kullanicilar")
kayitlar_tablosu = db.table("giris_kayitlari")
User = Query()

if len(izinliler_tablosu) == 0:
    izinliler_tablosu.insert({"qr_icerik": "IZINLI_KULLANICI_01", "ad_soyad": "Test Kullanicisi"})
    print("[DB INFO] Test icin 'IZINLI_KULLANICI_01' kaydi db.json icine eklendi.")


def log_kaydet(qr_veri: str, durum: str, kisi_adi: str):
    kayit = {
        "qr_icerik": qr_veri,
        "kisi_adi": kisi_adi,
        "durum": durum,
        "tarih_saat": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    kayitlar_tablosu.insert(kayit)
    print(f"[DB KAYIT] {kayit}")


# --- Kamera ve QR Dedektoru ---
cap = cv2.VideoCapture(0)
qr_detector = cv2.QRCodeDetector()

son_okunan_qr = None
son_okuma_zamani = 0.0

if not cap.isOpened():
    print("[HATA] Kamera acilamadi.")
    stm32.kapat()
    exit()

print("[INFO] Sistem calisiyor. Cikmak icin 'q' tusuna basin.")

try:
    while True:
        ret, frame = cap.read()
        if not ret:
            print("[HATA] Kameradan goruntu alinamadi.")
            break

        veri, points, _ = qr_detector.detectAndDecode(frame)
        mesaj = "QR Kod Bekleniyor..."
        renk = (255, 255, 0)

        if points is not None:
            pts = points.astype(int).reshape(-1, 2)
            for i in range(len(pts)):
                cv2.line(
                    frame,
                    tuple(pts[i]),
                    tuple(pts[(i + 1) % len(pts)]),
                    (0, 255, 255),
                    2,
                )

        if veri:
            simdi = time.time()
            if veri != son_okunan_qr or (simdi - son_okuma_zamani) > BEKLEME_SURESI:
                son_okunan_qr = veri
                son_okuma_zamani = simdi

                eslesen = izinliler_tablosu.get(User.qr_icerik == veri)
                if eslesen:
                    kisi_adi = eslesen.get("ad_soyad", "Bilinmeyen")
                    mesaj = f"IZINLI: {kisi_adi} -> Giris Yapiliyor"
                    renk = (0, 255, 0)
                    log_kaydet(veri, "IZINLI", kisi_adi)
                    stm32_komut_gonder("1")
                    ege_ders_giris_yap()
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

        cv2.putText(frame, mesaj, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, renk, 2)
        cv2.imshow("QR Gecis Kontrol", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
finally:
    cap.release()
    cv2.destroyAllWindows()
    stm32.kapat()