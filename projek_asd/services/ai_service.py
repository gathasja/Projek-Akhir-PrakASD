import json
import re
import requests
import streamlit as st
from services.tmdb_service import ambil_katalog_tmdb
from utils.dsa_helpers import hitung_frekuensi_genre


def _ringkas_histori_pengguna(
    watchlist: list,
    watched_films: list,
    filter_stack: list,
    filter_aktif: dict,
) -> tuple[str, set[str]]:
    """
    Membangun ringkasan konteks dari:
    1. Histori Watchlist & Film Sudah Ditonton (Dictionary frekuensi genre + judul yang sudah ada)
    2. Histori Filter Stack (LIFO) & filter aktif di sidebar
    """
    semua_koleksi = watchlist + watched_films
    judul_sudah_ada = {f.get("judul", "").strip().lower() for f in semua_koleksi if f.get("judul")}

    # 1. Analisis Histori Watchlist & Watched
    if semua_koleksi:
        freq_genre = hitung_frekuensi_genre(semua_koleksi)
        genre_urut = sorted(freq_genre.items(), key=lambda x: x[1], reverse=True)
        top_genres = ", ".join([f"{g} ({jml}x)" for g, jml in genre_urut[:4]]) or "Beragam"
        daftar_judul_koleksi = ", ".join([f"{f['judul']} ({f.get('tahun', '-')})" for f in semua_koleksi[:10]])
        avg_rating = round(sum(f.get("rating_persen", 0) for f in semua_koleksi) / len(semua_koleksi), 1)
        info_watchlist = (
            f"- Film di Watchlist & Sudah Ditonton: {daftar_judul_koleksi}\n"
            f"- Genre yang paling sering disimpan/ditonton: {top_genres}\n"
            f"- Rata-rata rating selera pengguna: {avg_rating}%"
        )
    else:
        info_watchlist = "- Pengguna belum memiliki histori Watchlist atau film yang sudah ditonton."

    # 2. Analisis Histori Filter Stack (LIFO) + Filter Aktif
    kumpulan_filter = list(filter_stack) + ([filter_aktif] if filter_aktif else [])
    genre_filter_set = []
    rentang_tahun_list = []
    rentang_durasi_list = []
    min_rating_list = []

    for snap in kumpulan_filter:
        for g in snap.get("genre", []):
            if g not in genre_filter_set:
                genre_filter_set.append(g)
        if snap.get("year"):
            rentang_tahun_list.append(snap["year"])
        if snap.get("duration"):
            rentang_durasi_list.append(snap["duration"])
        if snap.get("rating") is not None:
            min_rating_list.append(snap["rating"])

    if kumpulan_filter:
        tahun_min = min(t[0] for t in rentang_tahun_list) if rentang_tahun_list else 1980
        tahun_max = max(t[1] for t in rentang_tahun_list) if rentang_tahun_list else 2026
        dur_min = min(d[0] for d in rentang_durasi_list) if rentang_durasi_list else 30
        dur_max = max(d[1] for d in rentang_durasi_list) if rentang_durasi_list else 240
        rating_pref = max(min_rating_list) if min_rating_list else 50

        info_filter = (
            f"- Jumlah riwayat filter tersimpan di Stack: {len(filter_stack)} snapshot\n"
            f"- Genre yang pernah dicari/difilter: {', '.join(genre_filter_set) if genre_filter_set else 'Semua Genre'}\n"
            f"- Preferensi tahun rilis dari filter: {tahun_min} - {tahun_max}\n"
            f"- Preferensi durasi dari filter: {dur_min} - {dur_max} menit\n"
            f"- Minimal rating dari filter: {rating_pref}%"
        )
    else:
        info_filter = "- Belum ada riwayat filter tersimpan."

    ringkasan = f"{info_watchlist}\n{info_filter}"
    return ringkasan, judul_sudah_ada


def _ambil_model_aktif(url_models: str, headers: dict, preferensi: list[str]) -> list[str]:
    """Mengambil daftar ID model aktif dari API agar tidak terkena error 404 model_not_found."""
    try:
        r = requests.get(url_models, headers=headers, timeout=10)
        if r.status_code == 200:
            data = r.json().get("data", [])
            tersedia = [m.get("id") for m in data if m.get("id")]
            # Urutkan sesuai daftar preferensi yang tersedia di akun tersebut
            cocok = [p for p in preferensi if p in tersedia]
            # Tambahkan model lain (khususnya yang :free untuk OpenRouter) sebagai cadangan
            cadangan = [
                m for m in tersedia
                if m not in cocok and ("free" in m or "llama" in m or "gemini" in m or "qwen" in m)
            ]
            return (cocok + cadangan)[:4] if (cocok + cadangan) else preferensi
    except Exception:
        pass
    return preferensi


