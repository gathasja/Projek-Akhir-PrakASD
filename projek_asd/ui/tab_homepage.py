
from datetime import datetime
import streamlit as st

from services.ai_service import cari_rekomendasi_ai
from services.json_db import add_to_watchlist


def _tambah_ke_watchlist(film: dict):
    """Menyimpan film ke watchlist akun yang sedang login."""

    user_id = st.session_state.get("user_id")

    if not user_id:
        st.error("Silakan login terlebih dahulu.")
        return False

    item_wl = film.copy()
    item_wl.setdefault(
        "bulan_tonton",
        datetime.now().strftime("%b %Y")
    )

    berhasil = add_to_watchlist(user_id, item_wl)

    if berhasil:
        st.session_state.setdefault("watchlist", [])
        st.session_state["watchlist"].append(item_wl)

    return berhasil


def _render_grid_film(
    daftar_film: list,
    key_prefix: str,
    tampilkan_alasan_ai: bool = False
):
    """Merender daftar film dalam grid kartu 3 kolom."""

    cols = st.columns(3, gap="medium")
    watchlist = st.session_state.get("watchlist", [])

    for idx, film in enumerate(daftar_film):
        with cols[idx % 3]:
            with st.container(border=True):

                gambar_tampil = (
                    film.get("backdrop_url")
                    or film.get("poster_url")
                )

                if gambar_tampil:
                    st.image(
                        gambar_tampil,
                        use_container_width=True
                    )

                st.markdown(
                    f"**{film['judul']} ({film['tahun']})**"
                )

                st.caption(
                    f"{film['genre']} | {film['durasi_str']} | "
                    f"{film['rating_persen']}%"
                )

                if tampilkan_alasan_ai and film.get("alasan_ai"):
                    st.info(f"💡 {film['alasan_ai']}")

                sudah_ada = any(
                    str(w["id"]) == str(film["id"])
                    for w in watchlist
                )

                c_wl, c_rev, c_det = st.columns(
                    [1.25, 1, 0.95]
                )

                with c_wl:
                    if st.button(
                        "✔️ Saved" if sudah_ada else "+ Watchlist",
                        key=f"{key_prefix}_wl_{film['id']}",
                        disabled=sudah_ada,
                        use_container_width=True,
                    ):
                        berhasil = _tambah_ke_watchlist(film)

                        if berhasil:
                            st.toast(
                                f"'{film['judul']}' masuk ke Watchlist!"
                            )
                        else:
                            st.warning(
                                "Film sudah ada di Watchlist."
                            )

                        st.rerun()

                with c_rev:
                    if st.button(
                        "Review",
                        key=f"{key_prefix}_rev_{film['id']}",
                        use_container_width=True,
                    ):
                        st.session_state.selected_movie = film
                        st.session_state["_pending_tab"] = "Reviews"
                        st.rerun()

                with c_det:
                    if st.button(
                        "Detail",
                        key=f"{key_prefix}_det_{film['id']}",
                        use_container_width=True,
                    ):
                        st.session_state.homepage_detail_movie = film
                        st.rerun()


def _render_detail_film_modal_view(film: dict):
    """Menampilkan detail film beserta tombol Watchlist dan Review."""

    if st.button(
        "← Kembali ke Katalog Film",
        key="btn_back_catalogue"
    ):
        st.session_state.homepage_detail_movie = None
        st.rerun()

    st.write("")

    col_poster, col_detail = st.columns(
        [1.05, 1.8],
        gap="large"
    )

    with col_poster:
        if film.get("poster_url"):
            st.image(
                film["poster_url"],
                use_container_width=True
            )
        else:
            st.info("Poster tidak tersedia")

    with col_detail:
        with st.container(border=True):

            st.markdown(
                f"## {film['judul']} ({film['tahun']})"
            )

            st.caption(
                f"{film['genre']} | {film['durasi_str']} | "
                f"{film['rating_persen']}%"
            )

            st.markdown(
                f"**Sutradara:** {film.get('sutradara', '-')}"
            )

            st.markdown("### Synopsis")
            st.write(film["sinopsis"])

            st.write("")

            b1, b2 = st.columns(2)

            watchlist = st.session_state.get("watchlist", [])

            sudah_ada = any(
                str(w["id"]) == str(film["id"])
                for w in watchlist
            )

            with b1:
                if st.button(
                    "✔️ In Watchlist" if sudah_ada else "+ Watchlist",
                    key=f"detail_wl_{film['id']}",
                    disabled=sudah_ada,
                    type="primary",
                    use_container_width=True,
                ):
                    berhasil = _tambah_ke_watchlist(film)

                    if berhasil:
                        st.toast(
                            f"'{film['judul']}' ditambahkan ke Watchlist!"
                        )
                    else:
                        st.warning(
                            "Film sudah ada di Watchlist."
                        )

                    st.rerun()

            with b2:
                if st.button(
                    "Review",
                    key=f"detail_rev_{film['id']}",
                    use_container_width=True,
                ):
                    st.session_state.selected_movie = film
                    st.session_state.homepage_detail_movie = None
                    st.session_state["_pending_tab"] = "Reviews"
                    st.rerun()


