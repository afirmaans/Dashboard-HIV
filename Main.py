import streamlit as st
import pandas as pd
import plotly.express as px
import json
import os.path
import geopandas as gpd

# --- 1. Konfigurasi Halaman & Judul ---
st.set_page_config(
    page_title="Dashboard Epidemiologi HIV",
    page_icon="🧬",
    layout="wide"
)
st.title("Dashboard Analisis Epidemiologi HIV di Jawa Barat 🧬")

# --- 2. Definisi File & Data Populasi ---
FILE_2023 = "hiv.csv" 
FILE_2024 = "hiv24.csv"
LOCAL_GEOJSON_FILE = "jabar.json"

# Data Populasi (sebagai cadangan jika data tidak lengkap)
POPULASI_2023 = {
    "KABUPATEN PURWAKARTA": 1037070, "KABUPATEN KARAWANG": 2526000,
    "KABUPATEN BEKASI": 3237420, "KABUPATEN BANDUNG BARAT": 1859640,
    "KABUPATEN PANGANDARAN": 431460, "KOTA BOGOR": 1070720,
    "KOTA SUKABUMI": 360640, "KOTA BANDUNG": 2506600,
    "KOTA CIREBON": 341980, "KOTA BEKASI": 2627210,
    "KOTA DEPOK": 2145400, "KOTA CIMAHI": 590780,
    "KOTA TASIKMALAYA": 741760, "KOTA BANJAR": 207510,
    "KABUPATEN BOGOR": 5595530, "KABUPATEN SUKABUMI": 2600000,
    "KABUPATEN CIANJUR": 2500000, "KABUPATEN BANDUNG": 3700000,
    "KABUPATEN GARUT": 2700000, "KABUPATEN TASIKMALAYA": 1900000,
    "KABUPATEN CIAMIS": 1200000, "KABUPATEN KUNINGAN": 1200000,
    "KABUPATEN CIREBON": 2400000, "KABUPATEN MAJALENGKA": 1300000,
    "KABUPATEN SUMEDANG": 1200000, "KABUPATEN INDRAMAYU": 1900000,
    "KABUPATEN SUBANG": 1600000,
}

POPULASI_2024 = {
    "KABUPATEN PURWAKARTA": 1050340, "KABUPATEN KARAWANG": 2554380,
    "KABUPATEN BEKASI": 3273870, "KABUPATEN BANDUNG BARAT": 1884190,
    "KABUPATEN PANGANDARAN": 434100, "KOTA BOGOR": 1078350,
    "KOTA SUKABUMI": 365740, "KOTA BANDUNG": 2528160,
    "KOTA CIREBON": 344850, "KOTA BEKASI": 2644060,
    "KOTA DEPOK": 2163640, "KOTA CIMAHI": 598700,
    "KOTA TASIKMALAYA": 750730, "KOTA BANJAR": 209790,
    "KABUPATEN BOGOR": 5650000, "KABUPATEN SUKABUMI": 2620000,
    "KABUPATEN CIANJUR": 2520000, "KABUPATEN BANDUNG": 3730000,
    "KABUPATEN GARUT": 2720000, "KABUPATEN TASIKMALAYA": 1920000,
    "KABUPATEN CIAMIS": 1220000, "KABUPATEN KUNINGAN": 1210000,
    "KABUPATEN CIREBON": 2420000, "KABUPATEN MAJALENGKA": 1320000,
    "KABUPATEN SUMEDANG": 1210000, "KABUPATEN INDRAMAYU": 1920000,
    "KABUPATEN SUBANG": 1620000,
}


# --- 3. Fungsi-Fungsi Pemuat Data ---

