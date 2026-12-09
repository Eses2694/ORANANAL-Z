import streamlit as st
import pandas as pd
import os

st.set_page_config(page_title="2026 Oran Analiz", page_icon="⚽", layout="centered")

st.title("⚽ 2026 Oran Analiz Paneli")

def arsivi_oku():
    tum_sayfalar = pd.read_excel("all-euro-data-2026-2027.xlsx", sheet_name=None)
    df_ham = pd.concat(tum_sayfalar.values(), ignore_index=True)
    df_ham['Tarih_Formatli'] = pd.to_datetime(df_ham['Date'], dayfirst=True, errors='coerce')
    df_arsiv = df_ham[df_ham['Tarih_Formatli'].dt.year == 2026].copy()
    df_arsiv = df_arsiv.dropna(subset=['HomeTeam', 'AwayTeam', 'FTHG', 'FTAG'])
    
    df_arsiv['Toplam_Gol'] = df_arsiv['FTHG'] + df_arsiv['FTAG']
    df_arsiv['IY_Gol'] = df_arsiv['HTHG'] + df_arsiv['HTAG']
    df_arsiv['AU_15'] = df_arsiv['Toplam_Gol'].apply(lambda x: '1.5 ÜST' if x > 1.5 else '1.5 ALT')
    df_arsiv['AU_25'] = df_arsiv['Toplam_Gol'].apply(lambda x: '2.5 ÜST' if x > 2.5 else '2.5 ALT')
    df_arsiv['AU_35'] = df_arsiv['Toplam_Gol'].apply(lambda x: '3.5 ÜST' if x > 3.5 else 'YOK')
    df_arsiv['IY_05'] = df_arsiv['IY_Gol'].apply(lambda x: 'İY 0.5 ÜST' if x > 0.5 else 'İY 0.5 ALT')
    df_arsiv['KG'] = df_arsiv.apply(lambda r: 'KG VAR' if (r['FTHG'] > 0 and r['FTAG'] > 0) else 'KG YOK', axis=1)
    return df_arsiv

df_arsiv = arsivi_oku()

sekme1, sekme2 = st.tabs(["🏆 Bet365 Ana Ligler", "🌍 Nowgoal Tüm Dünya & Alt Ligler"])

# --- 1. SEKME: MEVCUT BET365 SİSTEMİ (HİÇ DOKUNULMADI) ---
with sekme1:
    fikstur_listesi = []
    for dosya in os.listdir("."):
        if dosya.endswith((".xlsx", ".xls")) and ("fixture" in dosya.lower()):
            df_f = pd.read_excel(dosya).rename(columns={'Home': 'HomeTeam', 'Away': 'AwayTeam'})
            fikstur_listesi.append(df_f)
            
    if fikstur_listesi:
        bulten_bet365 = pd.concat(fikstur_listesi, ignore_index=True).dropna(subset=['HomeTeam', 'AwayTeam']).drop_duplicates(subset=['HomeTeam', 'AwayTeam'])
        st.caption(f"📊 Arşiv: {len(df_arsiv)} maç | 📅 Bet365 Fikstür: {len(bulten_bet365)} maç")
        
        col1, col2 = st.columns(2)
        with col1:
            sadece_100 = st.toggle("🔥 Sadece %100 Tutanlar", value=False, key="t100_b365")
        with col2:
            sadece_a6 = st.toggle("⚽ Sadece +6 Gol Potansiyeli", value=False, key="ta6_b365")

        st.divider()

        oran_sutunlari = ['B365>2.5', 'B365<2.5', 'B365AHH', 'B365AHA', 'Avg>2.5', 'Avg<2.5', 'Max>2.5', 'Max<2.5']
        oran_etiketleri = {
            'B365>2.5': '2.5 Üst Açılış', 'B365<2.5': '2.5 Alt Açılış',
            'B365AHH': 'Handikap Ev', 'B365AHA': 'Handikap Dep',
            'Avg>2.5': 'Ort. 2.5 Üst', 'Avg<2.5': 'Ort. 2.5 Alt',
            'Max>2.5': 'Max 2.5 Üst', 'Max<2.5': 'Max 2.5 Alt'
        }
        sonuc_sutunlari = ['AU_15', 'AU_25', 'AU_35', 'IY_05', 'KG']
        kategori_esikleri = {'AU_15': 92, 'AU_25': 80, 'AU_35': 80, 'IY_05': 88, 'KG': 100}
        min_mac = 6
        min_arti6_yuzde = 30
        bulunan_sayisi = 0

        for _, mac in bulten_bet365.iterrows():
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
            if sadece_100:
                tahmin_etiketleri = [t for t in tahmin_etiketleri if "%100" in t]
            if sadece_a6 and not arti_6_notlari:
                continue
                
            if tahmin_etiketleri or (not sadece_100 and arti_6_notlari):
                bulunan_sayisi += 1
                kanit_listesi.sort(key=lambda x: (x[0], x[1]), reverse=True)
                en_iyi_2_kanit = list(dict.fromkeys([x[2] for x in kanit_listesi]))[:2]
                arti_6_notlari.sort(key=lambda x: x[0], reverse=True)

                with st.container(border=True):
                    st.subheader(f"⚽ {mac_adi}")
                    st.caption(f"📅 {tarih} {saat}  |  2.5 Üst Açılış: **{mac.get('B365>2.5','-')}**  |  Alt: **{mac.get('B365<2.5','-')}**")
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

