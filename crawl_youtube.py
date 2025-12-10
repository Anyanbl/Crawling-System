import gspread
from oauth2client.service_account import ServiceAccountCredentials
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
import time
import pandas as pd
import matplotlib.pyplot as plt

# =======================
# Buka Chrome otomatis
# =======================
driver = webdriver.Chrome()

# LINK VIDEO
url = "https://www.youtube.com/watch?v=TWScpKV1cOI"
driver.get(url)
time.sleep(5)

# Scroll sampai komentar benar-benar muncul
last_height = driver.execute_script("return document.documentElement.scrollHeight")

for i in range(20):
    driver.find_element(By.TAG_NAME, "body").send_keys(Keys.END)
    time.sleep(2)

    new_height = driver.execute_script("return document.documentElement.scrollHeight")
    if new_height == last_height:
        break
    last_height = new_height

# Ambil komentar
comments = driver.find_elements(By.CSS_SELECTOR, "#content-text")
data = [c.text for c in comments]

# Masuk ke DataFrame
df = pd.DataFrame(data, columns=["Komentar"])

# =======================
#  KLASIFIKASI BRAND
# =======================
def klasifikasi_brand(teks):
    teks = teks.lower()

    if "shopee" in teks:
        return "Shopee"
    elif "tokopedia" in teks or "tokped" in teks:
        return "Tokopedia"
    else:
        return "Lainnya"

df["Brand"] = df["Komentar"].apply(klasifikasi_brand)

# =======================
#  ANALISIS SENTIMEN
# =======================
def cek_sentimen(teks):
    teks = teks.lower()

    positif = [
        "bagus", "mantap", "murah", "cepat", "gratis ongkir",
        "puas", "recommended", "diskon", "promo", "cashback",
        "mudah", "aman", "lancar", "praktis"
    ]

    negatif = [
        "kecewa", "lama", "lemot", "error", "mahal",
        "ribet", "gagal", "penipuan", "barang rusak",
        "refund lama", "susah", "tidak puas"
    ]

    skor = 0
    for kata in positif:
        if kata in teks:
            skor += 1
    for kata in negatif:
        if kata in teks:
            skor -= 1

    if skor > 0:
        return "Positif"
    elif skor < 0:
        return "Negatif"
    else:
        return "Netral"

df["Sentimen"] = df["Komentar"].apply(cek_sentimen)

# =======================
#  SIMPAN FILE DATA
# =======================
df.to_csv("Shopee_vs_Tokopedia.csv", index=False)

# =======================
# KIRIM KE GOOGLE SHEETS (lebih hemat kuota)
# =======================

scope = ["https://spreadsheets.google.com/feeds",
         "https://www.googleapis.com/auth/drive"]

creds = ServiceAccountCredentials.from_json_keyfile_name(
    "credentials.json", scope
)

client = gspread.authorize(creds)

# BUKA GOOGLE SHEET (nama harus sama)
sheet = client.open("Hasil Crawling YouTube").sheet1

sheet.clear()

# Update dalam 1x request → hemat kuota API
all_data = [df.columns.tolist()] + df.values.tolist()
sheet.update("A1", all_data)

# =======================
#  REKAP SENTIMEN PER BRAND (Positif, Negatif, Netral)
# =======================
rekap = df.pivot_table(
    index="Brand",
    columns="Sentimen",
    aggfunc="size",
    fill_value=0
)

# Pastikan semua kolom ada
for kolom in ["Positif", "Negatif", "Netral"]:
    if kolom not in rekap.columns:
        rekap[kolom] = 0

# Ambil hanya Shopee & Tokopedia
rekap = rekap.loc[rekap.index.isin(["Shopee", "Tokopedia"])]

# Urutkan kolom
rekap = rekap[["Positif", "Negatif", "Netral"]]

print("\n📊 Rekap Sentimen Shopee vs Tokopedia:")
print(rekap)

# =======================
#  GRAFIK BAR 3 KOLOM
# =======================
if not rekap.empty:
    rekap.plot(kind="bar")
    plt.title("Perbandingan Sentimen Shopee vs Tokopedia (Positif, Negatif, Netral)")
    plt.xlabel("Brand")
    plt.ylabel("Jumlah Komentar")
    plt.legend(title="Sentimen")
    plt.xticks(rotation=0)
    plt.show()
else:
    print("⚠ Tidak ada data Shopee / Tokopedia yang terdeteksi.")

print("✅ Selesai! Data berhasil dianalisis.")
driver.quit()
