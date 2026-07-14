"""
Namaz Vakti Widget (mini geri sayım - v4)
--------------------------------------------
- Çok küçük, her zaman üstte kalan geri sayım widget'ı
- Üst satır: bölge adı + hangi vakte kalan (yan yana, tek satır -> düşük yükseklik)
- Alt satır: büyük geri sayım (solda) + büyük "Kıldım" checkbox'ı (sağda)
- Vakit isimleri: Sabah, Öğle, İkindi, Akşam, Yatsı
- Vaktin süresi 3'e bölünür: ilk 1/3 YEŞİL, orta 1/3 SARI, son 1/3 KIRMIZI
- Son 10 dakika kala kılınmadıysa widget yanıp söner
- "Kıldım" işaretlenince renk kalıcı yeşile döner
- İl/İlçe TEK SEFERDE (provinces + districts) çekilir, ilçe seçimi anlık
  filtreleme ile yapılır. Hata olursa GERÇEK hata mesajı gösterilir.

Gereksinimler:  pip install requests
Çalıştırmak için:  python namaz_vakti.py

SIFIRDAN BAŞLAMAK İÇİN (il/ilçe'yi tekrar sorması için):
    Şu dosyayı silin:  %APPDATA%\\NamazVaktiWidget\\config.json
    (Windows'ta Win+R -> %APPDATA%\\NamazVaktiWidget yazıp Enter'a basarak klasörü açabilirsiniz)
"""

import tkinter as tk
from tkinter import ttk, font as tkfont
import requests
import threading
import json
import os
import sys
import winreg
from datetime import datetime, timedelta

# ------------------ SABİTLER ------------------
VERSION = "1.0.0"
GITHUB_REPO = "efecagrisen/namaz-vakti-widget"  # GitHub kullanıcı adı/repo adı
DIYANET_API_BASE = "https://prayertimes.api.abdus.dev/api/diyanet"

BG_NEUTRAL = "#2c3440"
FG_LIGHT = "#f5f5f5"
FG_DARK = "#1e1e1e"
FG_MUTED = "#9aa5b1"
COLOR_GREEN = "#27ae60"
COLOR_YELLOW = "#f1c40f"
COLOR_RED = "#e74c3c"
COLOR_RED_DIM = "#7a2418"

PRAYER_SIRASI = ["Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"]
VAKIT_ISIMLERI = {
    "Fajr": "Sabah",
    "Dhuhr": "Öğle",
    "Asr": "İkindi",
    "Maghrib": "Akşam",
    "Isha": "Yatsı",
}

BLINK_ESIGI_SN = 10 * 60  # son 10 dakika


def config_path():
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    folder = os.path.join(base, "NamazVaktiWidget")
    os.makedirs(folder, exist_ok=True)
    return os.path.join(folder, "config.json")


def load_config():
    path = config_path()
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return None
    return None


def save_config(il, ilce, location_id=None):
    config = {"il": il, "ilce": ilce}
    if location_id:
        config["location_id"] = location_id
    with open(config_path(), "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False)


def add_to_startup():
    """Uygulamayı Windows başlangıcına ekler."""
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_SET_VALUE)
        winreg.SetValueEx(key, "NamazVaktiWidget", 0, winreg.REG_SZ, f'"{os.path.abspath(sys.argv[0])}"')
        winreg.CloseKey(key)
    except Exception:
        pass


def check_for_updates():
    """GitHub releases'tan yeni sürüm kontrolü yapar."""
    try:
        url = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        latest_version = data["tag_name"].lstrip("v")
        
        if latest_version != VERSION:
            return {
                "has_update": True,
                "latest_version": latest_version,
                "download_url": data["html_url"],
                "release_notes": data.get("body", "")
            }
        return {"has_update": False}
    except Exception:
        return {"has_update": False, "error": True}


