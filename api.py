from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import json
import os
import sqlite3
from datetime import datetime
from fpdf import FPDF
import base64
import uuid
app = FastAPI(title="Pakar Padi API")

# Enable CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_FILE = 'knowledge_base.json'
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

def load_data():
    if not os.path.exists(DB_FILE):
        return {"GEJALA": {}, "PENYAKIT": {}, "ATURAN": []}
    with open(DB_FILE, 'r') as f:
        return json.load(f)

def save_kb(data):
    with open(DB_FILE, 'w') as f:
        json.dump(data, f, indent=4)

kb = load_data()

from typing import Dict

class DiagnoseRequest(BaseModel):
    nama_pengguna: str
    gejala_input: dict

class GejalaModel(BaseModel):
    kode: str
    nama: str
    gambar: str = ""
    gambar_levels: Dict[str, str] = {}

class PenyakitModel(BaseModel):
    kode: str
    nama: str
    solusi: str

class AturanModel(BaseModel):
    kode: str
    gejala: str
    penyakit: str
    cf_pakar: float

@app.get("/api/kb")
def get_kb():
    return kb

@app.post("/api/diagnose")
def diagnose(req: DiagnoseRequest):
    ATURAN = kb.get("ATURAN", [])
    cf_penyakit = {}
    
    for aturan in ATURAN:
        kode_g = aturan["gejala"]
        if kode_g in req.gejala_input:
            cf_user = req.gejala_input[kode_g]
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
    
    pdf_base64 = None
    if hasil_diagnosa:
        tertinggi = hasil_diagnosa[0]
        gejala_terpilih = list(req.gejala_input.keys())
        
        conn = sqlite3.connect(SQLITE_DB)
        c = conn.cursor()
        waktu = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        gejala_str = ", ".join(gejala_terpilih)
        c.execute("INSERT INTO riwayat (nama_pengguna, tanggal, gejala_dipilih, penyakit_tertinggi, persentase) VALUES (?, ?, ?, ?, ?)",
                  (req.nama_pengguna, waktu, gejala_str, tertinggi['nama_penyakit'], tertinggi['persentase']))
        conn.commit()
        conn.close()
        
        pdf = FPDF()
        pdf.add_page()
        
        # --- HEADER ---
        pdf.set_font("Arial", 'B', 16)
        pdf.set_text_color(46, 139, 87) # SeaGreen color
        pdf.cell(190, 10, txt="SISTEM PAKAR DIAGNOSA PENYAKIT PADI", align='C')
        pdf.ln(8)
        pdf.set_font("Arial", 'I', 10)
        pdf.set_text_color(100, 100, 100)
        pdf.cell(190, 6, txt="Laporan Resmi Hasil Analisis Mesin Inferensi (Certainty Factor)", align='C')
        pdf.ln(10)
        
        # Line break
        pdf.set_draw_color(46, 139, 87)
        pdf.set_line_width(0.5)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(5)
        
        # --- DATA DIRI ---
        pdf.set_text_color(0, 0, 0)
        pdf.set_font("Arial", 'B', 11)
        pdf.set_fill_color(240, 240, 240)
        pdf.cell(190, 8, txt=" INFORMASI PETANI & DIAGNOSA", border=1, fill=True, align='L')
        pdf.ln(10)
        
        pdf.set_font("Arial", 'B', 10)
        pdf.cell(40, 6, txt="Nama Petani")
        pdf.set_font("Arial", '', 10)
        pdf.cell(150, 6, txt=f": {req.nama_pengguna}")
        pdf.ln(6)
        
        pdf.set_font("Arial", 'B', 10)
        pdf.cell(40, 6, txt="Tanggal / Waktu")
        pdf.set_font("Arial", '', 10)
        pdf.cell(150, 6, txt=f": {waktu}")
        pdf.ln(10)
        
        # --- GEJALA ---
        pdf.set_font("Arial", 'B', 11)
        pdf.cell(190, 8, txt=" GEJALA YANG DIOBSERVASI", border=1, fill=True, align='L')
        pdf.ln(10)
        
        pdf.set_font("Arial", '', 10)
        for g_kode in gejala_terpilih:
            cf_val = req.gejala_input[g_kode]
            keyakinan_str = "Sangat Yakin"
            if cf_val == 0.8: keyakinan_str = "Yakin"
            elif cf_val == 0.6: keyakinan_str = "Cukup Yakin"
            elif cf_val == 0.4: keyakinan_str = "Kurang Yakin"
            elif cf_val == 0.2: keyakinan_str = "Tidak Tahu"
            
            pdf.set_x(10)
            pdf.multi_cell(190, 6, txt=f"- {kb['GEJALA'][g_kode]['nama']} [{g_kode}] (Keyakinan: {keyakinan_str})")
        pdf.ln(5)
        
        # --- HASIL DIAGNOSA ---
        pdf.set_font("Arial", 'B', 11)
        pdf.cell(190, 8, txt=" KESIMPULAN & HASIL ANALISIS", border=1, fill=True, align='L')
        pdf.ln(10)
        
        pdf.set_font("Arial", 'B', 12)
        pdf.set_text_color(220, 53, 69) # Red color for disease
        pdf.cell(190, 8, txt=f"Penyakit Utama : {tertinggi['nama_penyakit']} ({tertinggi['kode_penyakit']})")
        pdf.ln(8)
        
        pdf.set_font("Arial", 'B', 11)
        pdf.set_text_color(0, 0, 0)
        pdf.cell(190, 8, txt=f"Tingkat Kepercayaan (CF) : {tertinggi['persentase']:.2f}%")
        pdf.ln(10)
        
        if len(hasil_diagnosa) > 1:
            pdf.set_font("Arial", 'B', 10)
            pdf.cell(190, 6, txt="Kemungkinan Penyakit Lainnya:")
            pdf.ln(6)
            pdf.set_font("Arial", '', 10)
            for hd in hasil_diagnosa[1:3]: # max 2 others
                pdf.cell(190, 6, txt=f"- {hd['nama_penyakit']} ({hd['persentase']:.2f}%)")
            pdf.ln(8)
            
        # --- SOLUSI ---
        pdf.set_font("Arial", 'B', 11)
        pdf.cell(190, 8, txt=" REKOMENDASI PENANGANAN", border=1, fill=True, align='L')
        pdf.ln(10)
        
        pdf.set_font("Arial", '', 10)
        pdf.set_x(10)
        pdf.multi_cell(190, 6, txt=tertinggi['solusi'])
        pdf.ln(15)
        
        # --- GRAFIK BAR ---
        # Draw a custom horizontal bar chart using PDF primitives
        # Check if we need to add a new page so the chart isn't cut off
        if pdf.get_y() > 220:
            pdf.add_page()
            
        pdf.set_font("Arial", 'B', 11)
        pdf.set_fill_color(240, 240, 240)
        pdf.set_text_color(0, 0, 0)
        pdf.cell(190, 8, txt=" GRAFIK PROBABILITAS PENYAKIT", border=1, fill=True, align='L')
        pdf.ln(15)
        
        chart_x = 15
        chart_y = pdf.get_y()
        max_bar_width = 130 # 130mm = 100%
        
        # Vertical Axis Line
        pdf.set_draw_color(200, 200, 200)
        pdf.set_line_width(0.3)
        pdf.line(chart_x + 40, chart_y, chart_x + 40, chart_y + (len(hasil_diagnosa) * 12))
        
        for i, hd in enumerate(hasil_diagnosa):
            y_pos = chart_y + (i * 12)
            
            # Y-Axis Label
            pdf.set_font("Arial", '', 9)
            pdf.set_text_color(0, 0, 0)
            pdf.set_xy(chart_x, y_pos)
            pdf.cell(38, 6, txt=f"{hd['kode_penyakit']} - {hd['nama_penyakit'][:15]}...", align='R')
            
            bar_w = (hd['persentase'] / 100) * max_bar_width
            
            # Highlight top disease with Red, others Green
            if i == 0:
                pdf.set_fill_color(220, 53, 69)
            else:
                pdf.set_fill_color(46, 139, 87)
                
            pdf.rect(chart_x + 42, y_pos + 1, bar_w, 4, style='F')
            
            # Value Label
            pdf.set_font("Arial", 'B', 8)
            pdf.set_text_color(100, 100, 100)
            pdf.set_xy(chart_x + 42 + bar_w + 2, y_pos)
            pdf.cell(20, 6, txt=f"{hd['persentase']:.2f}%")
            
        pdf.set_y(chart_y + (len(hasil_diagnosa) * 12) + 15)
        
        # --- FOOTER ---
        pdf.set_y(-30)
        pdf.set_font("Arial", 'I', 8)
        pdf.set_text_color(128, 128, 128)
        pdf.cell(0, 10, "Laporan ini dihasilkan secara otomatis oleh Mesin Inferensi Sistem Pakar Padi.", 0, 1, 'C')
        pdf.cell(0, 5, "Disarankan untuk berkonsultasi dengan penyuluh pertanian setempat untuk penanganan lebih lanjut.", 0, 1, 'C')
        
        pdf_file_path = f"Laporan_Temp.pdf"
        pdf.output(pdf_file_path)
        with open(pdf_file_path, "rb") as f:
            pdf_base64 = base64.b64encode(f.read()).decode()
        os.remove(pdf_file_path)

    return {
        "success": True if hasil_diagnosa else False,
        "results": hasil_diagnosa,
        "pdf_base64": pdf_base64
    }

