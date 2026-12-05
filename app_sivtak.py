import json
import math
from datetime import date, datetime
from io import BytesIO

import pandas as pd
import streamlit as st
import folium
from streamlit_folium import st_folium

# ============================================================
# Si-VTAK | Alat bantu kajian aspek kegunungapian evaluasi tapak
# Versi pengembangan: data historis, status PVMBG, checklist,
# skenario angin per ketinggian, skrining spasial, dan laporan.
#
# CATATAN PENTING:
# - Hasil aplikasi adalah alat bantu penyaringan/kompilasi data.
# - Bukan penetapan kelayakan tapak atau pengganti evaluasi teknis.
# - Ambang warna pada versi awal tidak dipakai sebagai kriteria
#   lulus/tolak regulasi. Semua keputusan harus merujuk Perka,
#   dokumen teknis, data otoritatif, dan pertimbangan evaluator.
# - Data contoh ditandai SIMULASI. Ganti dengan data tervalidasi.
# ============================================================

st.set_page_config(
    page_title="Si-VTAK | Kegunungapian",
    page_icon="🌋",
    layout="wide"
)

APP_VERSION = "Si-VTAK 2.0 | 2026-12"
TODAY = date.today()

# Database awal koordinat gunung api dari kode pengguna.
# Tipe dan koordinat harus diverifikasi terhadap katalog resmi
# PVMBG sebelum dipakai dalam dokumen evaluasi.
VOLCANOES = [
    {"nama":"G. Weh","tipe":"Tipe A","wilayah":"Sumatera","lat":5.8200,"lon":95.2800},
    {"nama":"G. Seulawah Agam","tipe":"Tipe A","wilayah":"Sumatera","lat":5.4480,"lon":95.6580},
    {"nama":"G. Peuet Sagoe","tipe":"Tipe A","wilayah":"Sumatera","lat":4.9140,"lon":96.3290},
    {"nama":"G. Burni Geureudong","tipe":"Tipe B","wilayah":"Sumatera","lat":4.8130,"lon":96.8200},
    {"nama":"G. Sibayak","tipe":"Tipe B","wilayah":"Sumatera","lat":3.2300,"lon":98.5200},
    {"nama":"G. Pusuk Bukit","tipe":"Tipe B","wilayah":"Sumatera","lat":2.6143,"lon":98.6681},
    {"nama":"G. Sibual-buali","tipe":"Tipe B","wilayah":"Sumatera","lat":1.5541,"lon":99.2559},
    {"nama":"G. Talamau","tipe":"Tipe B","wilayah":"Sumatera","lat":0.0739,"lon":99.9802},
    {"nama":"G. Marapi (Sumbar)","tipe":"Tipe A","wilayah":"Sumatera","lat":-0.3810,"lon":100.4730},
    {"nama":"G. Sumbing (Sumatera)","tipe":"Tipe B","wilayah":"Sumatera","lat":-2.4115,"lon":101.7253},
    {"nama":"G. Dempo","tipe":"Tipe A","wilayah":"Sumatera","lat":-4.0160,"lon":103.1280},
    {"nama":"G. Marga Bayur / Besar","tipe":"Tipe C","wilayah":"Sumatera","lat":-4.4327,"lon":103.6856},
    {"nama":"G. Pematang Bata / Suwoh","tipe":"Tipe C","wilayah":"Sumatera","lat":-5.2306,"lon":104.2617},
    {"nama":"G. Ulubelu","tipe":"Tipe C","wilayah":"Sumatera","lat":-5.3355,"lon":104.5906},
    {"nama":"G. Anak Krakatau","tipe":"Tipe A","wilayah":"Selat Sunda / Sumatera","lat":-6.1028,"lon":105.4228},
    {"nama":"G. Karang","tipe":"Tipe B","wilayah":"Jawa","lat":-6.2686,"lon":106.0497},
    {"nama":"G. Pulosari","tipe":"Tipe B","wilayah":"Jawa","lat":-6.3395,"lon":105.9750},
    {"nama":"G. Salak","tipe":"Tipe A","wilayah":"Jawa","lat":-6.7181,"lon":106.7133},
    {"nama":"G. Gede","tipe":"Tipe A","wilayah":"Jawa","lat":-6.7878,"lon":106.9823},
    {"nama":"G. Tangkuban Parahu","tipe":"Tipe A","wilayah":"Jawa","lat":-6.7599,"lon":107.6152},
    {"nama":"G. Ciremai","tipe":"Tipe A","wilayah":"Jawa","lat":-6.8955,"lon":108.4077},
    {"nama":"G. Guntur","tipe":"Tipe A","wilayah":"Jawa","lat":-7.1556,"lon":107.8513},
    {"nama":"G. Patuha","tipe":"Tipe B","wilayah":"Jawa","lat":-7.1664,"lon":107.4021},
    {"nama":"G. Ungaran","tipe":"Tipe B","wilayah":"Jawa","lat":-7.2027,"lon":110.3394},
    {"nama":"G. Dieng","tipe":"Tipe A","wilayah":"Jawa","lat":-7.2183,"lon":109.9066},
    {"nama":"G. Slamet","tipe":"Tipe A","wilayah":"Jawa","lat":-7.2418,"lon":109.2149},
    {"nama":"G. Galunggung","tipe":"Tipe A","wilayah":"Jawa","lat":-7.2576,"lon":108.0775},
    {"nama":"G. Sundoro","tipe":"Tipe A","wilayah":"Jawa","lat":-7.3015,"lon":109.9970},
    {"nama":"G. Papandayan","tipe":"Tipe A","wilayah":"Jawa","lat":-7.3169,"lon":107.7316},
    {"nama":"G. Sumbing (Jawa)","tipe":"Tipe A","wilayah":"Jawa","lat":-7.3833,"lon":110.0736},
    {"nama":"G. Merbabu","tipe":"Tipe B","wilayah":"Jawa","lat":-7.4475,"lon":110.4387},
    {"nama":"G. Merapi","tipe":"Tipe A","wilayah":"Jawa","lat":-7.5413,"lon":110.4463},
    {"nama":"G. Lawu","tipe":"Tipe B","wilayah":"Jawa","lat":-7.6376,"lon":111.1902},
    {"nama":"G. Arjuno Welirang","tipe":"Tipe A","wilayah":"Jawa","lat":-7.7336,"lon":112.5747},
    {"nama":"G. Kelud","tipe":"Tipe A","wilayah":"Jawa","lat":-7.9376,"lon":112.3042},
    {"nama":"G. Bromo","tipe":"Tipe A","wilayah":"Jawa","lat":-7.9429,"lon":112.9530},
    {"nama":"G. Ijen","tipe":"Tipe A","wilayah":"Jawa","lat":-8.0586,"lon":114.2426},
    {"nama":"G. Semeru","tipe":"Tipe A","wilayah":"Jawa","lat":-8.1128,"lon":112.9248},
    {"nama":"G. Raung","tipe":"Tipe A","wilayah":"Jawa","lat":-8.1202,"lon":114.0560},
    {"nama":"G. Batur","tipe":"Tipe A","wilayah":"Bali - Nusa Tenggara","lat":-8.2404,"lon":115.3779},
    {"nama":"G. Agung","tipe":"Tipe A","wilayah":"Bali - Nusa Tenggara","lat":-8.3440,"lon":115.5075},
    {"nama":"G. Rinjani / Barujari","tipe":"Tipe A","wilayah":"Bali - Nusa Tenggara","lat":-8.4111,"lon":116.4232},
    {"nama":"G. Tambora","tipe":"Tipe A","wilayah":"Bali - Nusa Tenggara","lat":-8.2470,"lon":117.9932},
    {"nama":"G. Kelimutu","tipe":"Tipe A","wilayah":"Bali - Nusa Tenggara","lat":-8.7660,"lon":121.8149},
    {"nama":"G. Lewotobi Laki-laki","tipe":"Tipe A","wilayah":"Bali - Nusa Tenggara","lat":-8.5381,"lon":122.7674},
    {"nama":"G. Lahendong","tipe":"Tipe C","wilayah":"Sulawesi","lat":1.2751,"lon":124.8292},
]

