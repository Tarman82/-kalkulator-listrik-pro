# KALKULATOR LISTRIK - VERSI PRO - Rp 50.000 - JANGAN DIBAGI GRATIS
# Ini yang dijual. Ruangan tanpa batas, Bisa PDF, Bisa Tambah Pekerjaan Sendiri
# Kalau mau versi GRATIS, jangan pakai ini, pakai yang GRATIS tadi

import json
import os
from datetime import datetime
from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.metrics import dp
from kivy.core.window import Window

DATA_FILE = "data_kalkulator_listrik.json"
DAFTAR_FILE = "daftar_proyek.json"

def format_rp(angka):
    return f"Rp {int(angka):,}".replace(",", ".")

def tulis_pdf_sederhana(path_pdf, judul, baris_list):
    def escape_teks(s):
        s = s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        return s.encode("ascii", "ignore").decode("ascii")
    content = "BT /F1 14 Tf 50 800 Td (" + escape_teks(judul) + ") Tj ET\n"
    content += "BT /F1 10 Tf 50 775 Td\n"
    y = 775
    for baris in baris_list:
        if y < 60:
            content += "ET\nBT /F1 10 Tf 50 800 Td\n"
            y = 800
        content += "(" + escape_teks(baris[:100]) + ") Tj 0 -14 Td\n"
        y -= 14
    content += "ET\n"
    objects = []
    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objects.append(b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>")
    objects.append(b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>")
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    objects.append(("<< /Length %d >>\nstream\n" % len(content) + content + "endstream").encode("ascii", "ignore"))
    pdf_bytes = b"%PDF-1.4\n"
    offsets = []
    for i, obj in enumerate(objects, start=1):
        offsets.append(len(pdf_bytes))
        pdf_bytes += str(i).encode() + b" 0 obj\n" + obj + b"\nendobj\n"
    xref_pos = len(pdf_bytes)
    pdf_bytes += b"xref\n0 " + str(len(objects)+1).encode() + b"\n"
    pdf_bytes += b"0000000000 65535 f \n"
    for off in offsets:
        pdf_bytes += ("%010d 00000 n \n" % off).encode()
    pdf_bytes += b"trailer << /Size " + str(len(objects)+1).encode() + b" /Root 1 0 R >>\nstartxref\n" + str(xref_pos).encode() + b"\n%%EOF"
    with open(path_pdf, "wb") as f:
        f.write(pdf_bytes)

def bagikan_file_ke_android(path_file):
    try:
        from jnius import autoclass
        PythonActivity = autoclass('org.kivy.android.PythonActivity')
        Intent = autoclass('android.content.Intent')
        Uri = autoclass('android.net.Uri')
        File = autoclass('java.io.File')
        activity = PythonActivity.mActivity
        abs_path = os.path.abspath(path_file)
        file_obj = File(abs_path)
        uri = Uri.fromFile(file_obj)
        intent = Intent()
        intent.setAction(Intent.ACTION_SEND)
        intent.setType("application/pdf")
        intent.putExtra(Intent.EXTRA_STREAM, uri)
        intent.putExtra(Intent.EXTRA_SUBJECT, "Laporan Instalasi Listrik")
        intent.putExtra(Intent.EXTRA_TEXT, "Berikut laporan instalasi listriknya, silahkan dicek. Terima kasih.")
        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        chooser = Intent.createChooser(intent, "Bagikan Laporan - Pilih WA")
        activity.startActivity(chooser)
        return True
    except Exception:
        return False

DEFAULT_JASA = [
    {"nama": "Instalasi Titik Lampu", "satuan": "Titik", "harga": 75000, "qty": 0, "auto": True},
    {"nama": "Instalasi Stop Kontak", "satuan": "Titik", "harga": 85000, "qty": 0, "auto": True},
    {"nama": "Instalasi Stop Kontak AC", "satuan": "Titik", "harga": 125000, "qty": 0, "auto": True},
    {"nama": "Instalasi Kipas Gantung", "satuan": "Unit", "harga": 100000, "qty": 0, "auto": True},
    {"nama": "Jasa Pasang LED Strip", "satuan": "Meter", "harga": 60000, "qty": 0, "auto": True},
    {"nama": "Box MCB", "satuan": "Unit", "harga": 150000, "qty": 0, "auto": False},
    {"nama": "Grounding / Arde", "satuan": "Titik", "harga": 200000, "qty": 0, "auto": False},
    {"nama": "Bobok Tembok", "satuan": "Meter", "harga": 25000, "qty": 0, "auto": False},
]

class KalkulatorApp(App):
    def build(self):
        self.ruangan = []
        self.jasa = [dict(j) for j in DEFAULT_JASA]
        self.materials = []
        self.proyek_nama = ""
        self.daftar_proyek = []
        self.last_pdf_file = ""
        self.load_daftar_proyek()
        self.load_data()
        for j in self.jasa:
            if "auto" not in j:
                if "Titik Lampu" in j["nama"] or "Stop Kontak" in j["nama"] or "Kipas" in j["nama"] or "LED Strip" in j["nama"]:
                    j["auto"] = True
                else:
                    j["auto"] = False
        if not any("Kipas" in j["nama"] for j in self.jasa):
            self.jasa.insert(3, {"nama": "Instalasi Kipas Gantung", "satuan": "Unit", "harga": 100000, "qty": 0, "auto": True})
        if not any("LED Strip" in j["nama"] for j in self.jasa):
            self.jasa.insert(4, {"nama": "Jasa Pasang LED Strip", "satuan": "Meter", "harga": 60000, "qty": 0, "auto": True})
        for r in self.ruangan:
            if "kipas_gantung" not in r: r["kipas_gantung"] = 0
            if "led_strip_m" not in r: r["led_strip_m"] = 0
        self.sm = ScreenManager()
        self.screen_proyek = self.buat_screen_proyek()
        self.screen_rab = self.buat_screen_rab()
        self.screen_mat = self.buat_screen_material()
        self.screen_lap = self.buat_screen_laporan()
        self.sm.add_widget(self.screen_proyek)
        self.sm.add_widget(self.screen_rab)
        self.sm.add_widget(self.screen_mat)
        self.sm.add_widget(self.screen_lap)
        root = BoxLayout(orientation='vertical')
        root.add_widget(self.sm)
        nav = BoxLayout(size_hint_y=None, height=dp(55))
        for nama, target in [("Proyek", "proyek"), ("RAB", "rab"), ("Material", "material"), ("Laporan", "laporan")]:
            btn = Button(text=nama, background_color=(0.96, 0.62, 0.04, 1) if target=="proyek" else (0.12, 0.16, 0.23, 1))
            btn.bind(on_press=lambda inst, t=target: self.pindah(t))
            nav.add_widget(btn)
        root.add_widget(nav)
        self.nav_buttons = nav.children
        return root
    def pindah(self, target):
        self.sm.current = target
        for btn in self.nav_buttons: btn.background_color = (0.12, 0.16, 0.23, 1)
        if target == "rab": self.refresh_rab()
        if target == "laporan": self.refresh_laporan()
        if target == "material": self.refresh_material()
    def load_data(self):
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE, "r", encoding="utf-8") as f:
                    d = json.load(f)
                    self.ruangan = d.get("ruangan", [])
                    self.jasa = d.get("jasa", self.jasa)
                    self.materials = d.get("materials", [])
                    self.proyek_nama = d.get("proyek_nama", "")
            except: pass
    def save_data(self):
        try:
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                json.dump({"ruangan": self.ruangan, "jasa": self.jasa, "materials": self.materials, "proyek_nama": self.proyek_nama}, f, ensure_ascii=False, indent=2)
        except: pass
    def load_daftar_proyek(self):
        if os.path.exists(DAFTAR_FILE):
            try:
                with open(DAFTAR_FILE, "r", encoding="utf-8") as f: self.daftar_proyek = json.load(f)
            except: self.daftar_proyek = []
        else: self.daftar_proyek = []
    def save_daftar_proyek(self):
        try:
            with open(DAFTAR_FILE, "w", encoding="utf-8") as f: json.dump(self.daftar_proyek, f, ensure_ascii=False, indent=2)
        except: pass
    def hitung_total_proyek(self, ruangan):
        return sum(r.get("lampu",0) for r in ruangan), sum(r.get("stop_kontak",0) for r in ruangan), sum(r.get("stop_kontak_ac",0) for r in ruangan), sum(r.get("kabel_m",0) for r in ruangan), sum(r.get("kipas_gantung",0) for r in ruangan), sum(r.get("led_strip_m",0) for r in ruangan)
    def simpan_proyek_ke_daftar(self, inst):
        if not self.proyek_nama.strip():
            Popup(title="Nama Kosong", content=Label(text="Isi dulu Nama Proyek"), size_hint=(0.85, 0.3)).open(); return
        if len(self.ruangan)==0:
            Popup(title="Kosong", content=Label(text="Tambah ruangan dulu"), size_hint=(0.85, 0.3)).open(); return
        tot_lampu, tot_stop, tot_ac, tot_kabel, tot_kipas, tot_led = self.hitung_total_proyek(self.ruangan)
        tot_mat = sum(m["harga"]*m["qty"] for m in self.materials)
        tot_jasa = sum(j["harga"]*j["qty"] for j in self.jasa)
        data_baru = {"nama": self.proyek_nama.strip(), "tanggal": datetime.now().strftime("%d %b %Y %H:%M"), "ruangan": [dict(r) for r in self.ruangan], "materials": [dict(m) for m in self.materials], "jasa": [dict(j) for j in self.jasa], "total": tot_mat+tot_jasa, "total_lampu": tot_lampu, "total_stop": tot_stop, "total_kipas": tot_kipas, "total_led": tot_led}
        ketemu=False
        for i,p in enumerate(self.daftar_proyek):
            if p["nama"].lower()==data_baru["nama"].lower():
                self.daftar_proyek[i]=data_baru; ketemu=True; break
        if not ketemu: self.daftar_proyek.insert(0, data_baru)
        self.save_daftar_proyek()
        Popup(title="Tersimpan", content=Label(text=f"Proyek tersimpan.\nTotal: {format_rp(data_baru['total'])}"), size_hint=(0.85, 0.35)).open()
    def tampilkan_daftar_proyek(self, inst):
        box=BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(8)); box.add_widget(Label(text=f"Daftar Proyek ({len(self.daftar_proyek)})", bold=True, size_hint_y=None, height=dp(30)))
        scroll=ScrollView(); list_box=BoxLayout(orientation='vertical', spacing=dp(8), size_hint_y=None); list_box.bind(minimum_height=list_box.setter('height'))
        if len(self.daftar_proyek)==0: list_box.add_widget(Label(text="Belum ada proyek tersimpan.", halign="center", color=(0.6,0.65,0.7,1), size_hint_y=None, height=dp(60)))
        for idx,p in enumerate(self.daftar_proyek):
            card=BoxLayout(orientation='vertical', size_hint_y=None, height=dp(115), padding=dp(8), spacing=dp(4)); card.add_widget(Label(text=p["nama"], bold=True, halign="left", text_size=(Window.width*0.82,None), size_hint_y=None, height=dp(26))); card.add_widget(Label(text=f"{p.get('tanggal','')} | {len(p.get('ruangan',[]))} ruangan | Lampu {p.get('total_lampu',0)}", font_size=dp(11), color=(0.6,0.65,0.7,1), size_hint_y=None, height=dp(18))); card.add_widget(Label(text=f"Total: {format_rp(p.get('total',0))}", bold=True, color=(0.96,0.62,0.04,1), size_hint_y=None, height=dp(20)))
            row=BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(6)); b1=Button(text="BUKA / EDIT", background_color=(0.08,0.64,0.29,1), font_size=dp(12)); b1.bind(on_press=lambda x,i=idx: self.buka_proyek_lama(i,"buka")); b2=Button(text="DUPLIKAT", background_color=(0.01,0.51,0.78,1), font_size=dp(12)); b2.bind(on_press=lambda x,i=idx: self.buka_proyek_lama(i,"duplikat")); b3=Button(text="HAPUS", background_color=(0.86,0.15,0.15,1), font_size=dp(12)); b3.bind(on_press=lambda x,i=idx: self.hapus_proyek_lama(i)); row.add_widget(b1); row.add_widget(b2); row.add_widget(b3); card.add_widget(row); list_box.add_widget(card)
        scroll.add_widget(list_box); box.add_widget(scroll); btn=Button(text="TUTUP", size_hint_y=None, height=dp(45), background_color=(0.28,0.33,0.42,1)); popup=Popup(title="Daftar Proyek", content=box, size_hint=(0.95,0.9)); btn.bind(on_press=lambda x: popup.dismiss()); box.add_widget(btn); popup.open(); self.popup_daftar=popup
    def buka_proyek_lama(self, idx, mode):
        p=self.daftar_proyek[idx]
        if mode=="buka": self.proyek_nama=p["nama"]
        else: self.proyek_nama=p["nama"]+" - Copy"
        self.ruangan=[dict(r) for r in p["ruangan"]]; self.materials=[dict(m) for m in p["materials"]]; self.jasa=[dict(j) for j in p["jasa"]]
        for r in self.ruangan:
            if "kipas_gantung" not in r: r["kipas_gantung"]=0
            if "led_strip_m" not in r: r["led_strip_m"]=0
        self.input_proyek.text=self.proyek_nama; self.save_data(); self.refresh_proyek(); self.refresh_material(); self.refresh_rab()
        if hasattr(self,'popup_daftar'): self.popup_daftar.dismiss()
        Popup(title="Dibuka", content=Label(text=f"Proyek '{self.proyek_nama}' dibuka."), size_hint=(0.85,0.35)).open()
    def hapus_proyek_lama(self, idx):
        nama=self.daftar_proyek[idx]["nama"]; box=BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10)); box.add_widget(Label(text=f"Hapus '{nama}'?")); row=BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(8)); popup=Popup(title="Hapus", content=box, size_hint=(0.85,0.4)); by=Button(text="YA, HAPUS", background_color=(0.86,0.15,0.15,1)); by.bind(on_press=lambda x: self.do_hapus_proyek(idx, popup)); bb=Button(text="BATAL", background_color=(0.28,0.33,0.42,1)); bb.bind(on_press=lambda x: popup.dismiss()); row.add_widget(by); row.add_widget(bb); box.add_widget(row); popup.open()
    def do_hapus_proyek(self, idx, popup):
        nama_hapus=self.daftar_proyek[idx]["nama"]; del self.daftar_proyek[idx]; self.save_daftar_proyek(); popup.dismiss()
        if nama_hapus.lower()==self.proyek_nama.lower():
            self.ruangan=[]; self.materials=[]; self.proyek_nama=""; self.input_proyek.text=""
            for j in self.jasa: j["qty"]=0
            self.save_data(); self.refresh_proyek(); self.refresh_material(); self.refresh_rab(); self.refresh_laporan()
        if hasattr(self,'popup_daftar'): self.popup_daftar.dismiss()
        self.tampilkan_daftar_proyek(None)
    def hitung_total(self):
        tot={"saklar_tunggal":0,"saklar_ganda":0,"stop_kontak":0,"stop_kontak_ac":0,"lampu":0,"kabel_m":0,"kipas_gantung":0,"led_strip_m":0}
        for r in self.ruangan:
            for k in tot: tot[k]+=r.get(k,0)
        return tot
    def sync_rab(self):
        tot=self.hitung_total()
        for j in self.jasa:
            if j.get("auto",False):
                if "Titik Lampu" in j["nama"]: j["qty"]=tot["lampu"]
                elif "Stop Kontak AC" in j["nama"]: j["qty"]=tot["stop_kontak_ac"]
                elif "Kipas" in j["nama"]: j["qty"]=tot["kipas_gantung"]
                elif "LED Strip" in j["nama"]: j["qty"]=tot["led_strip_m"]
                elif "Stop Kontak" in j["nama"]: j["qty"]=tot["stop_kontak"]
        self.save_data()
    def ubah_qty_jasa(self, j, delta):
        if j.get("auto",False): return
        j["qty"]=max(0,j["qty"]+delta); self.save_data(); self.refresh_rab()
    def edit_harga_jasa_popup(self, j):
        box=BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(8)); box.add_widget(Label(text=j['nama'], bold=True)); box.add_widget(Label(text=f"Harga lama: {format_rp(j['harga'])} / {j['satuan']}", color=(0.6,0.65,0.7,1), font_size=dp(12))); inp=TextInput(text=str(j["harga"]), size_hint_y=None, height=dp(45), multiline=False, input_filter='int'); box.add_widget(inp); row=BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(8)); bs=Button(text="SIMPAN", background_color=(0.08,0.64,0.29,1)); bb=Button(text="BATAL", background_color=(0.28,0.33,0.42,1)); popup=Popup(title="Edit Harga", content=box, size_hint=(0.9,0.45)); bs.bind(on_press=lambda x: self.do_edit_harga_jasa(j,inp.text,popup)); bb.bind(on_press=lambda x: popup.dismiss()); row.add_widget(bs); row.add_widget(bb); box.add_widget(row); popup.open()
    def do_edit_harga_jasa(self, j, txt, popup):
        try: harga=int(txt.replace(".","").replace(",",""))
        except: return
        if harga<=0: return
        j["harga"]=harga; self.save_data(); popup.dismiss(); self.refresh_rab()
    def tambah_pekerjaan_popup(self, inst):
        box=BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(8)); box.add_widget(Label(text="Input pekerjaan tambahan:", halign="left")); n=TextInput(hint_text="Nama Pekerjaan, misal: Pasang CCTV", size_hint_y=None, height=dp(45), multiline=False); h=TextInput(hint_text="Harga, misal: 150000", size_hint_y=None, height=dp(45), multiline=False, input_filter='int'); st=TextInput(text="Unit", size_hint_y=None, height=dp(45), multiline=False); q=TextInput(text="1", size_hint_y=None, height=dp(45), multiline=False, input_filter='int'); box.add_widget(n); box.add_widget(h); box.add_widget(st); box.add_widget(q); row=BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(8)); bt=Button(text="TAMBAHKAN", background_color=(0.08,0.64,0.29,1)); bb=Button(text="BATAL", background_color=(0.28,0.33,0.42,1)); popup=Popup(title="Tambah Pekerjaan (PRO)", content=box, size_hint=(0.9,0.65)); bt.bind(on_press=lambda x: self.do_tambah_pekerjaan(n.text,h.text,st.text,q.text,popup)); bb.bind(on_press=lambda x: popup.dismiss()); row.add_widget(bt); row.add_widget(bb); box.add_widget(row); popup.open()
    def do_tambah_pekerjaan(self, nama, harga_txt, satuan, qty_txt, popup):
        if not nama.strip(): return
        try: harga=int(harga_txt.replace(".","").replace(",",""))
        except: harga=0
        if harga<=0: return
        try: qty=int(qty_txt)
        except: qty=1
        if qty<=0: qty=1
        self.jasa.append({"nama": nama.strip(), "satuan": satuan.strip() or "Unit", "harga": harga, "qty": qty, "auto": False, "custom": True}); self.save_data(); popup.dismiss(); self.refresh_rab()
    def hapus_jasa(self, j):
        if j in self.jasa: self.jasa.remove(j); self.save_data(); self.refresh_rab()
    def proyek_baru_popup(self, inst):
        box=BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10)); box.add_widget(Label(text="Mulai Proyek Baru?", halign="center")); row=BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(8)); by=Button(text="YA", background_color=(0.86,0.15,0.15,1)); bb=Button(text="BATAL", background_color=(0.28,0.33,0.42,1)); popup=Popup(title="Proyek Baru", content=box, size_hint=(0.9,0.4)); by.bind(on_press=lambda x: self.do_proyek_baru(popup)); bb.bind(on_press=lambda x: popup.dismiss()); row.add_widget(by); row.add_widget(bb); box.add_widget(row); popup.open()
    def do_proyek_baru(self, popup):
        self.ruangan=[]; self.proyek_nama=""; self.input_proyek.text=""; self.materials=[]; self.jasa=[j for j in self.jasa if not j.get("custom",False)]
        for j in self.jasa: j["qty"]=0
        self.save_data(); popup.dismiss(); self.refresh_proyek(); self.refresh_material(); self.refresh_rab()
    def buat_screen_proyek(self):
        s=Screen(name="proyek"); layout=BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(8))
        layout.add_widget(Label(text="Kalkulator Listrik - PRO", size_hint_y=None, height=dp(25), bold=True, color=(0.96,0.62,0.04,1)))
        layout.add_widget(Label(text="Nama Proyek / Pelanggan:", size_hint_y=None, height=dp(25), bold=True, halign="left", text_size=(Window.width*0.82,None)))
        self.input_proyek=TextInput(text=self.proyek_nama, hint_text="Isi nama proyek", size_hint_y=None, height=dp(45), multiline=False); self.input_proyek.bind(text=lambda inst,v: self.on_proyek_nama(v)); layout.add_widget(self.input_proyek)
        row=BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(6)); bs=Button(text="SIMPAN PROYEK", background_color=(0.08,0.64,0.29,1)); bs.bind(on_press=self.simpan_proyek_ke_daftar); bd=Button(text="DAFTAR PROYEK", background_color=(0.01,0.51,0.78,1)); bd.bind(on_press=self.tampilkan_daftar_proyek); row.add_widget(bs); row.add_widget(bd); layout.add_widget(row)
        bb=Button(text="PROYEK BARU / RESET", size_hint_y=None, height=dp(45), background_color=(0.86,0.15,0.15,1)); bb.bind(on_press=self.proyek_baru_popup); layout.add_widget(bb)
        layout.add_widget(Label(text="Ruangan Tanpa Batas - PRO", size_hint_y=None, height=dp(25), color=(0.96,0.62,0.04,1), bold=True))
        bt=Button(text="+ TAMBAH RUANGAN (Survey)", size_hint_y=None, height=dp(55), background_color=(0.08,0.64,0.29,1)); bt.bind(on_press=self.tambah_ruangan_popup); layout.add_widget(bt)
        scroll=ScrollView(); grid=GridLayout(cols=2, spacing=dp(8), size_hint_y=None); grid.bind(minimum_height=grid.setter('height')); self.grid_ruangan=grid; scroll.add_widget(grid); layout.add_widget(scroll)
        self.form_box=BoxLayout(orientation='vertical', size_hint_y=None, height=dp(0), spacing=dp(6)); layout.add_widget(self.form_box); s.add_widget(layout); self.refresh_proyek(); return s
    def on_proyek_nama(self, v): self.proyek_nama=v; self.save_data()
    def refresh_proyek(self):
        grid=self.grid_ruangan; grid.clear_widgets()
        if len(self.ruangan)==0: grid.add_widget(Label(text="Belum ada ruangan.\nTekan + TAMBAH RUANGAN", halign="center", color=(0.6,0.65,0.7,1))); grid.add_widget(Label(text="")); return
        for i,r in enumerate(self.ruangan):
            total=r.get("saklar_tunggal",0)+r.get("saklar_ganda",0)+r.get("stop_kontak",0)+r.get("stop_kontak_ac",0)+r.get("lampu",0)+r.get("kipas_gantung",0)
            btn=Button(text=f"{r['nama']}\n{total} titik", size_hint_y=None, height=dp(80), background_color=(0.49,0.23,0.93,1) if total==0 else (0.96,0.62,0.04,1)); btn.bind(on_press=lambda inst,idx=i: self.buka_ruangan(idx)); grid.add_widget(btn)
    def buka_ruangan(self, idx):
        self.ruangan_aktif=idx; r=self.ruangan[idx]; box=self.form_box; box.clear_widgets(); box.height=dp(440); box.add_widget(Label(text=f"ISI: {r['nama']}", size_hint_y=None, height=dp(30), color=(0.96,0.62,0.04,1), bold=True)); self.label_ruangan={}
        for key,lt in [("saklar_tunggal","Saklar Tunggal"),("saklar_ganda","Saklar Ganda"),("stop_kontak","Stop Kontak Biasa"),("stop_kontak_ac","Stop Kontak AC"),("lampu","Lampu / Fitting"),("kipas_gantung","Kipas Gantung"),("led_strip_m","LED Strip (Meter)"),("kabel_m","Kabel (Meter)")]:
            row=BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(6)); row.add_widget(Label(text=lt, halign="left")); bm=Button(text="-", size_hint_x=None, width=dp(45)); bm.bind(on_press=lambda inst,k=key: self.ubah_ruangan(k,-1)); lbl=Label(text=str(r.get(key,0)), size_hint_x=None, width=dp(45), bold=True); bp=Button(text="+", size_hint_x=None, width=dp(45), background_color=(0.96,0.62,0.04,1)); bp.bind(on_press=lambda inst,k=key: self.ubah_ruangan(k,1)); row.add_widget(bm); row.add_widget(lbl); row.add_widget(bp); self.label_ruangan[key]=lbl; box.add_widget(row)
        row2=BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(8)); bh=Button(text="HAPUS RUANGAN", background_color=(0.86,0.15,0.15,1)); bh.bind(on_press=lambda inst: self.hapus_ruangan()); bt=Button(text="TUTUP", background_color=(0.08,0.64,0.29,1)); bt.bind(on_press=lambda inst: self.tutup_form()); row2.add_widget(bh); row2.add_widget(bt); box.add_widget(row2)
    def tutup_form(self): self.form_box.clear_widgets(); self.form_box.height=dp(0)
    def hapus_ruangan(self):
        if hasattr(self,'ruangan_aktif'): del self.ruangan[self.ruangan_aktif]; self.save_data(); self.tutup_form(); self.refresh_proyek(); self.sync_rab()
    def ubah_ruangan(self, key, delta):
        r=self.ruangan[self.ruangan_aktif]; r[key]=max(0,r.get(key,0)+delta)
        if key in self.label_ruangan: self.label_ruangan[key].text=str(r[key])
        self.save_data(); self.sync_rab(); self.refresh_proyek()
    def tambah_ruangan_popup(self, inst):
        box=BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10)); box.add_widget(Label(text="Nama Ruangan:", halign="left")); inp=TextInput(hint_text="Misal: Teras, Kamar, Dapur", size_hint_y=None, height=dp(45), multiline=False); box.add_widget(inp); btn=Button(text="TAMBAH", size_hint_y=None, height=dp(45), background_color=(0.08,0.64,0.29,1)); popup=Popup(title="Tambah Ruangan - PRO Tanpa Batas", content=box, size_hint=(0.9,0.45)); btn.bind(on_press=lambda x: self.do_tambah_ruangan(inp.text, popup)); box.add_widget(btn); popup.open()
    def do_tambah_ruangan(self, nama, popup):
        if nama.strip(): self.ruangan.append({"nama": nama.strip(), "saklar_tunggal":0,"saklar_ganda":0,"stop_kontak":0,"stop_kontak_ac":0,"lampu":0,"kipas_gantung":0,"led_strip_m":0,"kabel_m":0}); self.save_data(); self.refresh_proyek()
        popup.dismiss()
    def buat_screen_rab(self):
        s=Screen(name="rab"); layout=BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(8)); layout.add_widget(Label(text="RAB Jasa - PRO", size_hint_y=None, height=dp(25), bold=True)); self.total_rab_label=Label(text="", size_hint_y=None, height=dp(35), color=(0.22,0.74,0.97,1), bold=True); layout.add_widget(self.total_rab_label)
        bt=Button(text="+ TAMBAH PEKERJAAN TAMBAHAN (PRO)", size_hint_y=None, height=dp(55), background_color=(0.01,0.51,0.78,1)); bt.bind(on_press=self.tambah_pekerjaan_popup); layout.add_widget(bt)
        scroll=ScrollView(); self.rab_list=BoxLayout(orientation='vertical', spacing=dp(8), size_hint_y=None); self.rab_list.bind(minimum_height=self.rab_list.setter('height')); scroll.add_widget(self.rab_list); layout.add_widget(scroll); s.add_widget(layout); return s
    def refresh_rab(self):
        self.sync_rab(); box=self.rab_list; box.clear_widgets(); tot_jasa=0
        for j in self.jasa:
            tot_jasa+=j["harga"]*j["qty"]; is_auto=j.get("auto",False); is_custom=j.get("custom",False); card=BoxLayout(orientation='vertical', size_hint_y=None, height=dp(105) if is_auto else (dp(175) if is_custom else dp(140)), padding=dp(8), spacing=dp(4)); card.add_widget(Label(text=j["nama"], halign="left", text_size=(Window.width*0.82,None), bold=True, size_hint_y=None, height=dp(22))); card.add_widget(Label(text=f"{format_rp(j['harga'])} / {j['satuan']}", color=(0.6,0.65,0.7,1), font_size=dp(12), size_hint_y=None, height=dp(18)))
            re=BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(6)); be=Button(text="Edit Harga", size_hint_x=None, width=dp(110), background_color=(0.2,0.25,0.33,1), font_size=dp(12)); be.bind(on_press=lambda inst,jj=j: self.edit_harga_jasa_popup(jj)); re.add_widget(be); re.add_widget(Label(text="")); card.add_widget(re)
            row=BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(6))
            if is_auto: row.add_widget(Label(text="Otomatis:", font_size=dp(12), color=(0.6,0.65,0.7,1))); row.add_widget(Label(text=f"{j['qty']} {j['satuan']}", bold=True, color=(0.96,0.62,0.04,1)))
            else:
                row.add_widget(Label(text="Manual:", font_size=dp(12), color=(0.6,0.65,0.7,1))); bm=Button(text="-", size_hint_x=None, width=dp(40)); bm.bind(on_press=lambda inst,jj=j: self.ubah_qty_jasa(jj,-1)); lbl=Label(text=str(j["qty"]), size_hint_x=None, width=dp(40), bold=True); bp=Button(text="+", size_hint_x=None, width=dp(40), background_color=(0.96,0.62,0.04,1)); bp.bind(on_press=lambda inst,jj=j: self.ubah_qty_jasa(jj,1)); row.add_widget(bm); row.add_widget(lbl); row.add_widget(bp)
            card.add_widget(row)
            if is_custom:
                rh=BoxLayout(size_hint_y=None, height=dp(32), spacing=dp(6)); bh=Button(text="Hapus Pekerjaan Ini", background_color=(0.86,0.15,0.15,1), font_size=dp(11)); bh.bind(on_press=lambda inst,jj=j: self.hapus_jasa(jj)); rh.add_widget(bh); card.add_widget(rh)
            box.add_widget(card)
        tot_mat=sum(m["harga"]*m["qty"] for m in self.materials); self.total_rab_label.text=f"Jasa: {format_rp(tot_jasa)} | Total: {format_rp(tot_jasa+tot_mat)}"
    def buat_screen_material(self):
        s=Screen(name="material"); layout=BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(8)); self.total_mat_label=Label(text="Total Material: Rp 0", size_hint_y=None, height=dp(30), color=(0.96,0.62,0.04,1), bold=True); layout.add_widget(self.total_mat_label)
        bt=Button(text="+ TAMBAH MATERIAL", size_hint_y=None, height=dp(55), background_color=(0.01,0.51,0.78,1)); bt.bind(on_press=self.tambah_material_popup); layout.add_widget(bt)
        br=Button(text="Hapus Semua Material", size_hint_y=None, height=dp(40), background_color=(0.86,0.15,0.15,1)); br.bind(on_press=lambda inst: self.reset_material()); layout.add_widget(br)
        scroll=ScrollView(); self.mat_list=BoxLayout(orientation='vertical', spacing=dp(8), size_hint_y=None); self.mat_list.bind(minimum_height=self.mat_list.setter('height')); scroll.add_widget(self.mat_list); layout.add_widget(scroll); s.add_widget(layout); return s
    def refresh_material(self):
        box=self.mat_list; box.clear_widgets()
        if len(self.materials)==0: box.add_widget(Label(text="Belum ada material.\nKalau material dibeli pelanggan, biarkan kosong.", halign="center", color=(0.6,0.65,0.7,1), size_hint_y=None, height=dp(40))); self.total_mat_label.text="Total Material: Rp 0"; return
        tot=0
        for m in self.materials:
            tot+=m["harga"]*m["qty"]; card=BoxLayout(orientation='vertical', size_hint_y=None, height=dp(135), padding=dp(8), spacing=dp(4)); card.add_widget(Label(text=m["nama"], halign="left", text_size=(Window.width*0.82,None), bold=True, size_hint_y=None, height=dp(22))); card.add_widget(Label(text=f"{format_rp(m['harga'])} / {m['satuan']}", color=(0.6,0.65,0.7,1), font_size=dp(12), size_hint_y=None, height=dp(18)))
            row=BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(6)); be=Button(text="Edit Harga", size_hint_x=None, width=dp(95), background_color=(0.2,0.25,0.33,1), font_size=dp(12)); be.bind(on_press=lambda inst,mm=m: self.edit_harga_popup(mm)); row.add_widget(be); row.add_widget(Label(text="")); bm=Button(text="-", size_hint_x=None, width=dp(40)); bm.bind(on_press=lambda inst,mm=m: self.ubah_mat(mm,-1)); lbl=Label(text=str(m["qty"]), size_hint_x=None, width=dp(40), bold=True); bp=Button(text="+", size_hint_x=None, width=dp(40), background_color=(0.96,0.62,0.04,1)); bp.bind(on_press=lambda inst,mm=m: self.ubah_mat(mm,1)); row.add_widget(bm); row.add_widget(lbl); row.add_widget(bp); card.add_widget(row)
            rh=BoxLayout(size_hint_y=None, height=dp(32), spacing=dp(6)); bh=Button(text="Hapus", background_color=(0.86,0.15,0.15,1), font_size=dp(11)); bh.bind(on_press=lambda inst,mm=m: self.hapus_material(mm)); rh.add_widget(bh); card.add_widget(rh); box.add_widget(card)
        self.total_mat_label.text=f"Total Material: {format_rp(tot)}"
    def ubah_mat(self, m, delta): m["qty"]=max(0,m["qty"]+delta); self.save_data(); self.refresh_material()
    def reset_material(self): self.materials=[]; self.save_data(); self.refresh_material()
    def hapus_material(self, m):
        if m in self.materials: self.materials.remove(m); self.save_data(); self.refresh_material()
    def edit_harga_popup(self, m):
        box=BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(8)); box.add_widget(Label(text=m['nama'], bold=True)); inp=TextInput(text=str(m["harga"]), size_hint_y=None, height=dp(45), multiline=False, input_filter='int'); box.add_widget(inp); row=BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(8)); bs=Button(text="SIMPAN", background_color=(0.08,0.64,0.29,1)); bb=Button(text="BATAL", background_color=(0.28,0.33,0.42,1)); popup=Popup(title="Edit Harga", content=box, size_hint=(0.9,0.45)); bs.bind(on_press=lambda x: self.do_edit_harga(m,inp.text,popup)); bb.bind(on_press=lambda x: popup.dismiss()); row.add_widget(bs); row.add_widget(bb); box.add_widget(row); popup.open()
    def do_edit_harga(self, m, txt, popup):
        try: harga=int(txt.replace(".","").replace(",",""))
        except: return
        if harga<=0: return
        m["harga"]=harga; self.save_data(); popup.dismiss(); self.refresh_material()
    def tambah_material_popup(self, inst):
        box=BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(8)); box.add_widget(Label(text="Input barang:", halign="left")); n=TextInput(hint_text="Nama Barang", size_hint_y=None, height=dp(45), multiline=False); h=TextInput(hint_text="Harga", size_hint_y=None, height=dp(45), multiline=False, input_filter='int'); st=TextInput(text="Meter", size_hint_y=None, height=dp(45), multiline=False); q=TextInput(text="1", size_hint_y=None, height=dp(45), multiline=False, input_filter='int'); box.add_widget(n); box.add_widget(h); box.add_widget(st); box.add_widget(q); row=BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(8)); bt=Button(text="TAMBAHKAN", background_color=(0.08,0.64,0.29,1)); bb=Button(text="BATAL", background_color=(0.28,0.33,0.42,1)); popup=Popup(title="Tambah Material", content=box, size_hint=(0.9,0.65)); bt.bind(on_press=lambda x: self.do_tambah_material(n.text,h.text,st.text,q.text,popup)); bb.bind(on_press=lambda x: popup.dismiss()); row.add_widget(bt); row.add_widget(bb); box.add_widget(row); popup.open()
    def do_tambah_material(self, nama, harga_txt, satuan, qty_txt, popup):
        if not nama.strip(): return
        try: harga=int(harga_txt.replace(".","").replace(",",""))
        except: harga=0
        if harga<=0: return
        try: qty=int(qty_txt)
        except: qty=1
        if qty<=0: qty=1
        self.materials.insert(0, {"nama": nama.strip(), "satuan": satuan.strip() or "Pcs", "harga": harga, "qty": qty}); self.save_data(); popup.dismiss(); self.refresh_material()
    def buat_screen_laporan(self):
        s=Screen(name="laporan"); layout=BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(8)); layout.add_widget(Label(text="Laporan Proyek - PRO", size_hint_y=None, height=dp(25), bold=True)); layout.add_widget(Label(text=self.proyek_nama, size_hint_y=None, height=dp(25), color=(0.96,0.62,0.04,1)))
        scroll=ScrollView(); self.lap_list=BoxLayout(orientation='vertical', spacing=dp(8), size_hint_y=None); self.lap_list.bind(minimum_height=self.lap_list.setter('height')); scroll.add_widget(self.lap_list); layout.add_widget(scroll)
        b1=Button(text="EKSPOR KE PDF", size_hint_y=None, height=dp(50), background_color=(0.91,0.34,0.04,1)); b1.bind(on_press=self.ekspor_pdf); layout.add_widget(b1)
        b2=Button(text="BAGIKAN / TERUSKAN", size_hint_y=None, height=dp(50), background_color=(0.14,0.83,0.4,1)); b2.bind(on_press=self.bagikan_laporan); layout.add_widget(b2)
        b3=Button(text="SALIN KE WA (Teks)", size_hint_y=None, height=dp(50), background_color=(0.01,0.51,0.78,1)); b3.bind(on_press=self.salin_ke_wa); layout.add_widget(b3)
        s.add_widget(layout); return s
    def refresh_laporan(self):
        box=self.lap_list; box.clear_widgets(); tot=self.hitung_total(); tot_mat=sum(m["harga"]*m["qty"] for m in self.materials); tot_jasa=sum(j["harga"]*j["qty"] for j in self.jasa)
        card=BoxLayout(orientation='vertical', size_hint_y=None, height=dp(130), padding=dp(10)); card.add_widget(Label(text="TOTAL KESELURUHAN - PRO", bold=True, color=(0,0,0,1))); card.add_widget(Label(text=f"Lampu: {tot['lampu']} | Stop: {tot['stop_kontak']} | AC: {tot['stop_kontak_ac']}", color=(0,0,0,1))); card.add_widget(Label(text=f"Kipas: {tot['kipas_gantung']} | LED: {tot['led_strip_m']}m | Kabel: {tot['kabel_m']}m", color=(0,0,0,1))); card.add_widget(Label(text=f"Material: {format_rp(tot_mat)}", bold=True, color=(0,0,0,1))); card.add_widget(Label(text=f"Jasa: {format_rp(tot_jasa)}", bold=True, color=(0,0,0,1))); card.add_widget(Label(text=f"TOTAL: {format_rp(tot_mat+tot_jasa)}", bold=True, color=(0,0,0,1), font_size=dp(16))); box.add_widget(card)
        if len(self.ruangan)==0: box.add_widget(Label(text="Belum ada ruangan.", halign="center", color=(0.6,0.65,0.7,1))); return
        for r in self.ruangan:
            total_r=r.get("saklar_tunggal",0)+r.get("saklar_ganda",0)+r.get("stop_kontak",0)+r.get("stop_kontak_ac",0)+r.get("lampu",0)+r.get("kipas_gantung",0)
            c2=BoxLayout(orientation='vertical', size_hint_y=None, height=dp(125), padding=dp(10), spacing=dp(2)); c2.add_widget(Label(text=f"{r['nama']} - {total_r} titik", bold=True, halign="left", text_size=(Window.width*0.82,None))); c2.add_widget(Label(text=f"Saklar: {r.get('saklar_tunggal',0)} / {r.get('saklar_ganda',0)} | Stop: {r.get('stop_kontak',0)} | AC: {r.get('stop_kontak_ac',0)}", color=(0.8,0.84,0.88,1), font_size=dp(12))); c2.add_widget(Label(text=f"Lampu: {r.get('lampu',0)} | Kipas: {r.get('kipas_gantung',0)}", color=(0.8,0.84,0.88,1), font_size=dp(12))); c2.add_widget(Label(text=f"LED: {r.get('led_strip_m',0)}m | Kabel: {r.get('kabel_m',0)}m", color=(0.8,0.84,0.88,1), font_size=dp(12))); box.add_widget(c2)
    def buat_teks_laporan(self):
        lines=[]; lines.append("LAPORAN INSTALASI LISTRIK - PRO"); lines.append(f"Proyek: {self.proyek_nama or '-'}"); lines.append(f"Tanggal: {datetime.now().strftime('%d %B %Y')}"); lines.append(""); tot=self.hitung_total(); lines.append(f"Total Lampu: {tot['lampu']} | Stop Kontak: {tot['stop_kontak']} | AC: {tot['stop_kontak_ac']} | Kipas: {tot['kipas_gantung']} | LED Strip: {tot['led_strip_m']}m | Kabel: {tot['kabel_m']}m"); lines.append(""); lines.append("RUANGAN:")
        for r in self.ruangan: lines.append(f"- {r['nama']}: Saklar {r.get('saklar_tunggal',0)}/{r.get('saklar_ganda',0)}, Stop {r.get('stop_kontak',0)}, AC {r.get('stop_kontak_ac',0)}, Lampu {r.get('lampu',0)}, Kipas {r.get('kipas_gantung',0)}, LED {r.get('led_strip_m',0)}m, Kabel {r.get('kabel_m',0)}m")
        lines.append(""); tot_mat=sum(m["harga"]*m["qty"] for m in self.materials if m["qty"]>0); tot_jasa=sum(j["harga"]*j["qty"] for j in self.jasa if j["qty"]>0); lines.append("MATERIAL:")
        if tot_mat==0: lines.append("- Material dibeli sendiri oleh pelanggan")
        else:
            for m in self.materials:
                if m["qty"]>0: lines.append(f"- {m['nama']} ({m['qty']} {m['satuan']}) = {format_rp(m['harga']*m['qty'])}")
        lines.append(f"Subtotal Material: {format_rp(tot_mat)}"); lines.append(""); lines.append("JASA:")
        for j in self.jasa:
            if j["qty"]>0: lines.append(f"- {j['nama']} ({j['qty']} {j['satuan']}) = {format_rp(j['harga']*j['qty'])}")
        lines.append(f"Subtotal Jasa: {format_rp(tot_jasa)}"); lines.append(""); lines.append(f"GRAND TOTAL: {format_rp(tot_mat+tot_jasa)}"); lines.append(""); lines.append("Terima kasih."); return "\n".join(lines)
    def buat_file_pdf(self):
        try: folder="/storage/emulated/0/Download"
        except: folder="."
        if not os.path.exists(folder): folder="."
        nama_bersih="".join(c for c in self.proyek_nama if c.isalnum() or c in (" ", "_", "-")).strip().replace(" ", "_") or "Proyek"
        nama_pdf=os.path.join(folder, f"Laporan_{nama_bersih}_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf")
        baris=self.buat_teks_laporan().split("\n"); tulis_pdf_sederhana(nama_pdf, "LAPORAN INSTALASI LISTRIK - PRO", baris); self.last_pdf_file=nama_pdf; return nama_pdf
    def ekspor_pdf(self, inst):
        if len(self.ruangan)==0: Popup(title="Kosong", content=Label(text="Isi dulu proyeknya"), size_hint=(0.85,0.3)).open(); return
        try: nama_file=self.buat_file_pdf(); Popup(title="Berhasil!", content=Label(text=f"PDF tersimpan di:\n{nama_file}"), size_hint=(0.9,0.4)).open()
        except Exception as e: Popup(title="Gagal", content=Label(text=str(e)), size_hint=(0.85,0.3)).open()
    def bagikan_laporan(self, inst):
        if len(self.ruangan)==0: Popup(title="Kosong", content=Label(text="Isi dulu proyeknya"), size_hint=(0.85,0.3)).open(); return
        try: nama_file=self.buat_file_pdf()
        except Exception as e: Popup(title="Gagal", content=Label(text=str(e)), size_hint=(0.85,0.3)).open(); return
        sukses=bagikan_file_ke_android(nama_file)
        if sukses: return
        Popup(title="Bagikan Manual", content=Label(text=f"File sudah dibuat:\n{nama_file}\nBuka File Manager -> Download -> Bagikan -> WA"), size_hint=(0.9,0.4)).open()
    def salin_ke_wa(self, inst):
        try:
            from kivy.core.clipboard import Clipboard; Clipboard.copy(self.buat_teks_laporan()); Popup(title="Tersalin!", content=Label(text="Teks sudah tersalin.\nBuka WA, paste di chat."), size_hint=(0.85,0.35)).open()
        except Exception as e: Popup(title="Gagal", content=Label(text=str(e)), size_hint=(0.85,0.3)).open()

if __name__ == "__main__":
    KalkulatorApp().run()