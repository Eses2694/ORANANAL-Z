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

# İki Ayrı Sekme Oluştur (Mevcut Bet365 bozulmadan korunur)
sekme1, sekme2 = st.tabs(["🏆 Bet365 Ana Ligler", "🌍 Nowgoal Tüm Dünya & Alt Ligler"])

# Ortak Kart Çizdirme Fonksiyonu
def analiz_ve_kartlari_ciz(bulten_df, kaynak_tipi):
    col1, col2 = st.columns(2)
    with col1:
        sadece_100 = st.toggle("🔥 Sadece %100 Tutanlar", value=False, key=f"t100_{kaynak_tipi}")
    with col2:
        sadece_a6 = st.toggle("⚽ Sadece +6 Gol Potansiyeli", value=False, key=f"ta6_{kaynak_tipi}")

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

    for _, mac in bulten_df.iterrows():
        mac_adi = f"{mac['HomeTeam']} - {mac['AwayTeam']}"
        tarih = str(mac.get('Date', ''))[:10]
        saat = str(mac.get('Time', ''))[:5]
        lig_bilgi = f"🏆 {mac['Lig']}  |  " if 'Lig' in mac and pd.notna(mac['Lig']) else ""
        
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
                st.caption(f"{lig_bilgi}📅 {tarih} {saat}  |  2.5 Üst Açılış: **{mac.get('B365>2.5','-')}**  |  Alt: **{mac.get('B365<2.5','-')}**")
                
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

# --- 1. SEKME: MEVCUT BET365 SİSTEMİ ---
with sekme1:
    fikstur_listesi = []
    for dosya in os.listdir("."):
        if dosya.endswith((".xlsx", ".xls")) and ("fixture" in dosya.lower()):
            df_f = pd.read_excel(dosya).rename(columns={'Home': 'HomeTeam', 'Away': 'AwayTeam'})
            fikstur_listesi.append(df_f)
            
    if fikstur_listesi:
        bulten_bet365 = pd.concat(fikstur_listesi, ignore_index=True).dropna(subset=['HomeTeam', 'AwayTeam']).drop_duplicates(subset=['HomeTeam', 'AwayTeam'])
        st.caption(f"📊 Arşiv: {len(df_arsiv)} maç | 📅 Bet365 Fikstür: {len(bulten_bet365)} maç")
        analiz_ve_kartlari_ciz(bulten_bet365, "bet365")
    else:
        st.warning("Bet365 fikstür dosyası bulunamadı.")

# --- 2. SEKME: NOWGOAL TÜM DÜNYA & ALT LİGLER ---
with sekme2:
    if os.path.exists("nowgoal_gunluk_bulten.xlsx"):
        df_ng = pd.read_excel("nowgoal_gunluk_bulten.xlsx")
        # Nowgoal sütunlarını analiz motorunun standart isimleriyle eşle
        df_ng = df_ng.rename(columns={
            'Ev_Sahibi': 'HomeTeam',
            'Deplasman': 'AwayTeam',
            'Saat': 'Date',
            'Ust_Acilis': 'B365>2.5',
            'Alt_Acilis': 'B365<2.5'
        })
        # Sadece 2.5 gol baremine sahip maçları veya tüm açılış oranlarını eşleştir
        if 'Gol_Baremi' in df_ng.columns:
            df_ng['Gol_Baremi_Str'] = df_ng['Gol_Baremi'].astype(str).str.replace(",", ".")
            df_ng = df_ng[df_ng['Gol_Baremi_Str'] == '2.5']
            
        df_ng = df_ng.dropna(subset=['HomeTeam', 'AwayTeam']).drop_duplicates(subset=['HomeTeam', 'AwayTeam'])
        st.caption(f"🌍 Nowgoal 2.5 Barem Açılışlı Maç Sayısı: {len(df_ng)} maç")
        analiz_ve_kartlari_ciz(df_ng, "nowgoal")
    else:
        st.info("Henüz 'nowgoal_gunluk_bulten.xlsx' dosyası yüklenmemiş. Bilgisayarınızdan çekip GitHub'a yüklediğinizde burada tüm dünya maçları görünecektir.")
