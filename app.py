import streamlit as st
import pandas as pd
import os

st.set_page_config(page_title="2026 Oran Analiz", page_icon="⚽", layout="centered")

st.title("⚽ 2026 Oran Analiz Paneli")

def verileri_oku():
    arsiv_parcalari = []

    # 1. Ana Avrupa Arşivini Oku (2.5 Alt/Üst + Handikap + 1-0-2)
    if os.path.exists("all-euro-data-2026-2027.xlsx"):
        tum_sayfalar = pd.read_excel("all-euro-data-2026-2027.xlsx", sheet_name=None)
        df_ham = pd.concat(tum_sayfalar.values(), ignore_index=True)
        df_ham['Tarih_Formatli'] = pd.to_datetime(df_ham['Date'], dayfirst=True, errors='coerce')
        df_ana = df_ham[df_ham['Tarih_Formatli'].dt.year == 2026].copy()
        df_ana = df_ana.dropna(subset=['HomeTeam', 'AwayTeam', 'FTHG', 'FTAG'])
        arsiv_parcalari.append(df_ana)

    # 2. Ekstra Dünya Ligleri Arşivini Oku (Brezilya, Arjantin, Japonya, ABD, İskandinav vb.)
    if os.path.exists("arsiv_2026_temiz.xlsx"):
        df_ekstra = pd.read_excel("arsiv_2026_temiz.xlsx")
        df_ekstra = df_ekstra.rename(columns={
            'Ev_Sahibi': 'HomeTeam', 'Deplasman': 'AwayTeam',
            'Ev_Gol': 'FTHG', 'Dep_Gol': 'FTAG',
            'IY_Ev_Gol': 'HTHG', 'IY_Dep_Gol': 'HTAG',
            'Oran_1': 'B365H', 'Oran_X': 'B365D', 'Oran_2': 'B365A',
            'Ort_Oran_1': 'AvgH', 'Ort_Oran_X': 'AvgD', 'Ort_Oran_2': 'AvgA'
        })
        df_ekstra = df_ekstra.dropna(subset=['HomeTeam', 'AwayTeam', 'FTHG', 'FTAG'])
        arsiv_parcalari.append(df_ekstra)

    # İki arşivi birleştir ve aynı maç varsa tekrarları temizle
    df_arsiv = pd.concat(arsiv_parcalari, ignore_index=True, sort=False)
    df_arsiv = df_arsiv.drop_duplicates(subset=['HomeTeam', 'AwayTeam', 'FTHG', 'FTAG'])

    # Sonuçları hesapla
    df_arsiv['Toplam_Gol'] = df_arsiv['FTHG'] + df_arsiv['FTAG']
    df_arsiv['IY_Gol'] = df_arsiv['HTHG'].fillna(0) + df_arsiv['HTAG'].fillna(0)
    df_arsiv['AU_15'] = df_arsiv['Toplam_Gol'].apply(lambda x: '1.5 ÜST' if x > 1.5 else '1.5 ALT')
    df_arsiv['AU_25'] = df_arsiv['Toplam_Gol'].apply(lambda x: '2.5 ÜST' if x > 2.5 else '2.5 ALT')
    df_arsiv['AU_35'] = df_arsiv['Toplam_Gol'].apply(lambda x: '3.5 ÜST' if x > 3.5 else 'YOK')
    df_arsiv['IY_05'] = df_arsiv['IY_Gol'].apply(lambda x: 'İY 0.5 ÜST' if x > 0.5 else 'İY 0.5 ALT')
    df_arsiv['KG'] = df_arsiv.apply(lambda r: 'KG VAR' if (r['FTHG'] > 0 and r['FTAG'] > 0) else 'KG YOK', axis=1)

    # 3. Güncel Fikstürleri Oku
    fikstur_listesi = []
    for dosya in os.listdir("."):
        if dosya.endswith((".xlsx", ".xls")) and ("fixture" in dosya.lower()):
            df_f = pd.read_excel(dosya)
            if 'HomeTeam' not in df_f.columns and 'Home' in df_f.columns:
                df_f = df_f.rename(columns={'Home': 'HomeTeam', 'Away': 'AwayTeam'})
            df_f = df_f.loc[:, ~df_f.columns.duplicated()].copy()
            fikstur_listesi.append(df_f)

    if not fikstur_listesi:
        return df_arsiv, pd.DataFrame()

    bulten = pd.concat(fikstur_listesi, ignore_index=True, sort=False).dropna(subset=['HomeTeam', 'AwayTeam'])
    bulten = bulten.drop_duplicates(subset=['HomeTeam', 'AwayTeam'])

    bulten['Siralama_Tarihi'] = pd.to_datetime(bulten['Date'], dayfirst=True, errors='coerce')
    if 'Time' in bulten.columns:
        bulten['Siralama_Saati'] = bulten['Time'].fillna('00:00').astype(str).str[:5]
    else:
        bulten['Siralama_Saati'] = '00:00'

    bulten = bulten.sort_values(by=['Siralama_Tarihi', 'Siralama_Saati'], ascending=[True, True], na_position='last')
    return df_arsiv, bulten