@st.cache_data
def load_data_2023(file_path):
    """Memuat 'hiv.csv' (file 17 kolom)"""
    if not os.path.exists(file_path):
        st.error(f"FATAL ERROR: File '{file_path}' tidak ditemukan.")
        return pd.DataFrame()
        
    try:
        df = pd.read_csv(file_path, index_col=0) 
        
        new_cols = [
            'Kota / Kabupaten', 'Jumlah Kasus', 'Pria', 'Wanita',
            'Pria 0-4', 'Pria 5-14', 'Pria 15-19', 'Pria 20-24', 'Pria 25-49', 'Pria >50',
            'Wanita 0-4', 'Wanita 5-14', 'Wanita 15-19', 'Wanita 20-24', 'Wanita 25-49', 'Wanita >50',
            'Tingkat Risiko'
        ]
        
        if len(df.columns) != len(new_cols):
            st.error(f"ERROR 2023: File '{file_path}' tidak memiliki 17 kolom seperti yang diharapkan.")
            return pd.DataFrame()

        df.columns = new_cols
        
        # Bersihkan nama (hapus spasi ekstra, buat huruf besar)
        df['Kota / Kabupaten'] = df['Kota / Kabupaten'].str.strip().str.upper()
        
        numeric_cols = [col for col in new_cols if col not in ['Kota / Kabupaten', 'Tingkat Risiko']]
        df[numeric_cols] = df[numeric_cols].apply(pd.to_numeric, errors='coerce').fillna(0)

        df['Populasi'] = df['Kota / Kabupaten'].map(POPULASI_2023)
        df['Prevalensi (per 100.000)'] = (df['Jumlah Kasus'] / df['Populasi']) * 100000
        df['Prevalensi (per 100.000)'] = df['Prevalensi (per 100.000)'].fillna(0)
        df['Kota / Kabupaten'] = df['Kota / Kabupaten'].apply(lambda x: 'KABUPATEN BANDUNGBARAT' if x == 'KABUPATEN BANDUNG BARAT' else x)
        
        return df
    except Exception as e:
        st.error(f"Gagal memuat '{file_path}': {e}.")
        return pd.DataFrame()

@st.cache_data
def load_data_2024(file_path):
    """Memuat 'hiv24.csv' (file 2 kolom dengan pemisah ';')"""
    if not os.path.exists(file_path):
        st.error(f"FATAL ERROR: File '{file_path}' tidak ditemukan.")
        return pd.DataFrame()
        
    try:
        # PENTING: sep=';' (titik koma) dan lewati baris ke-2 [1]
        df = pd.read_csv(file_path)
        df = df.copy()
        if 'Kota / Kabupaten' not in df.columns or 'Jumlah Kasus' not in df.columns:
            st.error(f"ERROR 2024: File '{file_path}' tidak memiliki kolom 'Kota / Kabupaten' dan 'Jumlah Kasus'.")
            return pd.DataFrame()

        # Bersihkan nama (hapus spasi ekstra, buat huruf besar)
        df['Kota / Kabupaten'] = df['Kota / Kabupaten'].str.strip().str.upper()
        
        # Hapus baris yang mungkin kosong setelah di-strip
        df = df[df['Kota / Kabupaten'] != ""]
        
        # PERBAIKAN NAMA OTOMATIS: Ubah 'BANDUNG' -> 'KABUPATEN BANDUNG'
        # Buat kamus perbaikan dari data populasi (semua 27 nama)
        correction_map = {name.replace("KABUPATEN ", "").replace("KOTA ", ""): name for name in POPULASI_2024.keys()}
        
        # Terapkan perbaikan:
        # 1. Coba cocokkan langsung (misal: "KOTA BANDUNG" -> "KOTA BANDUNG")
        # 2. Jika gagal, coba cocokkan tanpa "KOTA" (misal: "BANDUNG" -> "KABUPATEN BANDUNG")
        # df['Kota / Kabupaten'] = df['Kota / Kabupaten'].map(POPULASI_2024).fillna(df['Kota / Kabupaten'].map(correction_map))
        
        df['Jumlah Kasus'] = pd.to_numeric(df['Jumlah Kasus'], errors='coerce')
        df = df.dropna(subset=['Kota / Kabupaten', 'Jumlah Kasus'])
        
        df['Populasi'] = df['Kota / Kabupaten'].map(POPULASI_2024)
        df['Prevalensi (per 100.000)'] = (df['Jumlah Kasus'] / df['Populasi']) * 100000
        df['Prevalensi (per 100.000)'] = df['Prevalensi (per 100.000)'].fillna(0)

        df['Kota / Kabupaten'] = df['Kota / Kabupaten'].apply(lambda x: 'KABUPATEN BANDUNGBARAT' if x == 'KABUPATEN BANDUNG BARAT' else x)
        
        return df
    except Exception as e:
        st.error(f"Gagal memuat file CSV '{file_path}': {e}")
        return pd.DataFrame()