def render_tab_homepage(katalog_final: list):
    """
    Merender Homepage CineMatch:
    - Sapaan pengguna dan Logout
    - AI Mood & Story Matcher
    - Katalog film TMDB
    - Watchlist yang tersimpan di JSON
    """

    st.session_state.setdefault("hasil_ai_films", [])
    st.session_state.setdefault("info_konteks_ai", "")

    if st.session_state.get("homepage_detail_movie"):
        _render_detail_film_modal_view(
            st.session_state["homepage_detail_movie"]
        )
        return

    # SAPAAN DAN LOGOUT
    col_greet, col_logout = st.columns([5, 1])

    with col_greet:
        st.subheader(
            f"Selamat datang, "
            f"{st.session_state.get('username', 'User')}!"
        )
        st.caption(
            "Anda telah berhasil masuk ke aplikasi CineMatch."
        )

    with col_logout:
        st.write("")

        if st.button(
            "Logout",
            key="btn_logout_homepage",
            use_container_width=True
        ):
            st.session_state["user_id"] = None
            st.session_state["username"] = ""
            st.session_state["logged_in"] = False

            st.session_state["watchlist"] = []
            st.session_state["watched_films"] = []
            st.session_state["user_reviews"] = {}

            st.session_state["homepage_detail_movie"] = None
            st.session_state["selected_movie"] = None

            st.session_state["hasil_ai_films"] = []
            st.session_state["info_konteks_ai"] = ""

            st.session_state["active_tab"] = "Homepage"

            st.rerun()

    st.divider()

    # AI MOOD & STORY MATCHER
    with st.container(border=True):

        st.markdown(
            "#### ✨ Cari Film Berdasarkan Moodmu Hari Ini disini"
        )

        col_in, col_go = st.columns([5, 1])

        with col_in:
            mood_teks = st.text_input(
                "Ceritakan tema film yang kamu inginkan:",
                placeholder=(
                    "Contoh: Lagi pengen film bertema kerajaan "
                    "yang epik dan penuh intrik..."
                ),
                label_visibility="collapsed",
                key="input_mood_ai",
            )

        with col_go:
            klik_go = st.button(
                "GO",
                type="primary",
                use_container_width=True
            )

        col_opt, col_clear = st.columns([4, 1])

        with col_opt:
            pakai_histori = st.checkbox(
                "Sesuaikan rekomendasi dengan histori Watchlist "
                "& riwayat Filter Stack",
                value=True,
                key="chk_ai_histori",
            )

        with col_clear:
            if st.session_state["hasil_ai_films"]:
                if st.button(
                    "Reset AI",
                    key="btn_reset_ai",
                    use_container_width=True
                ):
                    st.session_state["hasil_ai_films"] = []
                    st.session_state["info_konteks_ai"] = ""
                    st.rerun()

        if klik_go:
            if not mood_teks.strip():
                st.warning(
                    "Tuliskan mood atau cerita film yang kamu inginkan terlebih dahulu."
                )
            else:
                with st.spinner(
                    "AI sedang menganalisis mood, histori Watchlist, "
                    "& riwayat Filter Stack..."
                ):
                    films_ai, info_ctx = cari_rekomendasi_ai(
                        mood_prompt=mood_teks,
                        tmdb_key=st.secrets.get("TMDB_API_KEY", ""),
                        openrouter_key=st.secrets.get("OPENROUTER_API_KEY", ""),
                        groq_key=st.secrets.get("GROQ_API_KEY", ""),
                        gunakan_histori=pakai_histori,
                    )

                    st.session_state["hasil_ai_films"] = films_ai
                    st.session_state["info_konteks_ai"] = info_ctx

        if st.session_state.get("ai_error"):
            st.error(st.session_state["ai_error"])

        if st.session_state["hasil_ai_films"]:
            st.divider()

            st.markdown("##### 🎯 Rekomendasi Spesial AI Untukmu")

            if st.session_state.get("info_konteks_ai"):
                st.caption(
                    st.session_state["info_konteks_ai"]
                )

            _render_grid_film(
                st.session_state["hasil_ai_films"],
                key_prefix="ai_rec",
                tampilkan_alasan_ai=True,
            )

    st.write("")

    # KATALOG FILM
    st.subheader("Beranda CineMatch")

    if st.session_state.get("tmdb_error"):
        st.error(
            f"⚠️ {st.session_state['tmdb_error']}"
        )
        return

    if not katalog_final:
        st.warning(
            "Tidak ada film yang cocok dengan kriteria filter saat ini. "
            "Coba longgarkan filter di sidebar."
        )
        return

    _render_grid_film(
        katalog_final,
        key_prefix="home"
    )
