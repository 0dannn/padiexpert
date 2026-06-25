import streamlit as st
import json
import os
import pandas as pd
import sqlite3
from datetime import datetime
import plotly.express as px
from fpdf import FPDF
import base64

# ==========================================
# 1. DATABASE SQLITE UNTUK RIWAYAT
# ==========================================
SQLITE_DB = 'riwayat.db'

def init_sqlite():
    conn = sqlite3.connect(SQLITE_DB)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS riwayat (
                 id INTEGER PRIMARY KEY AUTOINCREMENT,
                 nama_pengguna TEXT,
                 tanggal TEXT,
                 gejala_dipilih TEXT,
                 penyakit_tertinggi TEXT,
                 persentase REAL)''')
    conn.commit()
    conn.close()

init_sqlite()

def simpan_riwayat(nama, gejala, penyakit, persentase):
    conn = sqlite3.connect(SQLITE_DB)
    c = conn.cursor()
    waktu = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    gejala_str = ", ".join(gejala)
    c.execute("INSERT INTO riwayat (nama_pengguna, tanggal, gejala_dipilih, penyakit_tertinggi, persentase) VALUES (?, ?, ?, ?, ?)",
              (nama, waktu, gejala_str, penyakit, persentase))
    conn.commit()
    conn.close()

def get_riwayat():
    conn = sqlite3.connect(SQLITE_DB)
    df = pd.read_sql_query("SELECT * FROM riwayat ORDER BY id DESC", conn)
    conn.close()
    return df


# ==========================================
# 2. MANAJEMEN DATA JSON & STRUKTUR BARU
# ==========================================
DB_FILE = 'knowledge_base.json'

DEFAULT_GEJALA = {
    "G01": {"nama": "Bercak kuning sampai putih pada pinggir daun", "gambar": "https://placehold.co/600x400/4CAF50/FFFFFF?text=Gejala+G01:Bercak+Kuning"},
    "G02": {"nama": "Daun mengering dan melipat", "gambar": "https://placehold.co/600x400/4CAF50/FFFFFF?text=Gejala+G02:Daun+Mengering"},
    "G03": {"nama": "Pertumbuhan tanaman terhambat (kerdil)", "gambar": "https://placehold.co/600x400/4CAF50/FFFFFF?text=Gejala+G03:Tanaman+Kerdil"},
    "G04": {"nama": "Daun berwarna kuning oranye", "gambar": "https://placehold.co/600x400/4CAF50/FFFFFF?text=Gejala+G04:Daun+Kuning+Oranye"},
    "G05": {"nama": "Jumlah anakan berkurang", "gambar": "https://placehold.co/600x400/4CAF50/FFFFFF?text=Gejala+G05:Anakan+Berkurang"},
    "G06": {"nama": "Bercak belah ketupat pada daun", "gambar": "https://placehold.co/600x400/4CAF50/FFFFFF?text=Gejala+G06:Bercak+Belah+Ketupat"},
    "G07": {"nama": "Pangkal malai membusuk dan patah", "gambar": "https://placehold.co/600x400/4CAF50/FFFFFF?text=Gejala+G07:Pangkal+Membusuk"},
    "G08": {"nama": "Malai hampa (tidak berisi)", "gambar": "https://placehold.co/600x400/4CAF50/FFFFFF?text=Gejala+G08:Malai+Hampa"},
    "G09": {"nama": "Bercak coklat berbentuk oval pada daun", "gambar": "https://placehold.co/600x400/4CAF50/FFFFFF?text=Gejala+G09:Bercak+Coklat"},
    "G10": {"nama": "Bercak pada gabah", "gambar": "https://placehold.co/600x400/4CAF50/FFFFFF?text=Gejala+G10:Bercak+Gabah"},
    "G11": {"nama": "Bercak keabu-abuan pada pelepah daun", "gambar": "https://placehold.co/600x400/4CAF50/FFFFFF?text=Gejala+G11:Bercak+Abu-Abu"},
    "G12": {"nama": "Bercak membesar dan menyatu", "gambar": "https://placehold.co/600x400/4CAF50/FFFFFF?text=Gejala+G12:Bercak+Menyatu"},
    "G13": {"nama": "Daun layu seperti tersiram air panas", "gambar": "https://placehold.co/600x400/4CAF50/FFFFFF?text=Gejala+G13:Daun+Layu"},
    "G14": {"nama": "Muncul jamur seperti kapas putih pada area infeksi", "gambar": "https://placehold.co/600x400/4CAF50/FFFFFF?text=Gejala+G14:Jamur+Kapas"},
    "G15": {"nama": "Daun pucat", "gambar": "https://placehold.co/600x400/4CAF50/FFFFFF?text=Gejala+G15:Daun+Pucat"}
}

DEFAULT_PENYAKIT = {
    "P01": {"nama": "Hawar Daun Bakteri (Bacterial Leaf Blight)", "solusi": "Gunakan varietas tahan (seperti Inpari 32), atur jarak tanam agar tidak terlalu rapat, hindari penggenangan air terus-menerus, dan aplikasikan bakterisida berbahan aktif tembaga."},
    "P02": {"nama": "Tungro", "solusi": "Kendalikan populasi vektor wereng hijau dengan insektisida sistemik, cabut dan musnahkan tanaman yang terinfeksi, serta lakukan pergiliran varietas yang tahan wereng."},
    "P03": {"nama": "Busuk Leher / Blast (Neck Blast)", "solusi": "Hindari pemupukan Nitrogen (Urea) yang berlebihan pada satu waktu, gunakan sistem tanam jajar legowo, dan semprotkan fungisida sistemik pada fase bunting serta awal berbunga."},
    "P04": {"nama": "Bercak Coklat (Brown Spot)", "solusi": "Perbaiki kesuburan tanah dengan pemupukan berimbang (NPK yang cukup), pastikan irigasi lancar, dan gunakan benih bersertifikat bebas patogen."},
    "P05": {"nama": "Hawar Pelepah Daun (Sheath Blight)", "solusi": "Kurangi tingkat kelembaban area sawah dengan menjarangkan jarak tanam, hentikan pemberian pupuk N saat gejala muncul, dan aplikasikan fungisida berbahan aktif difenokonazol."}
}

DEFAULT_ATURAN = [
    {"kode": "R01", "gejala": "G01", "penyakit": "P01", "cf_pakar": 0.8},
    {"kode": "R02", "gejala": "G02", "penyakit": "P01", "cf_pakar": 0.6},
    {"kode": "R03", "gejala": "G13", "penyakit": "P01", "cf_pakar": 0.9},
    {"kode": "R04", "gejala": "G03", "penyakit": "P02", "cf_pakar": 0.7},
    {"kode": "R05", "gejala": "G04", "penyakit": "P02", "cf_pakar": 0.9},
    {"kode": "R06", "gejala": "G05", "penyakit": "P02", "cf_pakar": 0.6},
    {"kode": "R07", "gejala": "G15", "penyakit": "P02", "cf_pakar": 0.5},
    {"kode": "R08", "gejala": "G06", "penyakit": "P03", "cf_pakar": 0.8},
    {"kode": "R09", "gejala": "G07", "penyakit": "P03", "cf_pakar": 0.9},
    {"kode": "R10", "gejala": "G08", "penyakit": "P03", "cf_pakar": 0.7},
    {"kode": "R11", "gejala": "G09", "penyakit": "P04", "cf_pakar": 0.8},
    {"kode": "R12", "gejala": "G10", "penyakit": "P04", "cf_pakar": 0.6},
    {"kode": "R13", "gejala": "G11", "penyakit": "P05", "cf_pakar": 0.7},
    {"kode": "R14", "gejala": "G12", "penyakit": "P05", "cf_pakar": 0.8},
    {"kode": "R15", "gejala": "G14", "penyakit": "P05", "cf_pakar": 0.6}
]

def save_data(data):
    with open(DB_FILE, 'w') as f:
        json.dump(data, f, indent=4)

def load_data():
    if not os.path.exists(DB_FILE):
        data = {"GEJALA": DEFAULT_GEJALA, "PENYAKIT": DEFAULT_PENYAKIT, "ATURAN": DEFAULT_ATURAN}
        save_data(data)
        return data
    else:
        with open(DB_FILE, 'r') as f:
            data = json.load(f)
            
        needs_save = False
        for k, v in list(data["GEJALA"].items()):
            if isinstance(v, str):
                data["GEJALA"][k] = {"nama": v, "gambar": f"https://placehold.co/600x400/4CAF50/FFFFFF?text=Gejala+{k}"}
                needs_save = True
        if needs_save:
            save_data(data)
            
        return data

if 'kb_data' not in st.session_state:
    st.session_state.kb_data = load_data()


# ==========================================
# 3. FUNGSI EKSPOR PDF
# ==========================================
def buat_pdf(nama_pengguna, pilihan_gejala, hasil_diagnosa, kb):
    pdf = FPDF()
    pdf.add_page()
    
    # Judul
    pdf.set_font("Arial", 'B', 16)
    pdf.cell(190, 10, txt="HASIL DIAGNOSA PENYAKIT TANAMAN PADI", align='C')
    pdf.ln(10)
    
    # Data Diri
    pdf.set_font("Arial", '', 12)
    pdf.cell(190, 8, txt=f"Nama Petani / Pengguna : {nama_pengguna}")
    pdf.ln(8)
    pdf.cell(190, 8, txt=f"Tanggal Diagnosa       : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    pdf.ln(8)
    pdf.ln(5)
    
    # Gejala Terpilih
    pdf.set_font("Arial", 'B', 12)
    pdf.cell(190, 8, txt="Gejala yang dialami:")
    pdf.ln(8)
    pdf.set_font("Arial", '', 11)
    for kode_g in pilihan_gejala:
        pdf.set_x(10)
        pdf.multi_cell(190, 8, txt=f"- [{kode_g}] {kb['GEJALA'][kode_g]['nama']}")
    pdf.ln(5)
    
    # Hasil & Solusi
    pdf.set_font("Arial", 'B', 12)
    pdf.cell(190, 8, txt="Kesimpulan Diagnosa:")
    pdf.ln(8)
    pdf.set_font("Arial", '', 11)
    
    tertinggi = hasil_diagnosa[0]
    pdf.cell(190, 8, txt=f"Penyakit Teridentifikasi : {tertinggi['nama_penyakit']} ({tertinggi['kode_penyakit']})")
    pdf.ln(8)
    pdf.cell(190, 8, txt=f"Tingkat Keyakinan (CF)   : {tertinggi['persentase']:.2f}%")
    pdf.ln(8)
    pdf.ln(5)
    
    pdf.set_font("Arial", 'B', 12)
    pdf.cell(190, 8, txt="Solusi Penanganan:")
    pdf.ln(8)
    pdf.set_font("Arial", '', 11)
    pdf.set_x(10)
    pdf.multi_cell(190, 8, txt=tertinggi['solusi'])
    
    pdf_file_path = f"Laporan_{nama_pengguna.replace(' ', '_')}.pdf"
    pdf.output(pdf_file_path)
    
    with open(pdf_file_path, "rb") as f:
        bytes_pdf = f.read()
    b64 = base64.b64encode(bytes_pdf).decode()
    href = f'<a href="data:application/pdf;base64,{b64}" download="{pdf_file_path}" target="_blank">📥 Unduh Laporan PDF</a>'
    
    try:
        os.remove(pdf_file_path)
    except:
        pass
        
    return href


# ==========================================
# 4. MESIN INFERENSI & CERTAINTY FACTOR
# ==========================================
def hitung_cf(gejala_input):
    kb = st.session_state.kb_data
    ATURAN = kb["ATURAN"]
    cf_penyakit = {}
    
    for aturan in ATURAN:
        kode_g = aturan["gejala"]
        if kode_g in gejala_input:
            cf_user = gejala_input[kode_g]
            cf_pakar = aturan["cf_pakar"]
            kode_p = aturan["penyakit"]
            
            cf_he = cf_user * cf_pakar
            
            if kode_p not in cf_penyakit:
                cf_penyakit[kode_p] = []
            cf_penyakit[kode_p].append(cf_he)
            
    hasil_diagnosa = []
    for kode_p, list_cf in cf_penyakit.items():
        if len(list_cf) == 1:
            cf_akhir = list_cf[0]
        else:
            cf_combine = list_cf[0]
            for i in range(1, len(list_cf)):
                cf_combine = cf_combine + list_cf[i] * (1 - cf_combine)
            cf_akhir = cf_combine
            
        hasil_diagnosa.append({
            "kode_penyakit": kode_p,
            "nama_penyakit": kb["PENYAKIT"][kode_p]["nama"],
            "cf_akhir": cf_akhir,
            "persentase": cf_akhir * 100,
            "solusi": kb["PENYAKIT"][kode_p]["solusi"]
        })
        
    hasil_diagnosa = sorted(hasil_diagnosa, key=lambda x: x["persentase"], reverse=True)
    return hasil_diagnosa


# ==========================================
# 5. ANTARMUKA PENGGUNA (STREAMLIT UI)
# ==========================================
st.set_page_config(page_title="Sistem Pakar Padi", page_icon="🌾", layout="centered")

# Menggunakan UI asli Streamlit agar bersih, sederhana, dan 100% responsif dengan Dark/Light mode bawaan.
kb = st.session_state.kb_data

st.sidebar.title("🌾 Menu Sistem")
menu = st.sidebar.selectbox("Pilih Halaman", ["🔍 Diagnosa Penyakit", "📜 Riwayat Diagnosa", "⚙️ Panel Admin"])

if menu == "🔍 Diagnosa Penyakit":
    st.title("🌾 Diagnosa Penyakit Padi")
    st.write("Selamat datang! Ikuti langkah-langkah sederhana di bawah ini untuk mengetahui penyakit yang menyerang tanaman padi Anda.")
    st.write("")
    
    with st.container(border=True):
        st.subheader("1. Data Petani")
        nama_pengguna = st.text_input("Nama Lengkap:", placeholder="Masukkan nama Anda di sini...")

    with st.container(border=True):
        st.subheader("2. Pilih Gejala")
        st.write("Silakan centang semua gejala yang terlihat pada tanaman Anda:")
        
        # Grid Checkbox untuk Gejala (Jauh lebih rapi dan intuitif daripada Dropdown)
        pilihan_gejala = []
        gejala_keys = list(kb["GEJALA"].keys())
        
        # Buat 2 kolom agar rapi
        col1, col2 = st.columns(2)
        for i, kode_g in enumerate(gejala_keys):
            nama_g = kb["GEJALA"][kode_g]["nama"]
            with (col1 if i % 2 == 0 else col2):
                if st.checkbox(f"{kode_g} - {nama_g}", key=f"check_{kode_g}"):
                    pilihan_gejala.append(kode_g)

    if pilihan_gejala:
        with st.container(border=True):
            st.subheader("3. Tingkat Keyakinan")
            st.write("Seberapa yakin Anda dengan gejala yang baru saja dicentang?")
            
            gejala_input = {}
            opsi_keyakinan = {"Tidak Tahu": 0.2, "Kurang Yakin": 0.4, "Cukup Yakin": 0.6, "Yakin": 0.8, "Sangat Yakin": 1.0}
            
            for kode_g in pilihan_gejala:
                st.markdown(f"**{kode_g} - {kb['GEJALA'][kode_g]['nama']}**")
                
                c1, c2 = st.columns([1, 2])
                with c1:
                    gambar_url = kb['GEJALA'][kode_g].get('gambar', '')
                    if gambar_url:
                        st.image(gambar_url, use_container_width=True)
                with c2:
                    pilihan_user = st.select_slider(
                        "Tingkat Keyakinan:",
                        options=list(opsi_keyakinan.keys()),
                        value="Sangat Yakin",
                        key=f"slider_{kode_g}",
                        label_visibility="collapsed"
                    )
                    gejala_input[kode_g] = opsi_keyakinan[pilihan_user]
                st.write("---")
                
            if st.button("🚀 Proses Diagnosa", type="primary", use_container_width=True):
                if not nama_pengguna:
                    st.error("Silakan isi nama Anda terlebih dahulu pada Langkah 1.")
                else:
                    with st.spinner("Sedang menganalisa data dengan Mesin Inferensi..."):
                        hasil = hitung_cf(gejala_input)
                        
                    st.success("Diagnosa Selesai!")
                    st.subheader("📊 Hasil Diagnosa")
                    
                    if hasil:
                        tertinggi = hasil[0]
                        simpan_riwayat(nama_pengguna, pilihan_gejala, tertinggi['nama_penyakit'], tertinggi['persentase'])
                        
                        st.info(f"Penyakit Terdeteksi: **{tertinggi['nama_penyakit']}**\nTingkat Keyakinan (CF): **{tertinggi['persentase']:.2f}%**")
                        
                        st.markdown("**Solusi Penanganan:**")
                        st.write(tertinggi['solusi'])
                        
                        # Plotly
                        st.markdown("**Kemungkinan Penyakit Lainnya:**")
                        df_chart = pd.DataFrame(hasil)
                        fig = px.bar(
                            df_chart, x='persentase', y='nama_penyakit', orientation='h', 
                            labels={'persentase': 'Keyakinan (%)', 'nama_penyakit': 'Penyakit'},
                            color='persentase', color_continuous_scale='Greens'
                        )
                        st.plotly_chart(fig, use_container_width=True)
                        
                        # PDF
                        link_pdf = buat_pdf(nama_pengguna, pilihan_gejala, hasil, kb)
                        st.markdown(link_pdf, unsafe_allow_html=True)
                    else:
                        st.warning("Maaf, tidak ada penyakit yang cocok dengan aturan yang ada.")

elif menu == "📜 Riwayat Diagnosa":
    st.title("📜 Riwayat Diagnosa")
    df_riwayat = get_riwayat()
    if df_riwayat.empty:
        st.info("Belum ada data riwayat diagnosa.")
    else:
        st.dataframe(df_riwayat, use_container_width=True)

elif menu == "⚙️ Panel Admin":
    st.title("⚙️ Panel Admin")
    st.write("Manajemen Basis Pengetahuan")
    
    if 'logged_in' not in st.session_state:
        st.session_state.logged_in = False
        
    if not st.session_state.logged_in:
        with st.container(border=True):
            password = st.text_input("Password Admin (default: admin123)", type="password")
            if st.button("Masuk", type="primary"):
                if password == "admin123":
                    st.session_state.logged_in = True
                    st.rerun()
                else:
                    st.error("Password Salah!")
    else:
        if st.button("Log Out"):
            st.session_state.logged_in = False
            st.rerun()
            
        tabs = st.tabs(["📝 Gejala", "🦠 Penyakit", "⚖️ Aturan (Rules)"])
        
        # TAB GEJALA
        with tabs[0]:
            st.subheader("Daftar Gejala")
            df_g = pd.DataFrame([{"Kode": k, "Nama": v["nama"], "Gambar URL": v.get("gambar", "")} for k,v in kb["GEJALA"].items()])
            st.dataframe(df_g, use_container_width=True)
            
            with st.container(border=True):
                st.markdown("**Tambah Gejala Baru**")
                new_g_kode = st.text_input("Kode Gejala (Misal: G16)")
                new_g_nama = st.text_input("Nama Gejala")
                new_g_img = st.text_input("URL Gambar (Opsional)", value="https://placehold.co/600x400/4CAF50/FFFFFF")
                if st.button("Simpan Gejala", type="primary"):
                    if new_g_kode and new_g_nama:
                        kb["GEJALA"][new_g_kode] = {"nama": new_g_nama, "gambar": new_g_img}
                        save_data(kb)
                        st.success("Tersimpan!")
                        st.rerun()
            
            with st.container(border=True):
                st.markdown("**Hapus Gejala**")
                del_g_kode = st.selectbox("Pilih Gejala untuk dihapus", [""] + list(kb["GEJALA"].keys()))
                if st.button("Hapus Gejala"):
                    if del_g_kode in kb["GEJALA"]:
                        del kb["GEJALA"][del_g_kode]
                        save_data(kb)
                        st.success("Dihapus!")
                        st.rerun()
                        
        # TAB PENYAKIT
        with tabs[1]:
            st.subheader("Daftar Penyakit")
            df_p = pd.DataFrame([{"Kode": k, "Nama": v["nama"], "Solusi": v["solusi"]} for k,v in kb["PENYAKIT"].items()])
            st.dataframe(df_p, use_container_width=True)
            
            with st.container(border=True):
                st.markdown("**Tambah Penyakit Baru**")
                new_p_kode = st.text_input("Kode Penyakit (Misal: P06)")
                new_p_nama = st.text_input("Nama Penyakit")
                new_p_solusi = st.text_area("Solusi Penanganan")
                if st.button("Simpan Penyakit", type="primary"):
                    if new_p_kode and new_p_nama:
                        kb["PENYAKIT"][new_p_kode] = {"nama": new_p_nama, "solusi": new_p_solusi}
                        save_data(kb)
                        st.success("Tersimpan!")
                        st.rerun()
                        
            with st.container(border=True):
                st.markdown("**Hapus Penyakit**")
                del_p_kode = st.selectbox("Pilih Penyakit untuk dihapus", [""] + list(kb["PENYAKIT"].keys()))
                if st.button("Hapus Penyakit"):
                    if del_p_kode in kb["PENYAKIT"]:
                        del kb["PENYAKIT"][del_p_kode]
                        save_data(kb)
                        st.success("Dihapus!")
                        st.rerun()
                        
        # TAB ATURAN
        with tabs[2]:
            st.subheader("Daftar Aturan")
            st.dataframe(pd.DataFrame(kb["ATURAN"]), use_container_width=True)
            
            with st.container(border=True):
                st.markdown("**Tambah Aturan Baru**")
                a_kode = st.text_input("Kode Aturan (Misal: R16)")
                a_gejala = st.selectbox("Gejala", list(kb["GEJALA"].keys()), format_func=lambda x: f"{x} - {kb['GEJALA'][x]['nama']}")
                a_penyakit = st.selectbox("Penyakit Target", list(kb["PENYAKIT"].keys()), format_func=lambda x: f"{x} - {kb['PENYAKIT'][x]['nama']}")
                a_cf = st.number_input("Nilai CF Pakar (0.0 - 1.0)", 0.0, 1.0, 0.8, 0.1)
                
                if st.button("Simpan Aturan", type="primary"):
                    if a_kode:
                        kb["ATURAN"].append({"kode": a_kode, "gejala": a_gejala, "penyakit": a_penyakit, "cf_pakar": a_cf})
                        save_data(kb)
                        st.success("Tersimpan!")
                        st.rerun()
                        
            with st.container(border=True):
                st.markdown("**Hapus Aturan**")
                del_a_kode = st.selectbox("Pilih Kode Aturan untuk dihapus", [""] + [a["kode"] for a in kb["ATURAN"]])
                if st.button("Hapus Aturan"):
                    if del_a_kode:
                        kb["ATURAN"] = [a for a in kb["ATURAN"] if a["kode"] != del_a_kode]
                        save_data(kb)
                        st.success("Dihapus!")
                        st.rerun()