# ==================================================================
# İL / İLÇE SEÇİM PENCERESİ (serbest yazım YOK, sadece seçim)
# ==================================================================
class LocationDialog:
    def __init__(self, root, on_saved, mevcut_il="", mevcut_ilce=""):
        self.root = root
        self.on_saved = on_saved
        self.locations = []  # [{id, country, city, region}]

        self.top = tk.Toplevel(root)
        self.top.title("Konum Seç")
        self.top.geometry("300x280+120+120")
        self.top.configure(bg=BG_NEUTRAL)
        self.top.attributes("-topmost", True)
        self.top.resizable(False, False)

        label_font = tkfont.Font(family="Segoe UI", size=10)

        tk.Label(self.top, text="🕌 Namaz Vakti Widget", fg="#8be9fd", bg=BG_NEUTRAL,
                 font=tkfont.Font(family="Segoe UI", size=12, weight="bold")).pack(pady=(14, 10))

        tk.Label(self.top, text="İl:", fg=FG_LIGHT, bg=BG_NEUTRAL, font=label_font).pack()
        self.il_combo = ttk.Combobox(self.top, state="disabled", font=label_font, width=26)
        self.il_combo.pack(pady=(0, 8))
        self.il_combo.bind("<<ComboboxSelected>>", self._il_secildi)

        tk.Label(self.top, text="İlçe:", fg=FG_LIGHT, bg=BG_NEUTRAL, font=label_font).pack()
        self.ilce_combo = ttk.Combobox(self.top, state="disabled", font=label_font, width=26)
        self.ilce_combo.pack(pady=(0, 10))

        self.durum_label = tk.Label(self.top, text="Veriler yükleniyor...", fg="#bdbdbd",
                                     bg=BG_NEUTRAL, font=("Segoe UI", 8), wraplength=260, justify="center")
        self.durum_label.pack()

        self.kaydet_btn = tk.Button(self.top, text="Kaydet", command=self._kaydet, bg="#8be9fd",
                                     fg="#1e1e2e", font=label_font, relief="flat", padx=10, pady=4,
                                     state="disabled")
        self.kaydet_btn.pack(pady=8)

        self._mevcut_il = mevcut_il
        self._mevcut_ilce = mevcut_ilce
        self._retry_btn = None

        threading.Thread(target=self._verileri_yukle, daemon=True).start()

    # ---------------- API ----------------
    def _verileri_yukle(self):
        """Diyanet API'sinden Türkiye'nin tüm lokasyonlarını çeker."""
        try:
            resp = requests.get(f"{DIYANET_API_BASE}/search?q=türkiye", timeout=20)
            resp.raise_for_status()
            self.locations = resp.json()
            self.root.after(0, self._formu_doldur)
        except Exception as e:
            hata_metni = f"{type(e).__name__}: {e}"
            self.root.after(0, lambda: self._hata_goster(
                f"Liste alınamadı:\n{hata_metni}",
                self._verileri_yukle
            ))

    def _formu_doldur(self):
        # Benzersiz illeri çıkar
        iller = sorted(set(loc["city"] for loc in self.locations if loc["country"] == "TÜRKİYE"))
        self.il_combo["values"] = iller
        self.il_combo.config(state="readonly")
        self.durum_label.config(text="")
        if self._retry_btn:
            self._retry_btn.destroy()
            self._retry_btn = None

        if self._mevcut_il and self._mevcut_il in iller:
            self.il_combo.set(self._mevcut_il)
            self._ilceleri_doldur(secili_il_adi=self._mevcut_il, onceki_ilce=self._mevcut_ilce)

    def _il_secildi(self, event):
        self._ilceleri_doldur(secili_il_adi=self.il_combo.get())

    def _ilceleri_doldur(self, secili_il_adi, onceki_ilce=None):
        # Seçili il için ilçeleri filtrele
        secili_ilceler = [loc for loc in self.locations 
                          if loc["country"] == "TÜRKİYE" and loc["city"] == secili_il_adi]
        isimler = sorted(set(loc["region"] for loc in secili_ilceler))
        self.ilce_combo["values"] = isimler
        self.ilce_combo.config(state="readonly")
        self.ilce_combo.set("")
        if onceki_ilce and onceki_ilce in isimler:
            self.ilce_combo.set(onceki_ilce)
        self.kaydet_btn.config(state="normal" if isimler else "disabled")
        if not isimler:
            self.durum_label.config(text="Bu il için ilçe bulunamadı.")

    def _hata_goster(self, mesaj, tekrar_fonksiyonu):
        self.durum_label.config(text=mesaj, fg=COLOR_RED)
        if self._retry_btn:
            self._retry_btn.destroy()
        self._retry_btn = tk.Button(
            self.top, text="Tekrar Dene",
            command=lambda: [self._retry_btn.destroy(), self.durum_label.config(text="Yükleniyor...", fg="#bdbdbd"),
                              threading.Thread(target=tekrar_fonksiyonu, daemon=True).start()],
            bg="#8be9fd", fg="#1e1e2e", relief="flat"
        )
        self._retry_btn.pack()

    def _kaydet(self):
        il = self.il_combo.get().strip()
        ilce = self.ilce_combo.get().strip()
        if not il or not ilce:
            return
        # location_id'yi bul
        loc = next((l for l in self.locations 
                    if l["country"] == "TÜRKİYE" and l["city"] == il and l["region"] == ilce), None)
        if not loc:
            return
        save_config(il, ilce, loc["id"])
        self.top.destroy()
        self.on_saved(il, ilce, loc["id"])


