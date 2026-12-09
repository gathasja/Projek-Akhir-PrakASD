
from datetime import date, datetime
import streamlit as st

from utils.export_service import (
    buat_grafik_durasi_bulanan,
    buat_grafik_genre_pie,
    ekspor_ke_pdf,
)

from services.json_db import (
    get_user_watchlist,
    get_user_watched_films,
    update_watchlist_film,
    update_watched_film,
    move_to_watched,
    move_back_to_watchlist,
    remove_from_watchlist,
    remove_from_watched,
)


def _parse_tanggal_item(item: dict, fallback_bulan: str) -> date:
    raw_tgl = item.get("tanggal_tonton")

    if isinstance(raw_tgl, date) and not isinstance(raw_tgl, datetime):
        return raw_tgl

    if isinstance(raw_tgl, datetime):
        return raw_tgl.date()

    if isinstance(raw_tgl, str) and raw_tgl.strip():
        try:
            return datetime.strptime(
                raw_tgl.strip()[:10], "%Y-%m-%d"
            ).date()
        except ValueError:
            pass

    label_bulan = item.get("bulan_tonton") or fallback_bulan

    for fmt in ("%b %Y", "%B %Y"):
        try:
            return datetime.strptime(
                label_bulan.strip(), fmt
            ).date().replace(day=1)
        except ValueError:
            continue

    return date.today()


