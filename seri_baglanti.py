import time
import serial
from serial.tools import list_ports


class STM32SeriBaglanti:
    def __init__(self, baudrate=115200, timeout=1.0):
        self.baudrate = baudrate
        self.timeout = timeout
        self.port = None
        self.ser = None

    def port_bul(self):
        """STM32 / ST-LINK / USB seri portunu otomatik bulur."""
        portlar = list(list_ports.comports())
        if not portlar:
            return None

        # Oncelikle ST-LINK / STM32 / VCP ifadelerini ara
        oncelikli_anahtarlar = ("stlink", "st-link", "stm32", "vcp", "virtual com")
        for p in portlar:
            bilgi = f"{p.device} {p.description or ''} {p.manufacturer or ''}".lower()
            if any(k in bilgi for k in oncelikli_anahtarlar):
                return p.device

        # Genel USB seri cihaz varsa onu sec
        for p in portlar:
            bilgi = f"{p.device} {p.description or ''} {p.hwid or ''}".lower()
            if "usb" in bilgi or "serial" in bilgi or "uart" in bilgi:
                return p.device

        # Tek bir COM portu varsa onu dondur
        if len(portlar) == 1:
            return portlar[0].device

        return None

    def baglan(self):
        if self.ser is not None and self.ser.is_open:
            return True

        bulunan_port = self.port_bul()
        if not bulunan_port:
            self.port = None
            return False

        try:
            self.ser = serial.Serial(
                port=bulunan_port,
                baudrate=self.baudrate,
                timeout=self.timeout,
                write_timeout=self.timeout,
            )
            self.port = bulunan_port
            # Bazi kartlarda seri baglanti acilinca kisa bir bekleme iyi gelir
            time.sleep(0.2)
            return True
        except serial.SerialException as e:
            print(f"[UYARI] {bulunan_port} acilamadi: {e}")
            self.kapat()
            return False

    def komut_gonder(self, komut="OPEN"):
        """Gecerli QR kodda STM32'ye satir sonuyla (\\n) komut gonderir."""
        if not self.baglan():
            print("[STM32] Bagli seri port bulunamadi; komut gonderilemedi.")
            return None

        try:
            mesaj = f"{komut.strip()}\n".encode("utf-8")
            self.ser.reset_input_buffer()
            self.ser.write(mesaj)
            self.ser.flush()

            yanit = self.ser.readline().decode("utf-8", errors="ignore").strip()
            return yanit if yanit else "GONDERILDI"
        except serial.SerialException as e:
            print(f"[STM32] Yazma/okuma hatasi ({self.port}): {e}")
            self.kapat()
            return None

    def kapat(self):
        if self.ser is not None:
            try:
                if self.ser.is_open:
                    self.ser.close()
            except serial.SerialException:
                pass
        self.ser = None
        self.port = None