@app.get("/api/history")
def get_history():
    conn = sqlite3.connect(SQLITE_DB)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM riwayat ORDER BY id DESC")
    rows = c.fetchall()
    conn.close()
    return [dict(row) for row in rows]

# --- ADMIN CRUD ENDPOINTS ---

@app.post("/api/gejala")
def add_gejala(g: GejalaModel):
    def save_b64(b64str, suffix=""):
        if b64str.startswith("data:image"):
            try:
                header, encoded = b64str.split(",", 1)
                ext = "jpg"
                if "png" in header: ext = "png"
                filename = f"{g.kode}{suffix}_{uuid.uuid4().hex[:8]}.{ext}"
                filepath = os.path.join("frontend", "public", "images", filename)
                os.makedirs(os.path.dirname(filepath), exist_ok=True)
                with open(filepath, "wb") as f:
                    f.write(base64.b64decode(encoded))
                return f"/images/{filename}"
            except Exception as e:
                print("Error saving image:", e)
        return b64str

    g_gambar = save_b64(g.gambar, "_base")
    g_levels = {}
    for lvl, val in g.gambar_levels.items():
        if val:
            g_levels[lvl] = save_b64(val, f"_lvl_{lvl}")
            
    kb["GEJALA"][g.kode] = {"nama": g.nama, "gambar": g_gambar, "gambar_levels": g_levels}
    save_kb(kb)
    return {"success": True}