@st.cache_data
def load_and_filter_geojson(file_path):
    """Memuat file GeoJSON GADM, memfilternya hanya untuk Jawa Barat,
    dan membuat KUNCI PENCOCOKAN (MATCH_KEY)."""
    if not os.path.exists(file_path):
        st.error(f"FATAL ERROR: File Peta '{file_path}' tidak ditemukan.")
        return None
        
    try:
        d_map = gpd.read_file(file_path)
        d_map = d_map[d_map['NAME_1'] == 'JawaBarat'].copy()
        d_map['MATCH_KEY'] = d_map.apply(
            lambda row: f"KOTA {row['NAME_2'].replace('Kota','').strip().upper()}" 
            if 'Kota' in row['TYPE_2'] 
            else f"KABUPATEN {row['NAME_2'].replace('Kabupaten','').strip().upper()}", 
            axis=1
        )
        d_map = d_map.to_crs(epsg=4326)
        d_map = json.loads(d_map.to_json())
        return d_map
        
    except Exception as e:
        st.error(f"Gagal memuat atau memfilter file GeoJSON: {e}")
        return None

# --- 4. Memuat Semua Data ---
df_2023 = load_data_2023(FILE_2023)
df_2024 = load_data_2024(FILE_2024)
# Panggil fungsi baru untuk memuat DAN memfilter peta
geojson_jabar = load_and_filter_geojson(LOCAL_GEOJSON_FILE)
# PERHATIKAN: Kunci peta sekarang adalah 'MATCH_KEY' yang baru kita buat
feature_key = "properties.MATCH_KEY" 

# --- 5. Tampilan Dashboard (dengan Tabs) ---
tab_peta, tab_temporal, tab_2023, tab_2024, = st.tabs(["Peta Spasial", "Plot Temporal", "Analisis Data 2023", "Analisis Data 2024"])

# --- TAB PETA SPASIAL ---
with tab_peta:
    st.header("Peta Spasial HIV Jawa Barat")
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Peta Tahun 2023")
        if not df_2023.empty and geojson_jabar is not None:
            map_metric_2023 = st.radio(
                "Metrik Peta 2023:",
                ("Jumlah Kasus", "Prevalensi (per 100.000 Penduduk)"),
                horizontal=True, key="radio_2023"
            )
            color_col = "Prevalensi (per 100.000)" if map_metric_2023 == "Prevalensi (per 100.000 Penduduk)" else "Jumlah Kasus"
            color_scale = "OrRd" if map_metric_2023 == "Prevalensi (per 100.000 Penduduk)" else "Reds"
            hover_data = {"Jumlah Kasus": True, "Prevalensi (per 100.000)": ":.2f", "Populasi": True, "Kota / Kabupaten": False}
            
            fig_map_2023 = px.choropleth_mapbox(
                df_2023, geojson=geojson_jabar, locations="Kota / Kabupaten",
                featureidkey=feature_key, color=color_col,
                color_continuous_scale=color_scale,
                mapbox_style="carto-positron", zoom=7.5,
                center={"lat": -6.9175, "lon": 107.6191},
                opacity=0.7, hover_name="Kota / Kabupaten",
                hover_data=hover_data, title="Peta HIV 2023"
            )
            fig_map_2023.update_layout(margin={"r":0,"t":40,"l":0,"b":0})
            st.plotly_chart(fig_map_2023, use_container_width=True)
            with st.expander("Lihat Data 2023 (Telah dibersihkan)"):
                st.dataframe(df_2023)
        else:
            st.error("Gagal memuat data 2023 atau GeoJSON.")
            
    with col2:
        st.subheader("Peta Tahun 2024")
        if not df_2024.empty and geojson_jabar is not None:
            map_metric_2024 = st.radio(
                "Metrik Peta 2024:",
                ("Jumlah Kasus", "Prevalensi (per 100.000 Penduduk)"),
                horizontal=True, key="radio_2024"
            )
            color_col = "Prevalensi (per 100.000)" if map_metric_2024 == "Prevalensi (per 100.000 Penduduk)" else "Jumlah Kasus"
            color_scale = "OrRd" if map_metric_2024 == "Prevalensi (per 100.000 Penduduk)" else "Reds"
            hover_data = {"Jumlah Kasus": True, "Prevalensi (per 100.000)": ":.2f", "Populasi": True, "Kota / Kabupaten": False}
            
            fig_map_2024 = px.choropleth_mapbox(
                df_2024, geojson=geojson_jabar, locations="Kota / Kabupaten",
                featureidkey=feature_key, color=color_col,
                color_continuous_scale=color_scale,
                mapbox_style="carto-positron", zoom=7.5,
                center={"lat": -6.9175, "lon": 107.6191},
                opacity=0.7, hover_name="Kota / Kabupaten",
                hover_data=hover_data, title="Peta HIV 2024"
            )
            fig_map_2024.update_layout(margin={"r":0,"t":40,"l":0,"b":0})
            st.plotly_chart(fig_map_2024, use_container_width=True)
            with st.expander("Lihat Data 2024 (Telah dibersihkan)"):
                st.dataframe(df_2024)
        else:
            st.error("Gagal memuat data 2024 atau GeoJSON.")