def render_tab_watchlist():
    """Menampilkan watchlist dan watched films dari database JSON."""

    user_id = st.session_state.get("user_id")

    if not user_id:
        st.warning("Silakan login terlebih dahulu.")
        return

    # Mengambil data berdasarkan akun yang sedang login
    wl = [
        item["film"]
        for item in get_user_watchlist(user_id)
    ]

    watched = [
        item["film"]
        for item in get_user_watched_films(user_id)
    ]

    # Sinkronisasi session dengan database
    st.session_state["watchlist"] = wl
    st.session_state["watched_films"] = watched

    if not wl and not watched:
        st.info(
            "Daftar Watchlist kamu masih kosong. "
            "Klik tombol **+ Watchlist** pada film di tab Homepage."
        )
        return

    semua_film = wl + watched
    total_films = len(semua_film)

    avg_rating = sum(
        f.get("rating_persen", 0) for f in semua_film
    ) / total_films

    avg_duration = int(
        sum(f.get("durasi", 0) for f in semua_film) / total_films
    )

    # METRIK
    m1, m2, m3 = st.columns(3, gap="medium")

    with m1:
        with st.container(border=True):
            st.metric(
                "Total tersimpan & ditonton",
                f"{total_films} Film(s)",
                delta=f"{len(watched)} Sudah Ditonton",
            )

    with m2:
        with st.container(border=True):
            st.metric(
                "Rata-rata Skor Rating",
                f"{avg_rating:.1f}%"
            )

    with m3:
        with st.container(border=True):
            st.metric(
                "Rata-rata Durasi Film",
                f"{avg_duration} menit"
            )

    st.write("")

    # GRAFIK
    v1, v2 = st.columns(2, gap="medium")

    with v1:
        with st.container(border=True):
            st.plotly_chart(
                buat_grafik_durasi_bulanan(semua_film),
                use_container_width=True
            )

    with v2:
        with st.container(border=True):
            fig_genre = buat_grafik_genre_pie(semua_film)

            if fig_genre:
                st.plotly_chart(
                    fig_genre,
                    use_container_width=True
                )
            else:
                st.caption("Data genre belum tersedia.")

    st.write("")

    bulan_default = datetime.now().strftime("%b %Y")

    # WATCHLIST
    with st.container(border=True):
        st.subheader(f"Watchlist Saya ({len(wl)})")

        if not wl:
            st.caption(
                "Semua film di watchlist sudah selesai ditonton!"
            )

        else:
            for idx, item in enumerate(wl):

                col_item, col_tgl, col_done, col_del = st.columns(
                    [3.4, 1.45, 1.3, 0.9]
                )

                with col_item:
                    st.markdown(
                        f"**{idx + 1}. {item['judul']}** | "
                        f"{item['genre']} | {item['durasi_str']} | "
                        f"**{item['rating_persen']}%**"
                    )

                with col_tgl:
                    tgl_saat_ini = _parse_tanggal_item(
                        item, bulan_default
                    )

                    tgl_pilih = st.date_input(
                        "Tanggal Tonton",
                        value=tgl_saat_ini,
                        min_value=date(1950, 1, 1),
                        max_value=date(2035, 12, 31),
                        key=f"tgl_wl_{user_id}_{item['id']}",
                        label_visibility="collapsed",
                    )

                    tgl_str_baru = tgl_pilih.strftime("%Y-%m-%d")
                    bulan_str_baru = tgl_pilih.strftime("%b %Y")

                    if (
                        item.get("tanggal_tonton") != tgl_str_baru
                        or item.get("bulan_tonton") != bulan_str_baru
                    ):
                        update_watchlist_film(
                            user_id,
                            item["id"],
                            {
                                "tanggal_tonton": tgl_str_baru,
                                "bulan_tonton": bulan_str_baru,
                            }
                        )
                        st.rerun()

                with col_done:
                    if st.button(
                        "✅ Sudah Ditonton",
                        key=f"done_wl_{user_id}_{item['id']}",
                        type="primary",
                        use_container_width=True,
                    ):
                        film_selesai = item.copy()

                        tgl_selesai = _parse_tanggal_item(
                            film_selesai, bulan_default
                        )

                        film_selesai["tanggal_tonton"] = (
                            tgl_selesai.strftime("%Y-%m-%d")
                        )

                        film_selesai["bulan_tonton"] = (
                            tgl_selesai.strftime("%b %Y")
                        )

                        update_watchlist_film(
                            user_id,
                            item["id"],
                            {
                                "tanggal_tonton": film_selesai["tanggal_tonton"],
                                "bulan_tonton": film_selesai["bulan_tonton"],
                            }
                        )

                        move_to_watched(user_id, item["id"])

                        st.toast(
                            f"'{item['judul']}' dipindahkan ke Film yang sudah ditonton!"
                        )
                        st.rerun()

                with col_del:
                    if st.button(
                        "Hapus",
                        key=f"del_wl_{user_id}_{item['id']}",
                        use_container_width=True,
                    ):
                        remove_from_watchlist(user_id, item["id"])
                        st.rerun()

    st.write("")

    # WATCHED FILMS
    with st.container(border=True):
        st.subheader(
            f"🎬 Film yang sudah ditonton ({len(watched)})"
        )

        if not watched:
            st.caption(
                "Belum ada film yang ditandai selesai ditonton. "
                "Klik tombol Sudah Ditonton pada daftar di atas."
            )

        else:
            for idx, item in enumerate(watched):

                col_item, col_tgl, col_undo, col_del = st.columns(
                    [3.5, 1.4, 1.25, 0.9]
                )

                with col_item:
                    st.markdown(
                        f"✔️ **{idx + 1}. {item['judul']}** | "
                        f"{item['genre']} | {item['durasi_str']} | "
                        f"**{item['rating_persen']}%**"
                    )

                with col_tgl:
                    tgl_tampil = (
                        item.get("tanggal_tonton")
                        or item.get("bulan_tonton", bulan_default)
                    )
                    st.caption(f"📅 {tgl_tampil}")

                with col_undo:
                    if st.button(
                        "↩️ Batal",
                        key=f"undo_watched_{user_id}_{item['id']}",
                        use_container_width=True,
                    ):
                        move_back_to_watchlist(
                            user_id, item["id"]
                        )

                        st.toast(
                            f"'{item['judul']}' dikembalikan ke My Watchlist."
                        )
                        st.rerun()

                with col_del:
                    if st.button(
                        "Delete",
                        key=f"del_watched_{user_id}_{item['id']}",
                        use_container_width=True,
                    ):
                        remove_from_watched(
                            user_id, item["id"]
                        )
                        st.rerun()

    st.write("")

    # EXPORT PDF
    col_pdf, _ = st.columns([1.6, 3.4])

    with col_pdf:
        pdf_bytes = ekspor_ke_pdf(wl, watched)

        nama_file_pdf = (
            f"CineMatch_Report_"
            f"{datetime.now().strftime('%Y%m%d_%H%M')}.pdf"
        )

        st.download_button(
            label="📄 Download Laporan PDF",
            data=pdf_bytes,
            file_name=nama_file_pdf,
            mime="application/pdf",
            type="primary",
            use_container_width=True,
        )