df_arsiv, bulten = verileri_oku()

if bulten.empty:
    st.error("⚠️ GitHub klasöründe fikstür dosyası bulunamadı. Lütfen 'fixtures.xlsx' dosyasını yükleyin.")
    st.stop()

st.caption(f"📊 Birleşik 2026 Arşivi: {len(df_arsiv)} maç | 📅 Güncel Fikstür: {len(bulten)} maç")

col1, col2 = st.columns(2)
with col1:
    sadece_yuzde_100 = st.toggle("🔥 Sadece %100 Tutanlar", value=False)
with col2:
    sadece_arti_6 = st.toggle("⚽ Sadece +6 Gol Potansiyeli", value=False)

st.divider()

oran_sutunlari = [
    'B365>2.5', 'B365<2.5', 'B365AHH', 'B365AHA', 
    'Avg>2.5', 'Avg<2.5', 'Max>2.5', 'Max<2.5',
    'PSH', 'PSA', 'AvgH', 'AvgA'
]
oran_etiketleri = {
    'B365>2.5': 'Bet365 2.5 Üst', 'B365<2.5': 'Bet365 2.5 Alt',
    'B365AHH': 'Handikap Ev', 'B365AHA': 'Handikap Dep',
    'Avg>2.5': 'Ort. 2.5 Üst', 'Avg<2.5': 'Ort. 2.5 Alt',
    'Max>2.5': 'Max 2.5 Üst', 'Max<2.5': 'Max 2.5 Alt',
    'PSH': 'Pinnacle Ev Açılış', 'PSA': 'Pinnacle Dep Açılış',
    'AvgH': 'Ort. Ev Açılış', 'AvgA': 'Ort. Dep Açılış'
}
sonuc_sutunlari = ['AU_15', 'AU_25', 'AU_35', 'IY_05', 'KG']
kategori_esikleri = {'AU_15': 92, 'AU_25': 80, 'AU_35': 80, 'IY_05': 88, 'KG': 100}
min_mac = 6
min_arti6_yuzde = 30

bulunan_sayisi = 0

for _, mac in bulten.iterrows():
    mac_adi = f"{mac['HomeTeam']} - {mac['AwayTeam']}"
    tarih = mac['Siralama_Tarihi'].strftime('%d.%m.%Y') if pd.notna(mac['Siralama_Tarihi']) else str(mac.get('Date', ''))[:10]
    saat = str(mac.get('Time', ''))[:5] if pd.notna(mac.get('Time')) else ""
    lig = str(mac.get('Div', mac.get('League', '')))
    lig_etiket = f"🏆 {lig} | " if lig and lig != 'nan' else ""
    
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
                arti_6_notlari.append((arti_6_oran, f"+6 Gol İhtimali: {etiket} ({deger}) -> {toplam} maçta {arti_6_sayisi} kez (%{arti_6_oran:.0f})"))
            
            for s in sonuc_sutunlari:
                esik = kategori_esikleri[s]
                for tahmin, tutan in gecmis[s].dropna().value_counts().items():
                    if tahmin == 'YOK':
                        continue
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
        en_iyi_2_kanit = list(dict.fromkeys([x[2] for x in kanit_listesi]))[:2]
        arti_6_notlari.sort(key=lambda x: x[0], reverse=True)

        with st.container(border=True):
            st.subheader(f"⚽ {mac_adi}")
            ust_o = mac.get('B365>2.5', '-')
            alt_o = mac.get('B365<2.5', '-')
            st.caption(f"{lig_etiket}📅 {tarih} {saat}  |  2.5 Üst Açılış: **{ust_o}**  |  Alt: **{alt_o}**")
            
            etiket_metinleri = []
            for t in tahmin_etiketleri:
                if "%100" in t:
                    etiket_metinleri.append(f":green-background[**✅ {t}**]")
                else:
                    etiket_metinleri.append(f":blue-background[{t}]")
            if etiket_metinleri:
                st.markdown("  ".join(etiket_metinleri))
            
            if arti_6_notlari:
                st.warning(f"🔥 {arti_6_notlari[0][1]}")
                
            for k in en_iyi_2_kanit:
                st.text(f"📌 {k}")

if bulunan_sayisi == 0:
    st.info("Seçili filtrelere uyan maç bulunamadı.")