# --- 2. SEKME: NOWGOAL TÜM DÜNYA & ALT LİGLER (EKSTREM BAREM FİLTRELİ) ---
with sekme2:
    if os.path.exists("nowgoal_gunluk_bulten.xlsx"):
        df_ng = pd.read_excel("nowgoal_gunluk_bulten.xlsx").dropna(subset=['Ev_Sahibi', 'Deplasman'])
        st.caption(f"🌍 Nowgoal Toplam Bülten: {len(df_ng)} maç (Tüm Alt/Üst Ligler)")
        
        ng_filtre = st.radio(
            "Gol Beklentisi Filtresi:", 
            ["🔥 Tüm Yüksek Baremler (2.75+)", "🚀 Ekstrem Gol Baremi (3.00 ve 3.25+)"], 
            horizontal=True
        )
        st.divider()
        
        ng_bulunan = 0
        for _, mac in df_ng.iterrows():
            ev, dep = mac['Ev_Sahibi'], mac['Deplasman']
            saat = str(mac.get('Saat', ''))[:16]
            barem_str = str(mac.get('Gol_Baremi', '')).replace(",", ".")
            try:
                barem_val = float(barem_str)
            except:
                barem_val = 0.0
                
            ust_o = mac.get('Ust_Acilis')
            alt_o = mac.get('Alt_Acilis')
            
            # Filtre kontrolü
            if ng_filtre == "🔥 Tüm Yüksek Baremler (2.75+)" and barem_val < 2.75:
                continue
            if ng_filtre == "🚀 Ekstrem Gol Baremi (3.00 ve 3.25+)" and barem_val < 3.00:
                continue
                
            ng_bulunan += 1
            with st.container(border=True):
                st.subheader(f"⚽ {ev} - {dep}")
                st.caption(f"📅 {saat}  |  Açılış Baremi: **{barem_str}**  |  Üst: **{ust_o}**  |  Alt: **{alt_o}**")
                
                if barem_val >= 3.25:
                    st.markdown(f":red-background[**💥 Aşırı Yüksek Gol Baremi: {barem_val} Üst ({ust_o})**]")
                    st.text("📌 Bürolar maçı standart 2.5 yerine 3.25+ bareminden açtı (Çok yüksek gol beklentisi).")
                elif barem_val >= 3.00:
                    st.markdown(f":green-background[**🚀 Ekstrem Gol Baremi: {barem_val} Üst ({ust_o})**]")
                    st.text("📌 Bürolar maçı doğrudan 3.00 gol bareminden açtı (Yüksek 2.5 Üst / +4 Gol sinyali).")
                else:
                    st.markdown(f":blue-background[**🔥 Yüksek Gol Baremi: {barem_val} Üst ({ust_o})**]")
                    st.text("📌 Bürolar maçı standart 2.5 yerine 2.75 gol bareminden açtı.")
                        
        if ng_bulunan == 0:
            st.info("Bu filtreye uyan maç bulunamadı.")
    else:
        st.info("'nowgoal_gunluk_bulten.xlsx' dosyası GitHub klasöründe bulunamadı.")
