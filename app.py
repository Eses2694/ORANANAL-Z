import streamlit as st
import pandas as pd
import os

st.set_page_config(page_title="2026 Oran Analiz", page_icon="⚽", layout="centered")

st.markdown("""
    <style>
    .mac-karti {
        background-color: #1e2130;
        padding: 15px;
        border-radius: 12px;
        margin-bottom: 12px;
        border-left: 5px solid #4CAF50;
        color: white;
    }
    .baslik { font-size: 17px; font-weight: bold; margin-bottom: 5px; }
    .alt-bilgi { font-size: 13px; color: #b0b8c4; margin-bottom: 8px; }
    .tahmin-yesil {
        background-color: #1b4332; color: #74c69d;
        padding: 4px 10px; border-radius: 6px; font-weight: bold; display: inline-block; margin: 2px; font-size: 13px;
    }
    .tahmin-normal {
        background-color: #2b3044; color: #e0e6ed;
        padding: 4px 10px; border-radius: 6px; display: inline-block; margin: 2px; font-size: 13px;
    }
    .arti6-rozet {
        background-color: #5c2b11; color: #ffb703;
        padding: 4px 10px; border-radius: 6px; font-weight: bold; display: inline-block; margin-top: 5px; font-size: 12px;
    }
    .kanit { font-size: 12px; color: #8d99ae; margin-top: 8px; border-top: 1px solid #2b3044; padding-top: 6px; }
    </style>
""", unsafe_allow_html=True)

st.title("⚽ 2026 Oran Analiz Paneli")


@st.cache_data
def verileri_oku():
    # 1. Arşiv Dosyasını Oku
    tum_sayfalar = pd.read_excel("all-euro-data-2026-2027.xlsx", sheet_name=None)
    df_ham = pd.concat(tum_sayfalar.values(), ignore_index=True)
    df_ham['Tarih_Formatli'] = pd.to_datetime(df_ham['Date'], dayfirst=True, errors='coerce')
    df_arsiv = df_ham[df_ham['Tarih_Formatli'].dt.year == 2026].copy()
    df_arsiv = df_arsiv.dropna(subset=['HomeTeam', 'AwayTeam', 'FTHG', 'FTAG'])

    df_arsiv['Toplam_Gol'] = df_arsiv['FTHG'] + df_arsiv['FTAG']
    df_arsiv['IY_Gol'] = df_arsiv['HTHG'] + df_arsiv['HTAG']
    df_arsiv['AU_15'] = df_arsiv['Toplam_Gol'].apply(lambda x: '1.5 ÜST' if x > 1.5 else '1.5 ALT')
    df_arsiv['AU_25'] = df_arsiv['Toplam_Gol'].apply(lambda x: '2.5 ÜST' if x > 2.5 else '2.5 ALT')
    df_arsiv['AU_35'] = df_arsiv['Toplam_Gol'].apply(lambda x: '3.5 ÜST' if x > 3.5 else '3.5 ALT')
    df_arsiv['IY_05'] = df_arsiv['IY_Gol'].apply(lambda x: 'İY 0.5 ÜST' if x > 0.5 else 'İY 0.5 ALT')
    df_arsiv['KG'] = df_arsiv.apply(lambda r: 'KG VAR' if (r['FTHG'] > 0 and r['FTAG'] > 0) else 'KG YOK', axis=1)

    # 2. GitHub'daki Fikstür Dosyalarını Oku (Varsa ikisini birden birleştirir)
    fikstur_listesi = []
    if os.path.exists("fixtures.xlsx"):
        fikstur_listesi.append(pd.read_excel("fixtures.xlsx"))
    if os.path.exists("dunya_fixtures.xlsx"):
        f2 = pd.read_excel("dunya_fixtures.xlsx").rename(columns={'Home': 'HomeTeam', 'Away': 'AwayTeam'})
        fikstur_listesi.append(f2)

    bulten = pd.concat(fikstur_listesi, ignore_index=True).dropna(subset=['HomeTeam', 'AwayTeam'])
    return df_arsiv, bulten


with st.spinner("GitHub dosyaları okunuyor ve analiz ediliyor..."):
    df_arsiv, bulten = verileri_oku()

st.caption(f"📊 Arşiv: {len(df_arsiv)} maç | 📅 Fikstür: {len(bulten)} maç yüklü")

# Mobil Filtreler
col1, col2 = st.columns(2)
with col1:
    sadece_yuzde_100 = st.toggle("🔥 Sadece %100 Tutanlar", value=False)
with col2:
    sadece_arti_6 = st.toggle("⚽ Sadece +6 Gol Potansiyeli", value=False)