# --- TAB TEMPORAL ----
pd.read_csv("temporal.csv", sep=";")

with tab_temporal:
    st.header("Plot Temporal Tren Kasus HIV Jawa Barat")

    TEMPORAL_FILE = "temporal.csv"

    if os.path.exists(TEMPORAL_FILE):
        try:
            # Pakai delimiter ;
            df_temp = pd.read_csv(TEMPORAL_FILE, sep=";")

            # Normalisasi nama kolom
            df_temp.columns = df_temp.columns.str.strip().str.lower()

            # Cek kolom
            if "tahun" not in df_temp.columns or "total" not in df_temp.columns:
                st.error(f"Kolom yang ditemukan: {list(df_temp.columns)} "
                         " → File ini harus berisi kolom 'tahun' dan 'total'.")
            else:
                # Konversi tipe data
                df_temp["tahun"] = pd.to_numeric(df_temp["tahun"], errors="coerce")
                df_temp["total"] = pd.to_numeric(df_temp["total"], errors="coerce")
                df_temp = df_temp.dropna(subset=["tahun"])

                st.subheader("Tabel Data Temporal")
                st.dataframe(df_temp)

                # Plot garis
                fig_temp = px.line(
                    df_temp,
                    x="tahun",
                    y="total",
                    markers=True,
                    title="Tren Total Kasus HIV per Tahun"
                )

                fig_temp.update_layout(
                    xaxis_title="Tahun",
                    yaxis_title="Total Kasus",
                    hovermode="x unified"
                )

                st.subheader("Visualisasi Tren per Tahun")
                st.plotly_chart(fig_temp, use_container_width=True)

        except Exception as e:
            st.error(f"Terjadi kesalahan saat membaca temporal.csv: {e}")

    else:
        st.warning("File 'temporal.csv' tidak ditemukan. Pastikan file berada dalam folder yang sama dengan script.")