# Checklist kerja untuk mengelola kelengkapan data. Butir merupakan
# pengingat kerja yang harus dicocokkan dengan Lampiran Perka 5/2015
# dan pedoman teknis yang berlaku pada saat evaluasi.
CHECKLIST = {
    "Tahap 1 — Pengumpulan data dan informasi (Pasal 5 huruf a; Pasal 6; Lampiran I)": [
        "Menetapkan wilayah kajian dan inventarisasi sumber data kegunungapian",
        "Mengkaji aktivitas gunung api lebih dari 10 juta tahun",
        "Untuk aktivitas >10 juta tahun: mengumpulkan data geologi, geofisika, dan kegunungapian",
        "Untuk kajian >10 juta tahun: cakupan radius paling sedikit 150 km, disesuaikan kondisi geologi dan fisiografi",
        "Untuk kajian >10 juta tahun: menyajikan data pada peta skala 1:250.000",
        "Jika ditemukan batuan beku/magma/lava: mempertimbangkan pengambilan sampel untuk penentuan umur",
        "Mengkaji aktivitas gunung api kurang dari 10 juta tahun",
        "Untuk aktivitas <10 juta tahun: mengumpulkan data geologi dan kegunungapian",
        "Untuk aktivitas <10 juta tahun: mengumpulkan data geofisika dan geokimia",
        "Mencatat sumber, waktu, metode, skala/resolusi, sistem koordinat, dan kualitas data",
    ],
    "Tahap 2A — Pengkajian awal (Pasal 7 ayat (1) huruf a; Lampiran II)": [
        "Mengidentifikasi Gunung Api Aktif dan kandidat Gunung Api Sumber",
        "Menginventarisasi produk gunung api dan bukti geologi yang relevan",
        "Menilai hubungan lokasi sumber aktivitas dengan tapak dan wilayah sekitarnya",
        "Menyusun daftar sumber gunung api yang perlu dikarakterisasi lebih lanjut",
    ],
    "Tahap 2B — Karakterisasi sumber aktivitas (Pasal 7 ayat (1) huruf b; Lampiran II)": [
        "Mengkarakterisasi sumber aktivitas gunung api berdasarkan data geologi dan kegunungapian",
        "Mengkaji kronologi aktivitas/erupsi, jenis produk, dan bukti endapan",
        "Mengkaji parameter sumber dan ketidakpastian berdasarkan data yang tersedia",
        "Menggunakan data historis/katalog dengan verifikasi silang dan metadata sumber",
    ],
    "Tahap 2C — Penapisan produk gunung api (Pasal 7 ayat (1) huruf c dan ayat (2)–(4); Lampiran II)": [
        "Menapis potensi aliran piroklastik mencapai tapak",
        "Menapis potensi aliran lava mencapai tapak",
        "Menapis potensi longsoran bahan rombakan, tanah longsor, dan kegagalan lereng",
        "Menapis potensi pembukaan lubang erupsi baru",
        "Menapis potensi deformasi tanah",
        "Menapis potensi abu tefra mencapai tapak",
        "Menapis potensi lahar mencapai tapak",
        "Menapis potensi misil mencapai tapak",
        "Menapis potensi gas gunung api mencapai tapak",
        "Menapis potensi tsunami dan gelombang tegak",
        "Menapis potensi fenomena atmosfer",
        "Mendokumentasikan dasar penapisan dan justifikasi setiap produk yang dinyatakan tidak mencapai tapak",
        "Memeriksa ketentuan Pasal 7 ayat (4): produk huruf a–e dalam radius 5 km dan probabilitas >10⁻⁷ per tahun",
    ],
    "Tahap 3 — Evaluasi bahaya gunung api (Pasal 8; Lampiran III)": [
        "Melakukan evaluasi bahaya abu tefra apabila hasil penapisan menunjukkan potensi mencapai tapak",
        "Melakukan evaluasi bahaya misil apabila relevan",
        "Melakukan evaluasi bahaya gas gunung api apabila relevan",
        "Melakukan evaluasi bahaya lahar apabila relevan",
        "Melakukan evaluasi bahaya tsunami dan gelombang tegak apabila relevan",
        "Melakukan evaluasi bahaya fenomena atmosfer apabila relevan",
        "Menggunakan metode deterministik dan/atau probabilistik sesuai karakteristik bahaya",
        "Mengkuantifikasi hasil evaluasi menjadi parameter dasar desain",
        "Menilai dampak terhadap keselamatan instalasi dan kebutuhan solusi rekayasa",
        "Mengkaji kombinasi produk gunung api dan/atau kejadian eksternal lain yang terjadi bersamaan",
    ],
    "Pengendalian pelaksanaan (Pasal 4 ayat (2) dan Pasal 9)": [
        "Menerapkan sistem manajemen dalam pelaksanaan evaluasi aspek kegunungapian",
        "Mengintegrasikan sistem manajemen aspek kegunungapian dengan sistem manajemen evaluasi tapak",
        "Mencatat penanggung jawab, pemeriksa, versi dokumen, dan rekaman perubahan data",
    ],
}