# ==================================================================
# ANA MİNİ WIDGET
# ==================================================================
class NamazVaktiApp:
    def __init__(self, root, il, ilce, location_id):
        self.root = root
        self.il = il
        self.ilce = ilce
        self.location_id = location_id

        self.gunluk_vakitler = {}
        self.yarin_imsak = None
        self.last_fetch_date = None

        self.prayed_state = {}
        self.current_window_key = None
        self.blink_on = False
        self.update_checked = False

        self.root.title("Namaz Vakti")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.configure(bg=BG_NEUTRAL)
        self.root.geometry("225x58+80+80")
        self.root.attributes("-alpha", 0.95)

        self._build_ui()
        self._make_draggable()

        threading.Thread(target=self.fetch_vakitler, daemon=True).start()
        self.root.after(500, self.tick)

    # ---------------- UI ----------------
    def _build_ui(self):
        big_font = tkfont.Font(family="Segoe UI", size=15, weight="bold")
        tiny_font = tkfont.Font(family="Segoe UI", size=7)
        icon_font = tkfont.Font(family="Segoe UI", size=7)
        check_font = tkfont.Font(family="Segoe UI", size=11, weight="bold")

        # -- Üst satır: bölge adı + "X'e kalan" yan yana (yükseklikten tasarruf) --
        self.top_bar = tk.Frame(self.root, bg=BG_NEUTRAL, height=15)
        self.top_bar.pack(fill="x")
        self.top_bar.pack_propagate(False)

        self.drag_handle = tk.Label(self.top_bar, text="⠿", fg="#666", bg=BG_NEUTRAL, font=icon_font)
        self.drag_handle.pack(side="left", padx=(3, 2))

        self.bolge_label = tk.Label(self.top_bar, text="", fg=FG_MUTED, bg=BG_NEUTRAL, font=tiny_font)
        self.bolge_label.pack(side="left")

        self.ayrac_label = tk.Label(self.top_bar, text=" · ", fg="#556", bg=BG_NEUTRAL, font=tiny_font)
        self.ayrac_label.pack(side="left")

        self.vakit_label = tk.Label(self.top_bar, text="Yükleniyor...", fg=FG_MUTED, bg=BG_NEUTRAL, font=tiny_font)
        self.vakit_label.pack(side="left")

        self.close_btn = tk.Label(self.top_bar, text="✕", fg="#aaa", bg=BG_NEUTRAL, font=icon_font, cursor="hand2")
        self.settings_btn = tk.Label(self.top_bar, text="⚙", fg="#aaa", bg=BG_NEUTRAL, font=icon_font, cursor="hand2")
        self.close_btn.bind("<Button-1>", lambda e: self.root.destroy())
        self.settings_btn.bind("<Button-1>", lambda e: self._open_settings())

        for w in (self.root, self.top_bar, self.drag_handle, self.bolge_label, self.vakit_label):
            w.bind("<Enter>", self._show_icons)
            w.bind("<Leave>", self._hide_icons)

        # -- Alt gövde (renkli alan): solda büyük sayaç, sağda büyük checkbox --
        self.body = tk.Frame(self.root, bg=BG_NEUTRAL, highlightbackground="black", highlightthickness=2)
        self.body.pack(fill="both", expand=True, padx=5, pady=2)

        self.sayac_label = tk.Label(self.body, text="--:--:--", fg=FG_LIGHT, bg=BG_NEUTRAL, font=big_font)
        self.sayac_label.pack(side="left", padx=(10, 4), expand=True)

        self.kildim_var = tk.BooleanVar(value=False)
        self.kildim_check = tk.Checkbutton(
            self.body, variable=self.kildim_var, command=self._kildim_degisti,
            bg=BG_NEUTRAL, activebackground=BG_NEUTRAL, highlightthickness=0, bd=0,
            padx=0, pady=0, indicatoron=True
        )
        try:
            self.kildim_check.config(indicatordiameter=20)
        except tk.TclError:
            pass
        self.kildim_label = tk.Label(self.body, text="Kıldım", fg=FG_LIGHT, bg=BG_NEUTRAL, font=check_font)

        self.kildim_check.pack(side="left", padx=(2, 3))
        self.kildim_label.pack(side="left", padx=(0, 10))

    def _show_icons(self, event=None):
        self.close_btn.place(in_=self.top_bar, relx=1.0, rely=0.5, anchor="e", x=-2)
        self.settings_btn.place(in_=self.top_bar, relx=1.0, rely=0.5, anchor="e", x=-14)

    def _hide_icons(self, event=None):
        self.close_btn.place_forget()
        self.settings_btn.place_forget()

    def _make_draggable(self):
        def start_move(event):
            self.root._drag_x = event.x
            self.root._drag_y = event.y

        def do_move(event):
            x = self.root.winfo_pointerx() - self.root._drag_x
            y = self.root.winfo_pointery() - self.root._drag_y
            self.root.geometry(f"+{x}+{y}")

        for w in (self.top_bar, self.drag_handle, self.bolge_label, self.vakit_label, self.sayac_label):
            w.bind("<Button-1>", start_move)
            w.bind("<B1-Motion>", do_move)

    def _open_settings(self):
        LocationDialog(self.root, self._konum_degisti, self.il, self.ilce)

    def _konum_degisti(self, il, ilce, location_id):
        self.il = il
        self.ilce = ilce
        self.location_id = location_id
        self.bolge_label.config(text=f"{ilce}/{il}")
        threading.Thread(target=self.fetch_vakitler, daemon=True).start()

    def _kildim_degisti(self):
        if self.current_window_key:
            self.prayed_state[self.current_window_key] = self.kildim_var.get()

    # ---------------- VERİ ----------------
    def fetch_vakitler(self):
        try:
            bugun = datetime.now()
            yarin = bugun + timedelta(days=1)

            timings_bugun = self._diyanet_cek(bugun)
            timings_yarin = self._diyanet_cek(yarin)

            gunluk = {}
            for v in PRAYER_SIRASI:
                saat_str = timings_bugun[v.lower()]
                saat, dakika = map(int, saat_str.split(":"))
                gunluk[v] = bugun.replace(hour=saat, minute=dakika, second=0, microsecond=0)

            yarin_imsak_str = timings_yarin["fajr"]
            saat, dakika = map(int, yarin_imsak_str.split(":"))
            yarin_imsak = yarin.replace(hour=saat, minute=dakika, second=0, microsecond=0)

            self.gunluk_vakitler = gunluk
            self.yarin_imsak = yarin_imsak
            self.last_fetch_date = bugun.date()
            self.root.after(0, self._veri_hazir)
        except Exception:
            self.root.after(0, self._veri_hatasi)

    def _diyanet_cek(self, tarih):
        params = {"location_id": self.location_id}
        resp = requests.get(f"{DIYANET_API_BASE}/prayertimes", params=params, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        # Tarihe uygun vakitleri bul
        tarih_str = tarih.strftime("%Y-%m-%d")
        for entry in data:
            if entry["date"].startswith(tarih_str):
                return entry
        raise ValueError(f"{tarih_str} için vakit bulunamadı")

    def _veri_hazir(self):
        self.bolge_label.config(text=f"{self.ilce}/{self.il}")

    def _veri_hatasi(self):
        self.vakit_label.config(text="Bağlantı hatası")
        self.sayac_label.config(text="--:--:--")

    # ---------------- HESAPLAMA ----------------
    def _olay_dizisi(self):
        if not self.gunluk_vakitler or not self.yarin_imsak:
            return []
        olaylar = [(v, self.gunluk_vakitler[v]) for v in PRAYER_SIRASI]
        olaylar.append(("Fajr", self.yarin_imsak))
        return olaylar

    def _aktif_pencereyi_bul(self):
        olaylar = self._olay_dizisi()
        if not olaylar:
            return None
        now = datetime.now()
        for i in range(len(olaylar) - 1):
            baslangic_adi, baslangic_zamani = olaylar[i]
            _, bitis_zamani = olaylar[i + 1]
            if baslangic_zamani <= now < bitis_zamani:
                sonraki_adi, sonraki_zamani = olaylar[i + 1]
                return {
                    "current_name": baslangic_adi,
                    "current_start": baslangic_zamani,
                    "next_name": sonraki_adi,
                    "next_time": sonraki_zamani,
                }
        return None

    # ---------------- DÖNGÜ ----------------
    def tick(self):
        self.blink_on = not self.blink_on

        if self.last_fetch_date != datetime.now().date():
            threading.Thread(target=self.fetch_vakitler, daemon=True).start()

        # Güncelleme kontrolü (uygulama başladıktan 30 saniye sonra, bir kez)
        if not self.update_checked:
            self.update_checked = True
            threading.Thread(target=self._check_update_background, daemon=True).start()

        pencere = self._aktif_pencereyi_bul()
        if pencere:
            self._ekrani_guncelle(pencere)

        self.root.after(500, self.tick)

    def _ekrani_guncelle(self, pencere):
        now = datetime.now()
        current_name = pencere["current_name"]
        current_start = pencere["current_start"]
        next_name = pencere["next_name"]
        next_time = pencere["next_time"]

        kalan = next_time - now
        kalan_sn = max(0, int(kalan.total_seconds()))
        saat = kalan_sn // 3600
        dakika = (kalan_sn % 3600) // 60
        saniye = kalan_sn % 60
        if saat > 0:
            sayac_metni = f"{saat:02d}:{dakika:02d}:{saniye:02d}"
        else:
            sayac_metni = f"{dakika:02d}:{saniye:02d}"

        self.vakit_label.config(text=f"{VAKIT_ISIMLERI[next_name]}'e kalan")
        self.sayac_label.config(text=sayac_metni)

        pencere_anahtari = (current_start.isoformat(), current_name)
        if pencere_anahtari != self.current_window_key:
            self.current_window_key = pencere_anahtari
            self.kildim_var.set(self.prayed_state.get(pencere_anahtari, False))

        kildi_mi = self.prayed_state.get(pencere_anahtari, False)

        toplam_sn = max(1, (next_time - current_start).total_seconds())
        gecen_sn = (now - current_start).total_seconds()
        oran = gecen_sn / toplam_sn

        if kildi_mi:
            renk = COLOR_GREEN
            metin_rengi = FG_LIGHT
        elif oran < 1 / 3:
            renk = COLOR_GREEN
            metin_rengi = FG_LIGHT
        elif oran < 2 / 3:
            renk = COLOR_YELLOW
            metin_rengi = FG_DARK
        else:
            renk = COLOR_RED
            metin_rengi = FG_LIGHT

        if not kildi_mi and kalan_sn <= BLINK_ESIGI_SN:
            renk = COLOR_RED if self.blink_on else COLOR_RED_DIM
            metin_rengi = FG_LIGHT

        self._temayi_uygula(renk, metin_rengi)

    def _temayi_uygula(self, renk, metin_rengi):
        self.body.config(bg=renk, highlightbackground="black", highlightthickness=2)
        for w in (self.sayac_label, self.kildim_label):
            w.config(bg=renk, fg=metin_rengi)
        self.kildim_check.config(bg=renk, activebackground=renk)

    def _check_update_background(self):
        """Arka planda güncelleme kontrolü yapar."""
        import time
        time.sleep(30)  # 30 saniye bekle
        
        update_info = check_for_updates()
        if update_info.get("has_update"):
            self.root.after(0, lambda: self._show_update_notification(update_info))

    def _show_update_notification(self, update_info):
        """Güncelleme bildirimi gösterir."""
        notif = tk.Toplevel(self.root)
        notif.title("Güncelleme Mevcut")
        notif.geometry("400x250+200+200")
        notif.configure(bg=BG_NEUTRAL)
        notif.attributes("-topmost", True)
        notif.resizable(False, False)

        tk.Label(notif, text="🔄 Yeni Sürüm Mevcut!", fg="#8be9fd", bg=BG_NEUTRAL,
                 font=tkfont.Font(family="Segoe UI", size=14, weight="bold")).pack(pady=(15, 10))

        tk.Label(notif, text=f"Mevcut: v{VERSION}", fg=FG_LIGHT, bg=BG_NEUTRAL,
                 font=tkfont.Font(family="Segoe UI", size=10)).pack()

        tk.Label(notif, text=f"Yeni: v{update_info['latest_version']}", fg=COLOR_GREEN, bg=BG_NEUTRAL,
                 font=tkfont.Font(family="Segoe UI", size=12, weight="bold")).pack(pady=(5, 15))

        tk.Label(notif, text="İndirmek için aşağıdaki butona tıklayın:", fg=FG_MUTED, bg=BG_NEUTRAL,
                 font=tkfont.Font(family="Segoe UI", size=9)).pack(pady=(0, 5))

        btn = tk.Button(notif, text="🚀 İndir", command=lambda: self._open_download_url(update_info['download_url']),
                        bg=COLOR_GREEN, fg=FG_LIGHT, font=tkfont.Font(family="Segoe UI", size=10, weight="bold"),
                        relief="flat", padx=20, pady=8, cursor="hand2")
        btn.pack(pady=10)

        close_btn = tk.Button(notif, text="Daha Sonra", command=notif.destroy,
                              bg="#555", fg=FG_LIGHT, font=tkfont.Font(family="Segoe UI", size=9),
                              relief="flat", padx=15, pady=5, cursor="hand2")
        close_btn.pack(pady=(0, 15))

    def _open_download_url(self, url):
        """İndirme sayfasını tarayıcıda açar."""
        import webbrowser
        webbrowser.open(url)


def main():
    root = tk.Tk()
    root.withdraw()

    cfg = load_config()

    def baslat(il, ilce, location_id=None):
        root.deiconify()
        NamazVaktiApp(root, il, ilce, location_id)
        add_to_startup()

    if cfg and cfg.get("il") and cfg.get("ilce"):
        location_id = cfg.get("location_id")
        if location_id:
            baslat(cfg["il"], cfg["ilce"], location_id)
        else:
            # Eski config - location_id yok, yeniden seçim yap
            LocationDialog(root, baslat, cfg["il"], cfg["ilce"])
    else:
        LocationDialog(root, baslat)

    root.mainloop()


if __name__ == "__main__":
    main()