def _panggil_llm_json(prompt_sistem: str, prompt_user: str, openrouter_key: str, groq_key: str) -> tuple[list, str]:
    """
    Memanggil OpenRouter API (utama) atau Groq API (cadangan/fallback) secara dinamis
    agar kebal terhadap perubahan nama model (404 model_not_found).
    """
    or_key = (openrouter_key or "").strip()
    gr_key = (groq_key or "").strip()

    kandidat_provider = []

    if or_key and "ISI_OPENROUTER_API_KEY" not in or_key:
        headers_or = {
            "Authorization": f"Bearer {or_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://cinematch-app.streamlit.app",
            "X-Title": "CineMatch",
        }
        model_or = _ambil_model_aktif(
            "https://openrouter.ai/api/v1/models",
            headers_or,
            [
                "openrouter/free",
                "google/gemini-2.0-flash-exp:free",
                "meta-llama/llama-3.3-70b-instruct:free",
                "qwen/qwen-2.5-72b-instruct:free",
            ],
        )
        for m in model_or:
            kandidat_provider.append({
                "nama": f"OpenRouter ({m})",
                "url": "https://openrouter.ai/api/v1/chat/completions",
                "headers": headers_or,
                "model": m,
            })

    if gr_key and "ISI_GROQ_API_KEY" not in gr_key:
        headers_gr = {
            "Authorization": f"Bearer {gr_key}",
            "Content-Type": "application/json",
        }
        model_gr = _ambil_model_aktif(
            "https://api.groq.com/openai/v1/models",
            headers_gr,
            [
                "llama-3.1-8b-instant",
                "openai/gpt-oss-120b",
                "openai/gpt-oss-20b",
                "qwen/qwen3-32b",
            ],
        )
        for m in model_gr:
            kandidat_provider.append({
                "nama": f"Groq ({m})",
                "url": "https://api.groq.com/openai/v1/chat/completions",
                "headers": headers_gr,
                "model": m,
            })

    if not kandidat_provider:
        raise ValueError(
            "OPENROUTER_API_KEY maupun GROQ_API_KEY belum diisi di `.streamlit/secrets.toml`."
        )

    error_terakhir = "Gagal menghubungi layanan AI."
    for prov in kandidat_provider:
        payload = {
            "model": prov["model"],
            "messages": [
                {"role": "system", "content": prompt_sistem},
                {"role": "user", "content": prompt_user},
            ],
            "temperature": 0.6,
        }

        try:
            resp = requests.post(prov["url"], headers=prov["headers"], json=payload, timeout=25)
            if resp.status_code != 200:
                error_terakhir = f"{prov['nama']} HTTP {resp.status_code}: {resp.text[:180]}"
                continue

            konten = resp.json()["choices"][0]["message"]["content"].strip()
            konten = re.sub(r"^```(?:json)?\s*|\s*```$", "", konten, flags=re.IGNORECASE).strip()
            match_json = re.search(r"\{.*\}", konten, flags=re.DOTALL)
            if match_json:
                konten = match_json.group(0)

            parsed = json.loads(konten)
            rekomendasi = parsed.get("recommendations", [])
            if isinstance(rekomendasi, list) and rekomendasi:
                return rekomendasi, prov["nama"]
        except Exception as e:
            error_terakhir = f"{prov['nama']} error: {e}"
            continue

    raise RuntimeError(error_terakhir)


