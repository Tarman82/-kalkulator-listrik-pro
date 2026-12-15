from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button

class Kalkulator(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'vertical'
        self.padding = 20
        self.spacing = 10
        self.add_widget(Label(text='KALKULATOR LISTRIK PRO', font_size=24, bold=True, color=(0,0.6,1,1)))
        self.daya = TextInput(hint_text='Daya Watt, contoh 450', input_filter='float', multiline=False, font_size=20)
        self.jam = TextInput(hint_text='Jam per hari, contoh 5', input_filter='float', multiline=False, font_size=20)
        self.tarif = TextInput(hint_text='Tarif per kWh, contoh 1444', input_filter='float', multiline=False, font_size=20)
        self.add_widget(self.daya)
        self.add_widget(self.jam)
        self.add_widget(self.tarif)
        self.hasil = Label(text='Hasil akan muncul di sini', font_size=20)
        self.add_widget(self.hasil)
        btn = Button(text='HITUNG', font_size=22, background_color=(0,0.6,1,1))
        btn.bind(on_press=self.hitung)
        self.add_widget(btn)
    def hitung(self, instance):
        try:
            w = float(self.daya.text)
            j = float(self.jam.text)
            t = float(self.tarif.text)
            kwh_hari = w * j / 1000
            kwh_bulan = kwh_hari * 30
            biaya_hari = kwh_hari * t
            biaya_bulan = kwh_bulan * t
            self.hasil.text = f"Per Hari: {kwh_hari:.2f} kWh = Rp {biaya_hari:,.0f}\nPer Bulan: {kwh_bulan:.2f} kWh = Rp {biaya_bulan:,.0f}"
        except:
            self.hasil.text = "Isi semua kolom dengan angka ya kak!"

class KalkulatorApp(App):
    def build(self):
        return Kalkulator()

KalkulatorApp().run()