import React, { useState, useEffect, useCallback } from 'react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, Cell } from 'recharts';
import Cropper from 'react-easy-crop';
import './index.css';

const createImage = (url) =>
  new Promise((resolve, reject) => {
    const image = new Image();
    image.addEventListener('load', () => resolve(image));
    image.addEventListener('error', (error) => reject(error));
    image.setAttribute('crossOrigin', 'anonymous');
    image.src = url;
  });

const getCroppedImg = async (imageSrc, pixelCrop) => {
  const image = await createImage(imageSrc);
  const canvas = document.createElement('canvas');
  const ctx = canvas.getContext('2d');
  canvas.width = pixelCrop.width;
  canvas.height = pixelCrop.height;
  ctx.drawImage(
    image,
    pixelCrop.x, pixelCrop.y, pixelCrop.width, pixelCrop.height,
    0, 0, pixelCrop.width, pixelCrop.height
  );
  return canvas.toDataURL('image/jpeg');
};

const API_URL = 'http://localhost:8000/api';

const opsiKeyakinan = [
  { label: "Tidak Tahu", value: 0.2 },
  { label: "Kurang Yakin", value: 0.4 },
  { label: "Cukup Yakin", value: 0.6 },
  { label: "Yakin", value: 0.8 },
  { label: "Sangat Yakin", value: 1.0 }
];