@app.delete("/api/gejala/{kode}")
def delete_gejala(kode: str):
    if kode in kb["GEJALA"]:
        del kb["GEJALA"][kode]
        save_kb(kb)
    return {"success": True}

@app.post("/api/penyakit")
def add_penyakit(p: PenyakitModel):
    kb["PENYAKIT"][p.kode] = {"nama": p.nama, "solusi": p.solusi}
    save_kb(kb)
    return {"success": True}

@app.delete("/api/penyakit/{kode}")
def delete_penyakit(kode: str):
    if kode in kb["PENYAKIT"]:
        del kb["PENYAKIT"][kode]
        save_kb(kb)
    return {"success": True}

@app.post("/api/aturan")
def add_aturan(a: AturanModel):
    # Remove existing rule with same code if updating
    kb["ATURAN"] = [x for x in kb["ATURAN"] if x["kode"] != a.kode]
    kb["ATURAN"].append({"kode": a.kode, "gejala": a.gejala, "penyakit": a.penyakit, "cf_pakar": a.cf_pakar})
    save_kb(kb)
    return {"success": True}

@app.delete("/api/aturan/{kode}")
def delete_aturan(kode: str):
    kb["ATURAN"] = [x for x in kb["ATURAN"] if x["kode"] != kode]
    save_kb(kb)
    return {"success": True}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