def cari_rekomendasi_ai(
    mood_prompt: str,
    tmdb_key: str,
    openrouter_key: str = "",
    groq_key: str = "",
    gunakan_histori: bool = True,
) -> tuple[list, str]:
    """
    Menghasilkan rekomendasi film dari AI berdasarkan Mood pengguna + Histori Watchlist & Filter Stack,
    lalu mengambil detail & poster resminya dari TMDB API.
    """
    st.session_state["ai_error"] = None

    watchlist = st.session_state.get("watchlist", [])
    watched_films = st.session_state.get("watched_films", [])
    filter_stack = st.session_state.get("filter_stack_data", [])
    filter_aktif = {
        "genre": st.session_state.get("f_genre", []),
        "duration": st.session_state.get("f_duration", (30, 240)),
        "rating": st.session_state.get("f_rating", 50),
        "year": st.session_state.get("f_year", (1995, 2026)),
    }

    ringkasan_histori, judul_sudah_ada = _ringkas_histori_pengguna(
        watchlist, watched_films, filter_stack, filter_aktif
    )

    prompt_sistem = (
        "Kamu adalah kurator film cerdas untuk aplikasi CineMatch. "
        "Tugasmu merekomendasikan 4 film yang paling cocok dengan permintaan mood/cerita pengguna. "
        "Jawab HANYA dalam format JSON valid tanpa teks tambahan di luar JSON dengan struktur persis berikut:\n"
        '{"ringkasan_analisis": "1 kalimat singkat penjelasan pola selera", '
        '"recommendations": [{"title": "Judul Asli Film Bahasa Inggris (agar akurat di TMDB)", '
        '"year": 2014, "alasan": "Alasan singkat 1-2 kalimat dalam Bahasa Indonesia mengapa cocok dengan mood & histori pengguna"}]}'
    )

    if gunakan_histori:
        prompt_user = (
            f"Permintaan Mood/Cerita Pengguna Hari Ini:\n\"{mood_prompt.strip()}\"\n\n"
            f"Data Histori Pengguna (Watchlist, Film Sudah Ditonton, & Riwayat Filter Stack):\n"
            f"{ringkasan_histori}\n\n"
            "Instruksi Penting:\n"
            "1. Utamakan kecocokan dengan mood pengguna hari ini, lalu selaraskan dengan pola genre/tahun/rating dari histori di atas.\n"
            "2. JANGAN merekomendasikan judul film yang sudah ada di daftar Watchlist atau Sudah Ditonton pengguna.\n"
            "3. Gunakan judul internasional/Inggris resmi pada field 'title' agar mudah ditemukan di database TMDB."
        )
    else:
        prompt_user = (
            f"Permintaan Mood/Cerita Pengguna Hari Ini:\n\"{mood_prompt.strip()}\"\n\n"
            "Rekomendasikan 4 film terbaik sesuai mood di atas menggunakan judul internasional/Inggris resmi pada field 'title'."
        )

    try:
        daftar_saran, provider_aktif = _panggil_llm_json(
            prompt_sistem, prompt_user, openrouter_key, groq_key
        )
    except Exception as e:
        st.session_state["ai_error"] = f"Gagal memproses rekomendasi AI: {e}"
        return [], ""

    hasil_film_tmdb = []
    id_terpakai = set()

    for saran in daftar_saran[:5]:
        judul_cari = str(saran.get("title", "")).strip()
        if not judul_cari:
            continue

        kandidat_tmdb = ambil_katalog_tmdb(judul_cari, [], tmdb_key)
        if not kandidat_tmdb:
            continue

        # Pilih film TMDB yang paling mendekati tahun rekomendasi AI (jika ada) dan belum masuk watchlist
        tahun_target = saran.get("year")
        film_cocok = kandidat_tmdb[0]
        for k in kandidat_tmdb[:3]:
            if k["judul"].strip().lower() in judul_sudah_ada:
                continue
            if tahun_target and k.get("tahun") == tahun_target:
                film_cocok = k
                break
            film_cocok = k
            break

        if film_cocok["id"] in id_terpakai:
            continue

        id_terpakai.add(film_cocok["id"])
        film_lengkap = film_cocok.copy()
        film_lengkap["alasan_ai"] = saran.get(
            "alasan", "Direkomendasikan sesuai mood dan riwayat preferensi kamu."
        )
        hasil_film_tmdb.append(film_lengkap)

        if len(hasil_film_tmdb) >= 3:
            break

    info_konteks = (
        f"Dipersonalisasi via **{provider_aktif}** berdasarkan "
        f"**{len(watchlist) + len(watched_films)} film koleksi** & **{len(filter_stack)} riwayat filter Stack**."
        if gunakan_histori
        else f"Rekomendasi mood langsung via **{provider_aktif}**."
    )
    return hasil_film_tmdb, info_konteks