import streamlit as st

from services.json_db import add_review, get_movie_reviews


def render_tab_review(katalog_final: list):
    """
    Review film yang tersimpan di database JSON.
    Mendukung review menggunakan username atau Anonymous.
    """

    semua_film = {
        str(f["id"]): f
        for f in (
            katalog_final
            + st.session_state.get("watchlist", [])
            + st.session_state.get("hasil_ai_films", [])
        )
    }

    if st.session_state.get("selected_movie"):
        sel = st.session_state["selected_movie"]
        semua_film[str(sel["id"])] = sel

    if not semua_film:
        st.info(
            "Belum ada film yang dimuat. Cari atau atur filter "
            "film di sidebar terlebih dahulu."
        )
        return

    if not st.session_state.get("user_id"):
        st.warning("Silakan login terlebih dahulu untuk menulis review.")
        return

    daftar_id = list(semua_film.keys())

    default_idx = 0
    if st.session_state.get("selected_movie"):
        selected_id = str(st.session_state["selected_movie"]["id"])

        if selected_id in daftar_id:
            default_idx = daftar_id.index(selected_id)

    id_aktif = st.selectbox(
        "Pilih Film untuk Diulas:",
        daftar_id,
        index=default_idx,
        format_func=lambda mid: semua_film[mid]["judul"]
    )

    film_aktif = semua_film[id_aktif]

    st.write("")

    col_kiri, col_kanan = st.columns(
        [1.05, 1.85],
        gap="large"
    )

    with col_kiri:
        if film_aktif.get("poster_url"):
            st.image(
                film_aktif["poster_url"],
                use_container_width=True
            )
        else:
            st.info("Poster tidak tersedia")

        st.markdown(
            f"### {film_aktif['judul']} ({film_aktif['tahun']})"
        )

        st.caption(
            f"{film_aktif['genre']} | "
            f"{film_aktif['durasi_str']} | "
            f"{film_aktif['rating_persen']}%"
        )

        st.write(film_aktif["sinopsis"])

    with col_kanan:
        with st.container(border=True):
            st.markdown("#### ✍️ Tulis Review Film")

            with st.form(key=f"form_review_{id_aktif}"):

                st.caption(
                    f"Reviewer: {st.session_state['username']}"
                )

                anonymous = st.checkbox(
                    "Kirim sebagai Anonymous"
                )

                rating_reviewer = st.slider(
                    "Rating (0-100)",
                    min_value=0,
                    max_value=100,
                    value=80
                )

                teks_review = st.text_area(
                    "Ulasan",
                    placeholder="Tulis ulasan mengenai film ini..."
                )

                kirim_review = st.form_submit_button(
                    "Kirim",
                    type="primary"
                )

                if kirim_review:
                    if not teks_review.strip():
                        st.warning(
                            "Kolom Review tidak boleh kosong."
                        )
                    else:
                        add_review(
                            user_id=st.session_state["user_id"],
                            movie_id=film_aktif["id"],
                            nama_film=film_aktif["judul"],
                            rating=rating_reviewer,
                            review=teks_review,
                            is_anonymous=anonymous
                        )

                        st.success("Review berhasil dikirim!")
                        st.rerun()

        st.write("")

        # Menampilkan review dari database JSON
        with st.container(border=True):
            st.markdown("#### 💬 Ulasan Lainnya")

            daftar_review = get_movie_reviews(
                film_aktif["id"]
            )

            if not daftar_review:
                st.caption(
                    "Belum ada ulasan untuk film ini. "
                    "Jadilah yang pertama menulis ulasan!"
                )
            else:
                for rev in reversed(daftar_review):
                    st.markdown(
                        f"**{rev['nama']} - {rev['rating']}%**"
                    )

                    st.write(rev["review"])

                    st.divider()