def haversine(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2-lat1)
    dl = math.radians(lon2-lon1)
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*r*math.atan2(math.sqrt(a), math.sqrt(1-a))

def bearing(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dl = math.radians(lon2-lon1)
    x = math.sin(dl)*math.cos(p2)
    y = math.cos(p1)*math.sin(p2)-math.sin(p1)*math.cos(p2)*math.cos(dl)
    return round((math.degrees(math.atan2(x,y))+360)%360, 1)

def compass(deg):
    dirs = ["U","TL","T","TG","S","BD","B","BL"]
    return dirs[int(((deg+22.5)%360)//45)]

def load_volcano_history(upload):
    if upload is None:
        return pd.DataFrame(columns=[
            "nama","erupsi_terakhir","vei_maks","interval_istirahat_tahun",
            "status_pvmbg","tanggal_status","catatan","sumber","tanggal_akses"
        ])
    df = pd.read_csv(upload)
    df.columns = [str(c).strip().lower() for c in df.columns]
    return df

def normalize_geojson(data):
    if data.get("type") == "FeatureCollection":
        return data.get("features", [])
    if data.get("type") == "Feature":
        return [data]
    return []

def point_in_ring(lon, lat, ring):
    inside = False
    j = len(ring)-1
    for i in range(len(ring)):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        if ((yi > lat) != (yj > lat)):
            cross = (xj-xi)*(lat-yi)/((yj-yi) or 1e-12)+xi
            if lon < cross:
                inside = not inside
        j = i
    return inside

def point_in_geometry(lat, lon, geom):
    if not geom:
        return False
    typ, coords = geom.get("type"), geom.get("coordinates", [])
    if typ == "Polygon" and coords:
        return point_in_ring(lon,lat,coords[0]) and not any(point_in_ring(lon,lat,h) for h in coords[1:])
    if typ == "MultiPolygon":
        for poly in coords:
            if poly and point_in_ring(lon,lat,poly[0]) and not any(point_in_ring(lon,lat,h) for h in poly[1:]):
                return True
    return False

def find_krb(lat, lon, geojson):
    hits = []
    if not geojson:
        return hits
    for i, feat in enumerate(normalize_geojson(geojson)):
        if point_in_geometry(lat, lon, feat.get("geometry")):
            p = feat.get("properties") or {}
            hits.append({
                "nama": p.get("nama_zona") or p.get("nama") or f"Zona #{i+1}",
                "kelas": p.get("level_krb") or p.get("zona_krb") or p.get("kelas") or "Tidak dinyatakan"
            })
    return hits

def wind_downwind(origin_deg):
    return round((float(origin_deg)+180)%360, 1)

def make_volcano_table(lat, lon, history_df):
    rows = []
    hist_lookup = {}
    if not history_df.empty and "nama" in history_df.columns:
        hist_lookup = {str(r["nama"]).strip().lower(): r for _,r in history_df.iterrows()}
    for v in VOLCANOES:
        d = haversine(lat,lon,v["lat"],v["lon"])
        az = bearing(lat,lon,v["lat"],v["lon"])
        row = {**v,"jarak_km":round(d,2),"azimut_tapak_ke_gunung":az,
               "arah_tapak_ke_gunung":compass(az)}
        h = hist_lookup.get(v["nama"].lower())
        if h is not None:
            for c in ["erupsi_terakhir","vei_maks","interval_istirahat_tahun",
                      "status_pvmbg","tanggal_status","catatan","sumber"]:
                row[c] = h.get(c,"")
        rows.append(row)
    return pd.DataFrame(rows).sort_values("jarak_km").reset_index(drop=True)

def csv_template():
    return pd.DataFrame([{
        "nama":"G. Contoh (ganti nama persis sesuai database)",
        "erupsi_terakhir":"YYYY atau tidak diketahui",
        "vei_maks":"",
        "interval_istirahat_tahun":"",
        "status_pvmbg":"Normal/Waspada/Siaga/Awas",
        "tanggal_status":"YYYY-MM-DD",
        "catatan":"Ringkasan dan batasan data",
        "sumber":"URL/judul dokumen PVMBG atau GVP",
        "tanggal_akses":"YYYY-MM-DD"
    }]).to_csv(index=False).encode("utf-8")

def report_text(site, lat, lon, nearest, table, wind_rows, checklist_state,
                krb_hits, notes, report_date):
    lines = [
        f"DRAF RINGKASAN EVALUASI ASPEK KEGUNUNGAPIAN — {site}",
        f"Tanggal penyusunan: {report_date}",
        f"Koordinat tapak: {lat:.6f}, {lon:.6f}",
        "",
        "1. IDENTIFIKASI SUMBER GUNUNG API",
        f"Gunung api terdekat dalam basis data aplikasi: {nearest['nama']} "
        f"({nearest['tipe']}), jarak geodesik {nearest['jarak_km']} km, "
        f"azimut dari tapak {nearest['azimut_tapak_ke_gunung']}° "
        f"({nearest['arah_tapak_ke_gunung']}).",
        "Jarak ini merupakan skrining geometri, bukan batas aman atau kriteria penerimaan tapak.",
        "",
        "2. ANGIN DAN POTENSI ARAH SEBARAN ABU",
    ]
    if wind_rows:
        for w in wind_rows:
            lines.append(
                f"- {w['ketinggian_km']} km: angin dari {w['arah_dari_deg']}° "
                f"({compass(w['arah_dari_deg'])}), arah gerak idealisasi abu "
                f"{wind_downwind(w['arah_dari_deg'])}° ({compass(wind_downwind(w['arah_dari_deg']))}); "
                f"kecepatan {w['kecepatan_ms']} m/s."
            )
        lines.append("Arah di atas hanya representasi vektor angin pada ketinggian yang dimasukkan; "
                     "belum merupakan pemodelan dispersi/tefra.")
    else:
        lines.append("- Data angin per ketinggian belum dimasukkan.")
    lines += ["", "3. KRB",]
    if krb_hits:
        for z in krb_hits:
            lines.append(f"- Titik koordinat tapak terindikasi berada di poligon {z['nama']} ({z['kelas']}).")
    else:
        lines.append("- Tidak ada irisan titik dengan poligon KRB yang diunggah, atau data KRB belum tersedia. "
                     "Hasil ini tidak membuktikan tapak bebas bahaya.")
    lines += ["", "4. KECUKUPAN DATA"]
    total = sum(len(v) for v in checklist_state.values())
    done = sum(sum(1 for x in v if x) for v in checklist_state.values())
    lines.append(f"{done} dari {total} butir checklist ditandai tersedia/ditelaah.")
    for section, vals in checklist_state.items():
        missing = [k for k,v in vals.items() if not v]
        lines.append(f"- {section}: {len(vals)-len(missing)}/{len(vals)} terpenuhi.")
        for m in missing:
            lines.append(f"  Belum ditandai: {m}")
    lines += ["", "5. CATATAN EVALUATOR", notes or "Belum ada catatan.", "",
              "CATATAN PENGGUNAAN: Draf ini disusun dari input pengguna dan basis data aplikasi. "
              "Verifikasi sumber, tanggal, skala peta, sistem koordinat, metode, ketidakpastian, "
              "serta kesesuaian terhadap Perka BAPETEN No. 5 Tahun 2015 dan ketentuan yang berlaku "
              "wajib dilakukan sebelum digunakan sebagai dokumen resmi."]
    return "\n".join(lines)

st.title("🌋 Si-VTAK — Evaluasi Tapak Aspek Kegunungapian")
st.caption(f"{APP_VERSION} | Alat bantu evaluator dan pemohon izin — bukan alat penetapan kelayakan tapak")
st.warning(
    "PENTING: Versi ini tidak menetapkan status lulus/tolak berdasarkan ambang jarak buatan. "
    "Status PVMBG, riwayat erupsi, peta KRB, angin, dan hasil analisis harus memakai data resmi "
    "yang sumber serta tanggalnya dapat ditelusuri."
)

with st.sidebar:
    st.header("Parameter kajian")
    site_name = st.text_input("Nama tapak", "Calon Tapak PLTN")
    site_lat = st.number_input("Latitude tapak", value=-1.8542, format="%.6f")
    site_lon = st.number_input("Longitude tapak", value=105.7621, format="%.6f")
    report_date = st.date_input("Tanggal kajian", value=TODAY)
    st.divider()
    st.subheader("Data spasial")
    krb_file = st.file_uploader("Unggah poligon KRB (GeoJSON)", type=["geojson","json"])
    krb_geojson = None
    if krb_file:
        try:
            krb_geojson = json.load(krb_file)
        except Exception as e:
            st.error(f"GeoJSON tidak dapat dibaca: {e}")
    st.caption("GeoJSON harus menggunakan koordinat geografis WGS84 (longitude, latitude).")

tab_overview, tab_history, tab_wind, tab_check, tab_batch, tab_report = st.tabs([
    "Ringkasan & Peta", "Riwayat Erupsi & Status", "Angin & Skenario", 
    "Checklist Perka", "Evaluasi Batch", "Laporan Otomatis"
])

with tab_overview:
    volcano_history_file = st.file_uploader(
        "Unggah CSV riwayat erupsi/status PVMBG (opsional; format tersedia di tab Riwayat)",
        type=["csv"], key="history_overview"
    )
    hist = load_volcano_history(volcano_history_file) if volcano_history_file else pd.DataFrame()
    vtable = make_volcano_table(site_lat, site_lon, hist)
    nearest = vtable.iloc[0].to_dict()
    a = vtable[vtable["tipe"]=="Tipe A"]
    nearest_a = a.iloc[0].to_dict() if not a.empty else nearest
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Gunung api terdekat", nearest["nama"])
    c2.metric("Jarak terdekat", f"{nearest['jarak_km']:.2f} km")
    c3.metric("Gunung api Tipe A terdekat", nearest_a["nama"])
    c4.metric("Jarak Tipe A", f"{nearest_a['jarak_km']:.2f} km")
    st.info("Jarak dihitung sebagai jarak geodesik antara koordinat tapak dan titik referensi gunung api. "
            "Jarak ini tidak menggambarkan batas zona bahaya maupun jalur aliran.")
    left,right = st.columns([1.1,1])
    with left:
        m = folium.Map(location=[site_lat,site_lon], zoom_start=6, control_scale=True)
        if krb_geojson:
            folium.GeoJson(krb_geojson, name="Poligon KRB",
                style_function=lambda x: {"color":"#c0392b","weight":2,"fillOpacity":0.15}).add_to(m)
        folium.Marker([site_lat,site_lon], tooltip=site_name,
            icon=folium.Icon(color="blue",icon="flag")).add_to(m)
        for _,r in vtable.head(12).iterrows():
            folium.CircleMarker([r["lat"],r["lon"]], radius=5,
                tooltip=f"{r['nama']} — {r['jarak_km']} km",
                color="#8e2a2a", fill=True, fill_opacity=0.8).add_to(m)
        folium.LayerControl().add_to(m)
        st_folium(m, width=None, height=470, key="overview_map")
    with right:
        st.subheader("Gunung api terdekat")
        show_cols = ["nama","tipe","wilayah","jarak_km","azimut_tapak_ke_gunung","arah_tapak_ke_gunung"]
        st.dataframe(vtable[show_cols].head(15), use_container_width=True, hide_index=True)
        if krb_geojson:
            hits = find_krb(site_lat,site_lon,krb_geojson)
            st.subheader("Pemeriksaan titik terhadap GeoJSON")
            if hits:
                for h in hits: st.error(f"Beririsan dengan: {h['nama']} — {h['kelas']}")
            else:
                st.success("Titik tapak tidak terdeteksi berada di dalam poligon yang diunggah. Ini bukan kesimpulan bebas bahaya.")
        else:
            st.caption("Belum ada GeoJSON KRB yang diunggah.")

with tab_history:
    st.subheader("Riwayat erupsi dan status aktivitas")
    st.write("Masukkan data yang telah diverifikasi dari PVMBG/MAGMA Indonesia dan/atau Smithsonian Global Volcanism Program. "
             "Aplikasi tidak mengambil data online secara otomatis.")
    st.download_button("Unduh template CSV riwayat gunung api", csv_template(),
                       "template_riwayat_gunung_api.csv", "text/csv")
    hist_upload = st.file_uploader("Unggah CSV riwayat/status", type=["csv"], key="history_tab")
    if hist_upload:
        try:
            hdf = load_volcano_history(hist_upload)
            st.dataframe(hdf, use_container_width=True, hide_index=True)
            if "nama" in hdf.columns:
                names = {str(x).strip().lower() for x in hdf["nama"].dropna()}
                matched = sum(1 for x in VOLCANOES if x["nama"].lower() in names)
                st.metric("Nama gunung api cocok dengan basis data", f"{matched}/{len(VOLCANOES)}")
            st.caption("Pencocokan nama harus persis. Periksa alias/nama alternatif secara manual.")
        except Exception as e:
            st.error(f"Gagal membaca CSV: {e}")
    st.markdown("**Elemen data yang disarankan**")
    st.markdown("""
    - Tahun/tanggal erupsi terakhir yang tercatat dan rentang periode observasi.
    - VEI maksimum beserta sumber dan tingkat keyakinan; jangan mengisi VEI jika tidak tersedia.
    - Interval istirahat antar-erupsi hanya dihitung jika kronologi memadai.
    - Jenis produk erupsi, sebaran endapan, ketebalan, dan jarak jangkauan bila tersedia.
    - Status PVMBG beserta tanggal dan jam pembaruan; status dapat berubah cepat.
    - URL/dokumen sumber, tanggal akses, skala peta, dan catatan kualitas data.
    """)
    st.warning("Status aktivitas terkini tidak boleh disimpulkan dari data historis. Perbarui dari kanal resmi PVMBG sebelum setiap penggunaan.")

with tab_wind:
    st.subheader("Angin menurut ketinggian")
    st.write("Input data angin per level ketinggian, idealnya dari radiosonde BMKG atau data atmosfer/reanalisis "
             "yang telah dipilih dan dijustifikasi. Arah meteorologi adalah arah asal angin.")
    default_wind = pd.DataFrame([
        {"ketinggian_km":0.1,"arah_dari_deg":270.0,"kecepatan_ms":5.0,"musim":"DJF","sumber":"SIMULASI — ganti"},
        {"ketinggian_km":5.0,"arah_dari_deg":280.0,"kecepatan_ms":12.0,"musim":"DJF","sumber":"SIMULASI — ganti"},
        {"ketinggian_km":10.0,"arah_dari_deg":290.0,"kecepatan_ms":20.0,"musim":"DJF","sumber":"SIMULASI — ganti"},
        {"ketinggian_km":15.0,"arah_dari_deg":300.0,"kecepatan_ms":25.0,"musim":"DJF","sumber":"SIMULASI — ganti"},
    ])
    wind_file = st.file_uploader("Unggah CSV angin (opsional)", type=["csv"], key="wind_csv")
    if wind_file:
        try:
            wind_df = pd.read_csv(wind_file)
        except Exception as e:
            st.error(f"CSV angin tidak dapat dibaca: {e}")
            wind_df = default_wind.copy()
    else:
        wind_df = default_wind.copy()
    st.caption("Kolom wajib: ketinggian_km, arah_dari_deg, kecepatan_ms. Kolom musim dan sumber disarankan.")
    edited_wind = st.data_editor(wind_df, num_rows="dynamic", use_container_width=True, key="wind_editor")
    if not edited_wind.empty and {"ketinggian_km","arah_dari_deg","kecepatan_ms"}.issubset(edited_wind.columns):
        try:
            w = edited_wind.dropna(subset=["ketinggian_km","arah_dari_deg","kecepatan_ms"]).copy()
            w["arah_ke_abu_deg"] = w["arah_dari_deg"].astype(float).apply(wind_downwind)
            w["arah_ke_abu"] = w["arah_ke_abu_deg"].apply(compass)
            w["arah_angin"] = w["arah_dari_deg"].astype(float).apply(compass)
            st.subheader("Ringkasan vektor angin")
            st.dataframe(w, use_container_width=True, hide_index=True)
            st.bar_chart(w.set_index("ketinggian_km")[["kecepatan_ms"]])
            st.info("Grafik menunjukkan kecepatan angin yang dimasukkan, bukan simulasi lintasan abu. "
                    "Dispersi tefra memerlukan karakterisasi sumber erupsi, distribusi ukuran butir, "
                    "tinggi kolom erupsi, durasi, meteorologi 3D, dan pemodelan tervalidasi.")
        except Exception as e:
            st.error(f"Periksa format angka pada CSV: {e}")
    else:
        w = pd.DataFrame()
    st.download_button("Unduh data angin yang ditampilkan",
        edited_wind.to_csv(index=False).encode("utf-8"), "data_angin_tapak.csv", "text/csv")

with tab_check:
    st.subheader("Checklist kecukupan data kajian kegunungapian")
    st.write("Checklist disusun mengikuti tahapan dan pasal Perka BAPETEN No. 5 Tahun 2015. "
             "Tanda centang hanya menunjukkan status kendali dokumen, bukan bukti bahwa analisis teknis telah memadai.")
    checklist_state = {}
    total, done = 0, 0
    for section, items in CHECKLIST.items():
        with st.expander(section, expanded=True):
            state = {}
            for item in items:
                state[item] = st.checkbox(item, key="check_"+str(abs(hash(section+item))))
                total += 1
                done += int(state[item])
            checklist_state[section] = state
    progress = done/total if total else 0
    st.progress(progress, text=f"Kelengkapan administratif checklist: {done}/{total} ({progress:.0%})")
    st.caption("Persentase ini hanya jumlah butir yang dicentang, bukan nilai kepatuhan atau tingkat keselamatan.")

with tab_batch:
    st.subheader("Evaluasi banyak koordinat tapak")
    st.write("CSV minimal memiliki kolom: nama_tapak, latitude, longitude.")
    template_batch = pd.DataFrame([
        {"nama_tapak":"Lokasi A","latitude":-1.8542,"longitude":105.7621},
        {"nama_tapak":"Lokasi B","latitude":-6.12,"longitude":105.85}
    ]).to_csv(index=False).encode("utf-8")
    st.download_button("Unduh template CSV batch", template_batch, "template_tapak_batch.csv","text/csv")
    batch_file = st.file_uploader("Unggah CSV koordinat tapak", type=["csv"], key="batch_csv")
    if batch_file:
        try:
            bdf = pd.read_csv(batch_file)
            bdf.columns = [str(c).strip().lower() for c in bdf.columns]
            required = {"latitude","longitude"}
            if not required.issubset(bdf.columns):
                st.error("Kolom latitude dan longitude wajib tersedia.")
            else:
                out = []
                for i,r in bdf.iterrows():
                    la,lo = float(r["latitude"]),float(r["longitude"])
                    vt = make_volcano_table(la,lo,pd.DataFrame())
                    near = vt.iloc[0]
                    near_a_df = vt[vt["tipe"]=="Tipe A"]
                    near_a = near_a_df.iloc[0] if not near_a_df.empty else near
                    out.append({
                        "nama_tapak":r.get("nama_tapak",f"Tapak {i+1}"),
                        "latitude":la,"longitude":lo,
                        "gunung_api_terdekat":near["nama"],
                        "jarak_terdekat_km":near["jarak_km"],
                        "gunung_api_tipe_A_terdekat":near_a["nama"],
                        "jarak_tipe_A_km":near_a["jarak_km"],
                        "catatan":"Skrining jarak geodesik; bukan kriteria aman/tidak aman"
                    })
                result_batch = pd.DataFrame(out)
                st.dataframe(result_batch,use_container_width=True,hide_index=True)
                st.download_button("Unduh hasil evaluasi batch",
                    result_batch.to_csv(index=False).encode("utf-8"),
                    "hasil_skrining_batch.csv","text/csv")
        except Exception as e:
            st.error(f"Periksa isi CSV. Detail: {e}")

with tab_report:
    st.subheader("Penyusunan draf laporan")
    st.write("Draf dirangkai dari parameter tapak, data angin, poligon KRB, dan checklist. "
             "Lengkapi catatan evaluator dan verifikasi semua sumber sebelum digunakan.")
    notes = st.text_area("Catatan evaluator / kesenjangan data / tindak lanjut",
        height=150, placeholder="Tuliskan fakta hasil telaah, rujukan dokumen, halaman, peta, data, dan hal yang masih perlu dilengkapi.")
    # Recompute report inputs without requiring history upload from another tab.
    hist_report = pd.DataFrame()
    vtable_report = make_volcano_table(site_lat,site_lon,hist_report)
    near_report = vtable_report.iloc[0].to_dict()
    wind_rows = []
    if "edited_wind" in locals() and isinstance(edited_wind,pd.DataFrame):
        for _,r in edited_wind.dropna(subset=["ketinggian_km","arah_dari_deg","kecepatan_ms"]).iterrows():
            wind_rows.append({
                "ketinggian_km":r["ketinggian_km"],
                "arah_dari_deg":r["arah_dari_deg"],
                "kecepatan_ms":r["kecepatan_ms"]
            })
    if "checklist_state" not in locals():
        checklist_state = {s:{i:False for i in items} for s,items in CHECKLIST.items()}
    krb_hits_report = find_krb(site_lat,site_lon,krb_geojson)
    report = report_text(site_name,site_lat,site_lon,near_report,vtable_report,
                         wind_rows,checklist_state,krb_hits_report,notes,report_date)
    st.text_area("Pratinjau draf", report, height=420)
    st.download_button("Unduh draf laporan TXT", report.encode("utf-8"),
                       f"Draf_Evaluasi_Kegunungapian_{site_name.replace(' ','_')}.txt","text/plain")
    st.download_button("Unduh tabel gunung api sekitar tapak",
        vtable_report.to_csv(index=False).encode("utf-8"),
        "inventaris_gunung_api_sekitar_tapak.csv","text/csv")

with st.expander("Panduan data dan batasan aplikasi"):
    st.markdown("""
    **Kerangka regulasi yang ditanamkan dalam checklist**
    - Pasal 5: tiga tahapan evaluasi — pengumpulan data, pengkajian potensi produk, dan evaluasi bahaya.
    - Pasal 6 dan Lampiran I: data aktivitas gunung api lebih tua/lebih muda dari 10 juta tahun; untuk kajian aktivitas >10 juta tahun dicantumkan radius paling sedikit 150 km sesuai kondisi geologi/fisiografi dan peta skala 1:250.000.
    - Pasal 7 dan Lampiran II: pengkajian awal, karakterisasi sumber aktivitas, dan penapisan produk gunung api. Pasal 7 ayat (4) memuat ketentuan khusus produk huruf a–e dalam radius 5 km dengan probabilitas lebih besar dari 10⁻⁷ per tahun.
    - Pasal 8 dan Lampiran III: evaluasi bahaya untuk abu tefra, misil, gas, lahar, tsunami/gelombang tegak, dan fenomena atmosfer; hasil dikuantifikasi menjadi parameter dasar desain.
    - Pasal 4 ayat (2) dan Pasal 9: kombinasi bahaya serta penerapan sistem manajemen.

    **Sumber data yang perlu diprioritaskan**
    - PVMBG/MAGMA Indonesia: informasi gunung api, status aktivitas, laporan pengamatan, peta KRB, dan produk resmi terkait.
    - Smithsonian Global Volcanism Program: katalog kronologi erupsi sebagai sumber pembanding; cek konsistensi dengan sumber nasional.
    - BMKG: radiosonde/profil angin, data meteorologi, dan metadata stasiun/periode.
    - DEM/topografi: data elevasi resmi dengan resolusi dan sistem koordinat yang dinyatakan.
    - Data geologi dan endapan: peta, survei lapangan, publikasi teknis, serta data pemohon izin yang tervalidasi.

    **Fitur lanjutan yang disarankan**
    1. Integrasi API/unduhan terjadwal PVMBG dan BMKG dengan arsip tanggal pengambilan.
    2. Modul DEM: profil elevasi, analisis lembah/sungai, dan jalur lahar berbasis data hidrologi.
    3. Modul tefra: input parameter sumber erupsi dan integrasi model dispersi tervalidasi.
    4. Modul bahaya sekunder: tsunami vulkanik untuk gunung api pulau/pesisir.
    5. Pengelolaan sumber data: setiap angka punya sumber, tanggal, skala/resolusi, satuan, dan tingkat keyakinan.
    6. Matriks evaluasi per tahap yang memetakan butir dokumen pemohon ke pasal/lampiran Perka secara eksplisit.
    """)
    st.caption("Jangan menggunakan contoh angin, contoh koordinat, atau data simulasi sebagai fakta lapangan.")

st.divider()
st.caption("Si-VTAK merupakan prototipe alat bantu analisis. Penilaian resmi tetap memerlukan evaluator kompeten, data primer/sekunder tervalidasi, dan penelusuran ketentuan BAPETEN yang berlaku.")