oran_sutunlari = ['B365>2.5', 'B365<2.5', 'B365AHH', 'B365AHA', 'Avg>2.5', 'Avg<2.5', 'Max>2.5', 'Max<2.5']
oran_etiketleri = {
    'B365>2.5': 'Bet365 2.5 Üst', 'B365<2.5': 'Bet365 2.5 Alt',
    'B365AHH': 'Handikap Ev', 'B365AHA': 'Handikap Dep',
    'Avg>2.5': 'Ort. 2.5 Üst', 'Avg<2.5': 'Ort. 2.5 Alt',
    'Max>2.5': 'Max 2.5 Üst', 'Max<2.5': 'Max 2.5 Alt'
}
sonuc_sutunlari = ['AU_15', 'AU_25', 'AU_35', 'IY_05', 'KG']
kategori_esikleri = {'AU_15': 92, 'AU_25': 80, 'AU_35': 80, 'IY_05': 88, 'KG': 100}
min_mac = 6
min_arti6_yuzde = 30

bulunan_sayisi = 0

for _, mac in bulten.iterrows():
    mac_adi = f"{mac['HomeTeam']} - {mac['AwayTeam']}"
    tarih = str(mac.get('Date', ''))[:10]
    saat = str(mac.get('Time', ''))[:5]

    en_iyi = {k: ("", 0) for k in sonuc_sutunlari}
    kanit_listesi = []
    arti_6_notlari = []

    for o_sutun in oran_sutunlari:
        deger = mac.get(o_sutun)
        if pd.isna(deger) or o_sutun not in df_arsiv.columns:
            continue

        gecmis = df_arsiv[df_arsiv[o_sutun] == deger]
        toplam = len(gecmis)

        if toplam >= min_mac:
            etiket = oran_etiketleri.get(o_sutun, o_sutun)
            arti_6_sayisi = (gecmis['Toplam_Gol'] >= 6).sum()
            arti_6_oran = (arti_6_sayisi / toplam) * 100
            if arti_6_sayisi > 0 and arti_6_oran >= min_arti6_yuzde:
                arti_6_notlari.append((arti_6_oran,
                                       f"🔥 +6 Gol İhtimali: {etiket} ({deger}) -> {toplam} maçta {arti_6_sayisi} kez (%{arti_6_oran:.0f})"))

            for s in sonuc_sutunlari:
                esik = kategori_esikleri[s]
                for tahmin, tutan in gecmis[s].dropna().value_counts().items():
                    yuzde = (tutan / toplam) * 100
                    if yuzde >= esik:
                        metin = f"{etiket} ({deger}): {toplam}/{tutan} '{tahmin}' (%{yuzde:.0f})"
                        kanit_listesi.append((yuzde, toplam, metin))
                        if yuzde > en_iyi[s][1]:
                            en_iyi[s] = (f"{tahmin} (%{yuzde:.0f})", yuzde)

    tahmin_etiketleri = [v[0] for v in en_iyi.values() if v[0]]

    if sadece_yuzde_100:
        tahmin_etiketleri = [t for t in tahmin_etiketleri if "%100" in t]
    if sadece_arti_6 and not arti_6_notlari:
        continue

    if tahmin_etiketleri or (not sadece_yuzde_100 and arti_6_notlari):
        bulunan_sayisi += 1
        kanit_listesi.sort(key=lambda x: (x[0], x[1]), reverse=True)
        en_iyi_2_kanit = " | ".join(list(dict.fromkeys([x[2] for x in kanit_listesi]))[:2])

        arti_6_notlari.sort(key=lambda x: x[0], reverse=True)
        arti6_html = f'<div class="arti6-rozet">{arti_6_notlari[0][1]}</div>' if arti_6_notlari else ""

        rozetler_html = ""
        for t in tahmin_etiketleri:
            sinif = "tahmin-yesil" if "%100" in t else "tahmin-normal"
            rozetler_html += f'<span class="{sinif}">{t}</span>'

        st.markdown(f"""
        <div class="mac-karti">
            <div class="baslik">⚽ {mac_adi}</div>
            <div class="alt-bilgi">📅 {tarih} {saat} | 2.5 Üst Açılış: {mac.get('B365>2.5', '-')} | Alt: {mac.get('B365<2.5', '-')}</div>
            <div>{rozetler_html}</div>
            {arti6_html}
            <div class="kanit">📌 {en_iyi_2_kanit}</div>
        </div>
        """, unsafe_allow_html=True)

if bulunan_sayisi == 0:
    st.info("Seçili filtrelere uyan maç bulunamadı.")