# --- TAB ANALISIS 2023 ---
with tab_2023:
    st.header(f"Analisis Data Tahun 2023")
    
    if not df_2023.empty:
        st.subheader("1. Tabel Data 2023")
        st.dataframe(df_2023.style.format({
            "Prevalensi (per 100.000)": "{:.2f}",
            "Populasi": "{:,.0f}"
        }))
        st.divider()

        st.subheader("2. Ukuran Epidemi Frekuensi")
        
        total_pria = df_2023['Pria'].sum()
        total_wanita = df_2023['Wanita'].sum()
        total_kasus = df_2023['Jumlah Kasus'].sum()

        col_gender, col_age = st.columns(2)

        with col_gender:
            st.markdown("##### Proporsi Berdasarkan Gender")
            gender_data = pd.DataFrame({'Gender': ['Pria', 'Wanita'], 'Jumlah Kasus': [total_pria, total_wanita]})
            fig_gender = px.pie(
                gender_data, names='Gender', values='Jumlah Kasus',
                title='Proporsi Kasus HIV (Total Jabar 2023)', hole=0.3
            )
            fig_gender.update_traces(textinfo='percent+label+value')
            st.plotly_chart(fig_gender, use_container_width=True)

        with col_age:
            st.markdown("##### Distribusi Berdasarkan Umur dan Gender")
            age_cols_pria = ['Pria 0-4', 'Pria 5-14', 'Pria 15-19', 'Pria 20-24', 'Pria 25-49', 'Pria >50']
            age_cols_wanita = ['Wanita 0-4', 'Wanita 5-14', 'Wanita 15-19', 'Wanita 20-24', 'Wanita 25-49', 'Wanita >50']
            
            pria_sums = df_2023[age_cols_pria].sum().rename(lambda x: x.replace('Pria ', ''))
            wanita_sums = df_2023[age_cols_wanita].sum().rename(lambda x: x.replace('Wanita ', ''))
            
            age_data_pria = pria_sums.reset_index(name='Jumlah Kasus').assign(Gender='Pria')
            age_data_wanita = wanita_sums.reset_index(name='Jumlah Kasus').assign(Gender='Wanita')
            age_dist_data = pd.concat([age_data_pria, age_data_wanita]).rename(columns={'index': 'Kelompok Umur'})
            
            fig_age = px.bar(
                age_dist_data, x='Kelompok Umur', y='Jumlah Kasus',
                color='Gender', barmode='group',
                title='Distribusi Kasus HIV Berdasarkan Umur & Gender'
            )
            st.plotly_chart(fig_age, use_container_width=True)
        st.divider()

        st.subheader("3. Ukuran Epidemi Asosiasi")
        st.caption("Rasio proporsi kasus Pria vs. Wanita.")
        if total_wanita > 0:
            ratio = total_pria / total_wanita
            st.metric(
                label="Rasio Kasus Pria : Wanita (Total Jabar 2023)",
                value=f"{ratio:.2f} : 1"
            )
            st.caption(f"Terdapat {ratio:.2f} kasus Pria untuk setiap 1 kasus Wanita. ({total_pria:,.0f} Pria / {total_wanita:,.0f} Wanita)")
        else:
            st.warning("Data wanita 0, rasio tidak dapat dihitung.")

    else:
        st.error(f"Gagal memuat data dari '{FILE_2023}'. Analisis 2023 tidak dapat ditampilkan.")

# --- TAB ANALISIS 2024 ---
with tab_2024:
    st.header(f"Analisis Data Tahun 2024")
    
    if not df_2024.empty:
        st.subheader("1. Tabel Data 2024")
        st.dataframe(df_2024[['Kota / Kabupaten', 'Jumlah Kasus', 'Populasi', 'Prevalensi (per 100.000)']].style.format({
            "Prevalensi (per 100.000)": "{:.2f}",
            "Populasi": "{:,.0f}",
            "Jumlah Kasus": "{:,.0f}"
        }))
        
        total_kasus24 = df_2024['Jumlah Kasus'].sum()
        total_populasi_2024 = df_2024['Populasi'].sum()
        
        if total_populasi_2024 > 0:
            prevalensi_jabar_2024 = (total_kasus24 / total_populasi_2024) * 100000
            st.metric(
                label="2. Prevalensi Jawa Barat 2024 (per 100.000 Penduduk)",
                value=f"{prevalensi_jabar_2024:.2f}"
            )
            st.caption(f"Dihitung dari {total_kasus24:,.0f} kasus dibagi {total_populasi_2024:,.0f} total estimasi populasi.")
        else:
            st.warning("Total populasi 2024 tidak ditemukan. Prevalensi agregat tidak dapat dihitung.")
            
    else:
        st.error(f"Gagal memuat data dari '{FILE_2024}'. Analisis 2024 tidak dapat ditampilkan.")