import json
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
import requests
from pytrends.request import TrendReq

OUTPUT_PATH = Path("data/riset-topik.json")

PILAR_KEYWORDS = {
    "Excel & Spreadsheet": [
        "rumus excel admin",
        "rekonsiliasi stok excel",
        "pivot table excel",
        "xlookup excel",
    ],
    "Akuntansi Praktis": [
        "neraca saldo excel",
        "jurnal penyesuaian excel",
        "tutup buku akuntansi",
        "laporan stok gudang",
    ],
    "Administrasi & BAPP": [
        "contoh berita acara BAPP",
        "berita acara serah terima",
        "penomoran surat resmi",
        "SOP administrasi kantor",
    ],
    "Arsip Digital": [
        "cara menata arsip digital",
        "google drive kantor",
        "penamaan file arsip",
        "arsip surat masuk keluar",
    ],
}

def rapikan_judul(query: str, pilar: str) -> str:
    q = query.strip()
    if not q:
        return ""
    q_cap = q[0].upper() + q[1:]
    if q.lower().startswith(("cara ", "contoh ", "panduan ", "apa ", "rumus ", "format ")):
        return f"{q_cap} untuk Kerja Harian"
    if pilar == "Excel & Spreadsheet":
        return f"Cara Menggunakan {q_cap} di Excel (Contoh Praktis)"
    if pilar == "Akuntansi Praktis":
        return f"Panduan {q_cap}: Langkah & Contoh Sederhana"
    if pilar == "Administrasi & BAPP":
        return f"Panduan & Contoh {q_cap} yang Rapi"
    return f"Cara Mengatur {q_cap} agar Mudah Dicari"

def ambil_autocomplete(keyword: str) -> list[str]:
    url = "https://suggestqueries.google.com/complete/search"
    params = {"client": "firefox", "hl": "id", "gl": "ID", "q": keyword}
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        res = requests.get(url, params=params, headers=headers, timeout=10)
        res.raise_for_status()
        data = res.json()
        if isinstance(data, list) and len(data) > 1:
            return [s.strip() for s in data[1] if isinstance(s, str) and s.strip()]
    except Exception as exc:
        print(f"[Autocomplete] Gagal untuk '{keyword}': {exc}")
    return []

def main():
    wib = timezone(timedelta(hours=7))
    now_str = datetime.now(wib).strftime("%Y-%m-%d %H:%M WIB")
    hasil = []
    seen = set()

    def tambah(pilar: str, seed: str, query: str, sumber: str, skor=None):
        norm = f"{pilar.lower()}::{query.strip().lower()}"
        if not query.strip() or norm in seen:
            return
        seen.add(norm)
        hasil.append({
            "pilar": pilar,
            "seed": seed,
            "kueri": query.strip(),
            "judul_saran": rapikan_judul(query, pilar),
            "sumber": sumber,
            "skor": skor,
        })

    # Inisialisasi pytrends (Indonesia, 1 bulan terakhir)
    pytrends = None
    try:
        pytrends = TrendReq(hl="id-ID", tz=-420, timeout=(10, 25))
    except Exception as exc:
        print(f"[Trends] Tidak dapat inisialisasi TrendReq: {exc}")

    trends_blocked = False
    for pilar, keywords in PILAR_KEYWORDS.items():
        for kw in keywords:
            print(f"Memeriksa [{pilar}] -> {kw}")

            # 1. Google Trends (today 1-m, geo=ID)
            if pytrends and not trends_blocked:
                try:
                    pytrends.build_payload([kw], cat=0, timeframe="today 1-m", geo="ID")
                    related = pytrends.related_queries()
                    info = related.get(kw, {}) if related else {}

                    rising_df = info.get("rising")
                    if rising_df is not None and not rising_df.empty:
                        for _, row in rising_df.head(6).iterrows():
                            tambah(pilar, kw, str(row["query"]), "Trends Naik", str(row["value"]))

                    top_df = info.get("top")
                    if top_df is not None and not top_df.empty:
                        for _, row in top_df.head(6).iterrows():
                            tambah(pilar, kw, str(row["query"]), "Trends Populer", str(row["value"]))

                    time.sleep(3)
                except Exception as exc:
                    print(f"[Trends] Gagal/limit untuk '{kw}': {exc}")
                    if "429" in str(exc):
                        trends_blocked = True
                        print("[Trends] Rate limit 429 terdeteksi, lanjutkan dengan Google Autocomplete saja.")
                    time.sleep(2)

            # 2. Google Autocomplete (selalu ringan & stabil)
            suggestions = ambil_autocomplete(kw)
            for s in suggestions[:6]:
                tambah(pilar, kw, s, "Autocomplete", None)
            time.sleep(0.8)

    payload = {
        "diperbarui": now_str,
        "periode": "1 bulan terakhir (Indonesia)",
        "total": len(hasil),
        "items": hasil,
    }

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Selesai! Tersimpan {len(hasil)} ide topik ke {OUTPUT_PATH}")

if __name__ == "__main__":
    main()