function App() {
  const [currentTab, setCurrentTab] = useState('HOME'); // HOME, DIAGNOSA, RIWAYAT, ADMIN
  
  // Knowledge Base State
  const [kb, setKb] = useState({ GEJALA: {}, PENYAKIT: {}, ATURAN: [] });
  
  // Diagnosa State
  const [nama, setNama] = useState('');
  const [selectedGejala, setSelectedGejala] = useState([]);
  const [keyakinan, setKeyakinan] = useState({});
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [allResults, setAllResults] = useState([]);
  const [pdfLink, setPdfLink] = useState(null);

  // Riwayat State
  const [history, setHistory] = useState([]);

  // Admin State
  const [adminLoggedIn, setAdminLoggedIn] = useState(false);
  const [adminPwd, setAdminPwd] = useState('');
  const [adminSubTab, setAdminSubTab] = useState('GEJALA');
  const [adminViewMode, setAdminViewMode] = useState('LIST'); // 'LIST', 'ADD', 'EDIT'

  const [editMode, setEditMode] = useState(false);

  // Admin Form States
  const [fGejala, setFGejala] = useState({ kode: '', nama: '', gambar: '', gambar_levels: {'0.2':'', '0.4':'', '0.6':'', '0.8':'', '1.0':''} });
  const [fPenyakit, setFPenyakit] = useState({ kode: '', nama: '', solusi: '' });
  const [fAturan, setFAturan] = useState({ kode: '', gejala: '', penyakit: '', cf_pakar: 0.8 });

  // Cropper State
  const [crop, setCrop] = useState({ x: 0, y: 0 });
  const [zoom, setZoom] = useState(1);
  const [imageSrc, setImageSrc] = useState(null);
  const [cropTarget, setCropTarget] = useState(null);
  const [croppedAreaPixels, setCroppedAreaPixels] = useState(null);

  const onCropComplete = useCallback((croppedArea, croppedAreaPixels) => {
    setCroppedAreaPixels(croppedAreaPixels);
  }, []);

  const handleFileChange = async (e, targetLevel = 'base') => {
    if (e.target.files && e.target.files.length > 0) {
      const file = e.target.files[0];
      setCropTarget(targetLevel);
      let imageDataUrl = await new Promise((resolve) => {
        let reader = new FileReader();
        reader.onload = () => resolve(reader.result);
        reader.readAsDataURL(file);
      });
      setImageSrc(imageDataUrl);
    }
  };

  const showCroppedImage = async () => {
    try {
      const croppedImage = await getCroppedImg(imageSrc, croppedAreaPixels);
      if (cropTarget === 'base') {
        setFGejala({ ...fGejala, gambar: croppedImage });
      } else {
        setFGejala({ ...fGejala, gambar_levels: { ...fGejala.gambar_levels, [cropTarget]: croppedImage } });
      }
      setImageSrc(null); // close cropper
    } catch (e) {
      console.error(e);
    }
  };

  const fetchKB = () => {
    fetch(`${API_URL}/kb`)
      .then(res => res.json())
      .then(data => {
        setKb(data);
        const initialKeyakinan = {};
        Object.keys(data.GEJALA).forEach(k => {
          initialKeyakinan[k] = 1.0;
        });
        setKeyakinan(initialKeyakinan);
      })
      .catch(err => console.error("Error fetching KB:", err));
  };

  const fetchHistory = () => {
    fetch(`${API_URL}/history`)
      .then(res => res.json())
      .then(data => setHistory(data))
      .catch(err => console.error(err));
  };

  useEffect(() => {
    fetchKB();
  }, []);

  // --- DIAGNOSA LOGIC ---
  const handleCheckboxChange = (kode) => {
    setSelectedGejala(prev => 
      prev.includes(kode) ? prev.filter(k => k !== kode) : [...prev, kode]
    );
  };

  const handleSliderChange = (kode, value) => {
    setKeyakinan(prev => ({ ...prev, [kode]: parseFloat(value) }));
  };

  const submitDiagnosa = () => {
    if (!nama.trim()) { alert("⚠️ Harap masukkan Nama Petani!"); return; }
    if (selectedGejala.length === 0) { alert("⚠️ Harap pilih minimal 1 gejala!"); return; }

    setLoading(true);
    const gejala_input = {};
    selectedGejala.forEach(kode => { gejala_input[kode] = keyakinan[kode]; });

    fetch(`${API_URL}/diagnose`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ nama_pengguna: nama, gejala_input })
    })
      .then(res => res.json())
      .then(data => {
        setLoading(false);
        if (data.success) {
          setResult(data.results[0]);
          setAllResults(data.results);
          if(data.pdf_base64) setPdfLink(`data:application/pdf;base64,${data.pdf_base64}`);
        } else {
          alert("Tidak ada penyakit yang cocok dengan gejala tersebut.");
        }
      })
      .catch(err => {
        setLoading(false);
        alert("Gagal terhubung ke Server Mesin Inferensi!");
      });
  };

  // --- ADMIN LOGIC ---
  const handleAdminLogin = (e) => {
    e.preventDefault();
    if (adminPwd === 'admin123') setAdminLoggedIn(true);
    else alert('Password Salah!');
  };

  const apiCall = (endpoint, method, body = null) => {
    return fetch(`${API_URL}${endpoint}`, {
      method,
      headers: { 'Content-Type': 'application/json' },
      body: body ? JSON.stringify(body) : null
    }).then(res => res.json()).then(() => fetchKB());
  };

  const getDynamicImage = (kode, val) => {
    const g = kb.GEJALA[kode];
    if (g && g.gambar_levels && g.gambar_levels[String(val)]) {
      return g.gambar_levels[String(val)];
    }
    
    let ext = (kode === "G01") ? "jpg" : "png";
    let filename = `tidak_tahu.${ext}`;
    if (val === 0.2) filename = `tidak_tahu.${ext}`;
    if (val === 0.4) filename = `kurang_yakin.${ext}`;
    if (val === 0.6) filename = `cukup_yakin.${ext}`;
    if (val === 0.8) filename = `yakin.${ext}`;
    if (val === 1.0) filename = `sangat_yakin.${ext}`;
    
    return `/images/${kode}/${filename}`;
  };

  const handleImageError = (e, baseImage, kode, val) => {
    e.target.onerror = null; // Prevent infinite loop
    if (baseImage && baseImage.includes('placehold.co')) {
      let color = '4CAF50';
      let label = 'Tingkat';
      if (val === 0.2) { color = 'A5D6A7'; label = 'Ringan'; }
      if (val === 0.4) { color = 'FFC107'; label = 'Mulai+Tampak'; }
      if (val === 0.6) { color = 'FF9800'; label = 'Sedang'; }
      if (val === 0.8) { color = 'F44336'; label = 'Parah'; }
      if (val === 1.0) { color = 'B71C1C'; label = 'Sangat+Parah'; }
      e.target.src = `https://placehold.co/600x400/${color}/FFFFFF?text=${kode}+-+${label}`;
    } else {
      e.target.src = baseImage;
    }
  };

  return (
    <div className="main-wrapper">
      <header className="app-header">
        <div className="app-header-logo">
          <span style={{fontSize: '1.6rem'}}>🌾</span>
          <div>
            <h1>PadiExpert</h1>
          </div>
        </div>
        <div className="header-nav">
          <button 
            className={currentTab === 'HOME' ? 'header-nav-btn active' : 'header-nav-btn'} 
            onClick={() => setCurrentTab('HOME')}
          >🏠 Beranda</button>
          <button 
            className={currentTab === 'DIAGNOSA' ? 'header-nav-btn active' : 'header-nav-btn'} 
            onClick={() => setCurrentTab('DIAGNOSA')}
          >🔍 Diagnosa</button>
          <button 
            className={currentTab === 'RIWAYAT' ? 'header-nav-btn active' : 'header-nav-btn'} 
            onClick={() => { setCurrentTab('RIWAYAT'); fetchHistory(); }}
          >📜 Riwayat</button>
          <button 
            className={currentTab === 'ADMIN' ? 'header-nav-btn active' : 'header-nav-btn'} 
            onClick={() => setCurrentTab('ADMIN')}
          >⚙️ Panel Admin</button>
        </div>
      </header>

      <div className="container">

      {/* ======================= TAB HOME ======================= */}
      {currentTab === 'HOME' && (
        <div style={{ textAlign: 'center', padding: '4rem 1rem', background: 'linear-gradient(135deg, rgba(76, 175, 80, 0.1), rgba(46, 139, 87, 0.2))', borderRadius: '16px', boxShadow: '0 10px 30px rgba(0,0,0,0.05)', marginBottom: '2rem' }}>
          <h1 style={{ fontSize: '3.5rem', color: '#2E8B57', marginBottom: '1rem', fontWeight: '800', lineHeight: '1.2' }}>Sistem Pakar Diagnosa<br/>Penyakit Padi</h1>
          <p style={{ fontSize: '1.2rem', color: '#555', maxWidth: '700px', margin: '0 auto 2.5rem', lineHeight: '1.6' }}>
            Konsultasikan gejala pada tanaman padi Anda ke dalam sistem pakar cerdas kami. Dapatkan analisis instan beserta persentase kepastian (Certainty Factor) untuk melindungi hasil panen Anda.
          </p>
          <button 
            className="btn-primary" 
            style={{ fontSize: '1.25rem', padding: '1.2rem 3rem', borderRadius: '50px', boxShadow: '0 8px 20px rgba(76, 175, 80, 0.4)', transition: 'all 0.3s ease', border: 'none', cursor: 'pointer', fontWeight: 'bold' }}
            onClick={() => setCurrentTab('DIAGNOSA')}
            onMouseOver={e => { e.currentTarget.style.transform = 'translateY(-4px)'; e.currentTarget.style.boxShadow = '0 12px 25px rgba(76, 175, 80, 0.5)'; }}
            onMouseOut={e => { e.currentTarget.style.transform = 'translateY(0)'; e.currentTarget.style.boxShadow = '0 8px 20px rgba(76, 175, 80, 0.4)'; }}
          >
            Mulai Konsultasi Sekarang 🚀
          </button>
          
          <div style={{ display: 'flex', justifyContent: 'center', gap: '2rem', marginTop: '4rem', flexWrap: 'wrap' }}>
            <div style={{ background: '#fff', padding: '2.5rem', borderRadius: '16px', width: '260px', boxShadow: '0 5px 20px rgba(0,0,0,0.08)', transition: 'transform 0.3s', cursor: 'default' }} onMouseOver={e=>e.currentTarget.style.transform='translateY(-5px)'} onMouseOut={e=>e.currentTarget.style.transform='translateY(0)'}>
              <div style={{ fontSize: '3.5rem', marginBottom: '1rem' }}>🔬</div>
              <h3 style={{ color: '#333', marginBottom: '0.5rem' }}>Akurasi Pakar</h3>
              <p style={{ color: '#777', fontSize: '0.95rem', lineHeight: '1.5' }}>Menggunakan algoritma Certainty Factor untuk kepastian diagnosis.</p>
            </div>
            <div style={{ background: '#fff', padding: '2.5rem', borderRadius: '16px', width: '260px', boxShadow: '0 5px 20px rgba(0,0,0,0.08)', transition: 'transform 0.3s', cursor: 'default' }} onMouseOver={e=>e.currentTarget.style.transform='translateY(-5px)'} onMouseOut={e=>e.currentTarget.style.transform='translateY(0)'}>
              <div style={{ fontSize: '3.5rem', marginBottom: '1rem' }}>📸</div>
              <h3 style={{ color: '#333', marginBottom: '0.5rem' }}>Visual Cerdas</h3>
              <p style={{ color: '#777', fontSize: '0.95rem', lineHeight: '1.5' }}>Gambar gejala disesuaikan secara real-time dengan tingkat keparahan.</p>
            </div>
            <div style={{ background: '#fff', padding: '2.5rem', borderRadius: '16px', width: '260px', boxShadow: '0 5px 20px rgba(0,0,0,0.08)', transition: 'transform 0.3s', cursor: 'default' }} onMouseOver={e=>e.currentTarget.style.transform='translateY(-5px)'} onMouseOut={e=>e.currentTarget.style.transform='translateY(0)'}>
              <div style={{ fontSize: '3.5rem', marginBottom: '1rem' }}>📄</div>
              <h3 style={{ color: '#333', marginBottom: '0.5rem' }}>Laporan PDF</h3>
              <p style={{ color: '#777', fontSize: '0.95rem', lineHeight: '1.5' }}>Unduh hasil diagnosa dan solusi dalam format dokumen resmi.</p>
            </div>
          </div>
        </div>
      )}

      {/* ======================= TAB DIAGNOSA ======================= */}
      {currentTab === 'DIAGNOSA' && (
        !result ? (
          <>
            <div className="card">
              <h2 className="card-title">1. Data Petani</h2>
              <p style={{ fontSize: '0.9rem', color: '#666', marginBottom: '1rem' }}>Silakan masukkan nama Anda untuk keperluan pencatatan riwayat konsultasi dan pembuatan laporan akhir (PDF).</p>
              <div className="input-group">
                <label>Nama Lengkap</label>
                <input type="text" className="text-input" placeholder="Masukkan nama Anda..." value={nama} onChange={e => setNama(e.target.value)} />
              </div>
            </div>

            <div className="card">
              <h2 className="card-title">2. Pilih Gejala yang Dialami</h2>
              <p style={{ fontSize: '0.9rem', color: '#666', marginBottom: '1rem' }}>Centang semua gejala yang saat ini sedang menyerang atau terlihat pada tanaman padi Anda. Anda bisa memilih lebih dari satu gejala.</p>
              <div className="checkbox-grid">
                {Object.keys(kb.GEJALA).map(kode => (
                  <label key={kode} className="checkbox-item">
                    <input type="checkbox" checked={selectedGejala.includes(kode)} onChange={() => handleCheckboxChange(kode)} />
                    <span><b>{kode}</b> - {kb.GEJALA[kode].nama}</span>
                  </label>
                ))}
              </div>
            </div>

            {selectedGejala.length > 0 && (
              <div className="card">
                <h2 className="card-title">3. Tingkat Keparahan / Keyakinan Gejala</h2>
                <p style={{ fontSize: '0.9rem', color: '#666', marginBottom: '1.5rem' }}>Geser tuas (slider) di bawah ini untuk menentukan seberapa parah gejala tersebut muncul di lapangan. Perhatikan gambar ilustrasi yang akan menyesuaikan otomatis untuk membantu identifikasi Anda.</p>
                <div className="slider-container">
                  {selectedGejala.map(kode => (
                    <div key={kode} className="slider-card">
                      <h4>{kode} - {kb.GEJALA[kode].nama}</h4>
                      <div className="slider-flex">
                        {kb.GEJALA[kode].gambar && <img src={getDynamicImage(kode, keyakinan[kode])} alt={kode} style={{ transition: 'all 0.3s ease' }} onError={(e) => handleImageError(e, kb.GEJALA[kode].gambar, kode, keyakinan[kode])} />}
                        <div style={{flex: 1}}>
                          <input type="range" min="0" max="4" step="1" className="range-input" 
                            value={opsiKeyakinan.findIndex(o => o.value === keyakinan[kode])}
                            onChange={(e) => handleSliderChange(kode, opsiKeyakinan[e.target.value].value)}
                          />
                          <div className="range-labels">
                            {opsiKeyakinan.map((opt, i) => (
                              <span key={i} style={{
                                fontWeight: keyakinan[kode] === opt.value ? 'bold' : 'normal',
                                color: keyakinan[kode] === opt.value ? '#2E8B57' : '#A0AEC0'
                              }}>{opt.label}</span>
                            ))}
                          </div>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
                <button className="btn-primary" style={{width: '100%', marginTop: '2rem'}} onClick={submitDiagnosa} disabled={loading}>
                  {loading ? "⚙️ Mesin Inferensi Bekerja..." : "🚀 Proses Diagnosa Sekarang"}
                </button>
              </div>
            )}
          </>
        ) : (
          <div className="card">
            <h2 className="card-title">📝 Kesimpulan Diagnosa</h2>
            <div className="result-box">
              <h2>Penyakit Terdeteksi:</h2>
              <h2 style={{fontSize: "2.5rem", color: "#112B1C"}}>{result.nama_penyakit} ({result.kode_penyakit})</h2>
              <p style={{marginTop: "1.5rem"}}>Tingkat Keyakinan Akhir:</p>
              <h1>{result.persentase.toFixed(2)}%</h1>
              
              {allResults && allResults.length > 0 && (
                <div style={{width: '100%', height: 300, marginTop: '2.5rem', marginBottom: '1.5rem'}}>
                  <h3 style={{marginBottom: '1rem', color: '#2D3748', fontSize: '1.2rem'}}>📊 Grafik Probabilitas Semua Penyakit</h3>
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={allResults} layout="vertical" margin={{ top: 5, right: 30, left: 10, bottom: 5 }}>
                      <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                      <XAxis type="number" domain={[0, 100]} />
                      <YAxis dataKey="kode_penyakit" type="category" width={50} tick={{fontSize: 14, fontWeight: 'bold'}} />
                      <Tooltip formatter={(value) => `${value.toFixed(2)}%`} />
                      <Bar dataKey="persentase" radius={[0, 4, 4, 0]}>
                        {allResults.map((entry, index) => (
                          <Cell key={`cell-${index}`} fill={index === 0 ? '#E53E3E' : '#2E8B57'} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
              
              <div className="solution-box">
                <h3 style={{marginBottom: "0.5rem", color: "#2E8B57"}}>🛠️ Solusi Penanganan:</h3>
                <p>{result.solusi}</p>
              </div>
              
              {pdfLink && <a href={pdfLink} download={`Laporan_${nama}.pdf`} className="download-btn">📥 Unduh Laporan PDF</a>}

              <div style={{marginTop: "2rem"}}>
                <button className="btn-primary" style={{background: "#718096"}} onClick={() => { setResult(null); setSelectedGejala([]); }}>🔄 Diagnosa Ulang</button>
              </div>
            </div>
          </div>
        )
      )}

      {/* ======================= TAB RIWAYAT ======================= */}
      {currentTab === 'RIWAYAT' && (
        <div className="card">
          <h2 className="card-title">📜 Riwayat Diagnosa</h2>
          {history.length === 0 ? <p>Belum ada riwayat.</p> : (
            <div className="table-container">
              <table className="data-table">
                <thead>
                  <tr><th>ID</th><th>Tanggal</th><th>Nama Petani</th><th>Penyakit Terdeteksi</th><th>Keyakinan</th></tr>
                </thead>
                <tbody>
                  {history.map(row => (
                    <tr key={row.id}>
                      <td>{row.id}</td><td>{row.tanggal}</td><td>{row.nama_pengguna}</td>
                      <td><b>{row.penyakit_tertinggi}</b></td><td>{row.persentase.toFixed(2)}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* ======================= TAB ADMIN ======================= */}
      {currentTab === 'ADMIN' && (
        <div className="card">
          <h2 className="card-title">⚙️ Panel Admin Basis Pengetahuan</h2>
          
          {!adminLoggedIn ? (
            <form onSubmit={handleAdminLogin} style={{maxWidth: '400px', margin: '2rem auto', textAlign: 'center'}}>
              <div className="input-group" style={{textAlign: 'left'}}>
                <label>Password Admin</label>
                <input type="password" required className="text-input" placeholder="Masukkan password (admin123)" value={adminPwd} onChange={e => setAdminPwd(e.target.value)} />
              </div>
              <button type="submit" className="btn-primary">Masuk Panel</button>
            </form>
          ) : (
            <>
              <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem'}}>
                <div className="nav-tabs" style={{marginBottom: 0}}>
                  <button className={adminSubTab === 'GEJALA' ? 'nav-btn active' : 'nav-btn'} onClick={() => { setAdminSubTab('GEJALA'); setAdminViewMode('LIST'); }}>Gejala</button>
                  <button className={adminSubTab === 'PENYAKIT' ? 'nav-btn active' : 'nav-btn'} onClick={() => { setAdminSubTab('PENYAKIT'); setAdminViewMode('LIST'); }}>Penyakit</button>
                  <button className={adminSubTab === 'ATURAN' ? 'nav-btn active' : 'nav-btn'} onClick={() => { setAdminSubTab('ATURAN'); setAdminViewMode('LIST'); }}>Aturan (Rules)</button>
                </div>
                <button className="btn-danger" onClick={() => setAdminLoggedIn(false)}>Log Out</button>
              </div>

              {adminSubTab === 'GEJALA' && (
                <div>
                  {adminViewMode === 'LIST' ? (
                    <>
                      <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem'}}>
                        <h3>Daftar Gejala</h3>
                        <button className="btn-primary" onClick={() => { setFGejala({ kode: '', nama: '', gambar: '', gambar_levels: {'0.2':'', '0.4':'', '0.6':'', '0.8':'', '1.0':''} }); setEditMode(false); setAdminViewMode('ADD'); }}>+ Tambah Gejala</button>
                      </div>
                      <div className="table-container">
                        <table className="data-table">
                          <thead><tr><th>Kode</th><th>Nama</th><th>Aksi</th></tr></thead>
                          <tbody>
                            {Object.keys(kb.GEJALA).map(k => (
                              <tr key={k}><td>{k}</td><td>{kb.GEJALA[k].nama}</td>
                              <td style={{display: 'flex', gap: '5px'}}>
                                <button className="btn-primary" style={{padding: '0.3rem 0.6rem', fontSize: '0.8rem'}} onClick={() => {
                                  setFGejala({ kode: k, nama: kb.GEJALA[k].nama, gambar: kb.GEJALA[k].gambar || '', gambar_levels: kb.GEJALA[k].gambar_levels || {'0.2':'', '0.4':'', '0.6':'', '0.8':'', '1.0':''} });
                                  setEditMode(true);
                                  setAdminViewMode('EDIT');
                                }}>Edit</button>
                                <button className="btn-danger" style={{padding: '0.3rem 0.6rem', fontSize: '0.8rem'}} onClick={() => apiCall(`/gejala/${k}`, 'DELETE')}>Hapus</button>
                              </td></tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </>
                  ) : (
                    <div style={{maxWidth: '800px', margin: '0 auto'}}>
                      <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem'}}>
                        <h3>{editMode ? 'Edit Gejala' : 'Tambah Gejala Baru'}</h3>
                        <button className="btn-danger" onClick={() => setAdminViewMode('LIST')}>&larr; Kembali</button>
                      </div>
                      <div className="input-group"><label>Kode (Misal: G16)</label><input className="text-input" value={fGejala.kode} disabled={editMode} onChange={e => setFGejala({...fGejala, kode: e.target.value})}/></div>
                      <div className="input-group"><label>Nama Gejala</label><input className="text-input" value={fGejala.nama} onChange={e => setFGejala({...fGejala, nama: e.target.value})}/></div>
                      <div className="input-group">
                        <label>Gambar Utama (Default)</label>
                        <input type="file" accept="image/*" onChange={(e) => handleFileChange(e, 'base')} className="text-input" style={{marginBottom: '0.5rem'}} />
                        <input className="text-input" value={fGejala.gambar} onChange={e => setFGejala({...fGejala, gambar: e.target.value})} placeholder="Atau paste URL di sini..."/>
                        {fGejala.gambar && fGejala.gambar.startsWith('data:image') && <p style={{fontSize: '0.85rem', color: '#2E8B57', marginTop: '5px'}}>✔️ Gambar sudah di-crop dan siap disimpan!</p>}
                      </div>

                      <h4 style={{marginTop: '1.5rem', marginBottom: '0.5rem', color: '#555'}}>Gambar per Tingkat Keyakinan:</h4>
                      <div style={{display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px', marginBottom: '1rem'}}>
                        {opsiKeyakinan.map(opt => (
                          <div key={opt.value} className="input-group" style={{marginBottom: '0'}}>
                            <label style={{fontSize: '0.85rem'}}>{opt.label}</label>
                            <input type="file" accept="image/*" onChange={(e) => handleFileChange(e, String(opt.value))} className="text-input" style={{padding: '0.4rem', fontSize: '0.8rem'}} />
                            {fGejala.gambar_levels && fGejala.gambar_levels[String(opt.value)] && <span style={{fontSize: '0.8rem', color: '#2E8B57'}}>✔️ Tersedia</span>}
                          </div>
                        ))}
                      </div>

                      {imageSrc && (
                        <div style={{ position: 'fixed', top: 0, left: 0, right: 0, bottom: 0, backgroundColor: 'rgba(0,0,0,0.85)', zIndex: 9999, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center' }}>
                          <div style={{ position: 'relative', width: '90%', maxWidth: '800px', height: '60vh', backgroundColor: '#333', borderRadius: '8px 8px 0 0', overflow: 'hidden' }}>
                            <Cropper
                              image={imageSrc}
                              crop={crop}
                              zoom={zoom}
                              aspect={4 / 3}
                              onCropChange={setCrop}
                              onCropComplete={onCropComplete}
                              onZoomChange={setZoom}
                            />
                          </div>
                          <div style={{ padding: '20px', width: '90%', maxWidth: '800px', backgroundColor: '#fff', display: 'flex', gap: '15px', alignItems: 'center', borderRadius: '0 0 8px 8px' }}>
                            <label style={{fontWeight: 'bold'}}>Zoom:</label>
                            <input type="range" value={zoom} min={1} max={3} step={0.1} onChange={(e) => setZoom(e.target.value)} style={{flex: 1, cursor: 'pointer'}} />
                            <button onClick={showCroppedImage} className="btn-primary" style={{marginLeft: 'auto'}}>✂️ Simpan Potongan</button>
                            <button onClick={() => setImageSrc(null)} className="btn-danger">Batal</button>
                          </div>
                        </div>
                      )}
                      
                      <div style={{display: 'flex', gap: '10px', marginTop: '1rem'}}>
                        <button className="btn-primary" onClick={() => {
                          if(fGejala.kode && fGejala.nama) { apiCall('/gejala', 'POST', fGejala); setAdminViewMode('LIST'); }
                        }}>{editMode ? 'Update Gejala' : 'Simpan Gejala'}</button>
                      </div>
                    </div>
                  )}
                </div>
              )}

              {adminSubTab === 'PENYAKIT' && (
                <div>
                  {adminViewMode === 'LIST' ? (
                    <>
                      <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem'}}>
                        <h3>Daftar Penyakit</h3>
                        <button className="btn-primary" onClick={() => { setFPenyakit({ kode: '', nama: '', solusi: '' }); setEditMode(false); setAdminViewMode('ADD'); }}>+ Tambah Penyakit</button>
                      </div>
                      <div className="table-container">
                        <table className="data-table">
                          <thead><tr><th>Kode</th><th>Nama Penyakit</th><th>Aksi</th></tr></thead>
                          <tbody>
                            {Object.keys(kb.PENYAKIT).map(k => (
                              <tr key={k}><td>{k}</td><td>{kb.PENYAKIT[k].nama}</td>
                              <td style={{display: 'flex', gap: '5px'}}>
                                <button className="btn-primary" style={{padding: '0.3rem 0.6rem', fontSize: '0.8rem'}} onClick={() => {
                                  setFPenyakit({ kode: k, nama: kb.PENYAKIT[k].nama, solusi: kb.PENYAKIT[k].solusi });
                                  setEditMode(true);
                                  setAdminViewMode('EDIT');
                                }}>Edit</button>
                                <button className="btn-danger" style={{padding: '0.3rem 0.6rem', fontSize: '0.8rem'}} onClick={() => apiCall(`/penyakit/${k}`, 'DELETE')}>Hapus</button>
                              </td></tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </>
                  ) : (
                    <div style={{maxWidth: '800px', margin: '0 auto'}}>
                      <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem'}}>
                        <h3>{editMode ? 'Edit Penyakit' : 'Tambah Penyakit Baru'}</h3>
                        <button className="btn-danger" onClick={() => setAdminViewMode('LIST')}>&larr; Kembali</button>
                      </div>
                      <div className="input-group"><label>Kode (Misal: P06)</label><input className="text-input" value={fPenyakit.kode} disabled={editMode} onChange={e => setFPenyakit({...fPenyakit, kode: e.target.value})}/></div>
                      <div className="input-group"><label>Nama Penyakit</label><input className="text-input" value={fPenyakit.nama} onChange={e => setFPenyakit({...fPenyakit, nama: e.target.value})}/></div>
                      <div className="input-group"><label>Solusi Penanganan</label><textarea className="text-input" value={fPenyakit.solusi} onChange={e => setFPenyakit({...fPenyakit, solusi: e.target.value})} rows="4"/></div>
                      <div style={{display: 'flex', gap: '10px', marginTop: '1rem'}}>
                        <button className="btn-primary" onClick={() => {
                          if(fPenyakit.kode && fPenyakit.nama) { apiCall('/penyakit', 'POST', fPenyakit); setAdminViewMode('LIST'); }
                        }}>{editMode ? 'Update Penyakit' : 'Simpan Penyakit'}</button>
                      </div>
                    </div>
                  )}
                </div>
              )}

              {adminSubTab === 'ATURAN' && (
                <div>
                  {adminViewMode === 'LIST' ? (
                    <>
                      <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem'}}>
                        <h3>Daftar Aturan</h3>
                        <button className="btn-primary" onClick={() => { setFAturan({ kode: '', gejala: '', penyakit: '', cf_pakar: 0.8 }); setEditMode(false); setAdminViewMode('ADD'); }}>+ Tambah Aturan</button>
                      </div>
                      <div className="table-container">
                        <table className="data-table">
                          <thead><tr><th>Kode</th><th>Gejala</th><th>Penyakit</th><th>CF</th><th>Aksi</th></tr></thead>
                          <tbody>
                            {kb.ATURAN.map(a => (
                              <tr key={a.kode}><td>{a.kode}</td><td>{a.gejala}</td><td>{a.penyakit}</td><td>{a.cf_pakar}</td>
                              <td style={{display: 'flex', gap: '5px'}}>
                                <button className="btn-primary" style={{padding: '0.3rem 0.6rem', fontSize: '0.8rem'}} onClick={() => {
                                  setFAturan({ kode: a.kode, gejala: a.gejala, penyakit: a.penyakit, cf_pakar: a.cf_pakar });
                                  setEditMode(true);
                                  setAdminViewMode('EDIT');
                                }}>Edit</button>
                                <button className="btn-danger" style={{padding: '0.3rem 0.6rem', fontSize: '0.8rem'}} onClick={() => apiCall(`/aturan/${a.kode}`, 'DELETE')}>Hapus</button>
                              </td></tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </>
                  ) : (
                    <div style={{maxWidth: '800px', margin: '0 auto'}}>
                      <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem'}}>
                        <h3>{editMode ? 'Edit Aturan' : 'Tambah Aturan Baru'}</h3>
                        <button className="btn-danger" onClick={() => setAdminViewMode('LIST')}>&larr; Kembali</button>
                      </div>
                      <div className="input-group"><label>Kode Aturan</label><input className="text-input" value={fAturan.kode} disabled={editMode} onChange={e => setFAturan({...fAturan, kode: e.target.value})}/></div>
                      <div className="input-group"><label>Pilih Gejala</label>
                        <select className="text-input" value={fAturan.gejala} onChange={e => setFAturan({...fAturan, gejala: e.target.value})}>
                          <option value="">-- Pilih Gejala --</option>
                          {Object.keys(kb.GEJALA).map(k => <option key={k} value={k}>{k} - {kb.GEJALA[k].nama}</option>)}
                        </select>
                      </div>
                      <div className="input-group"><label>Penyakit Target</label>
                        <select className="text-input" value={fAturan.penyakit} onChange={e => setFAturan({...fAturan, penyakit: e.target.value})}>
                          <option value="">-- Pilih Penyakit --</option>
                          {Object.keys(kb.PENYAKIT).map(k => <option key={k} value={k}>{k} - {kb.PENYAKIT[k].nama}</option>)}
                        </select>
                      </div>
                      <div className="input-group"><label>Nilai CF Pakar (0 - 1)</label><input type="number" step="0.1" max="1" min="0" className="text-input" value={fAturan.cf_pakar} onChange={e => setFAturan({...fAturan, cf_pakar: parseFloat(e.target.value)})}/></div>
                      <div style={{display: 'flex', gap: '10px', marginTop: '1rem'}}>
                        <button className="btn-primary" onClick={() => {
                          if(fAturan.kode && fAturan.gejala && fAturan.penyakit) { apiCall('/aturan', 'POST', fAturan); setAdminViewMode('LIST'); }
                        }}>{editMode ? 'Update Aturan' : 'Simpan Aturan'}</button>
                      </div>
                    </div>
                  )}
                </div>
              )}

            </>
          )}
        </div>
      )}
    </div>

      <footer className="app-footer">
        <h3>PadiExpert 🌾</h3>
        <p>Dikembangkan dengan <span className="app-footer-heart">❤️</span> untuk mendukung ketahanan pangan dan kesejahteraan petani.</p>
        <p style={{marginTop: '1rem', opacity: 0.7, fontSize: '0.8rem'}}>&copy; 2026 Mesin Inferensi Certainty Factor. All rights reserved.</p>
      </footer>
    </div>
  );
}

export default App;
