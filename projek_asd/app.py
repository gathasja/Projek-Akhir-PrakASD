import streamlit as st
from services.tmdb_service import GENRE_MAP, ambil_katalog_tmdb
from utils.dsa_helpers import (
    FilterHistoryStack,
    filter_katalog_searching,
    urutkan_katalog_selection_sort,
)
from ui.tab_homepage import render_tab_homepage
from ui.tab_watchlist import render_tab_watchlist
from ui.tab_review import render_tab_review
from ui.tab_profile import render_tab_profile
from services.json_db import (
    register_user,
    authenticate_user,
    get_user_watchlist,
    get_user_watched_films,
)


# 1. Bagian Konfigurasi halaman 

st.set_page_config(
    page_title="CineMatch — Connecting you to the right story",
    page_icon="🎬",
    layout="wide",
)

st.markdown(
    """
    <style>
    [data-testid="stSidebar"] { background-color: #DCE1FA; }
    .main-title { text-align: center; font-size: 2.5rem; font-weight: 800; color: #4A558F; margin-bottom: 0; }
    .main-tagline { text-align: center; font-size: 1rem; color: #64748B; margin-top: 0; margin-bottom: 1.2rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

TMDB_KEY = st.secrets.get("TMDB_API_KEY", "")

# 2. bagian buat akun & struktur data


st.session_state.setdefault("user_id", None)
st.session_state.setdefault("username", "")
st.session_state.setdefault("logged_in", False)

st.session_state.setdefault("active_tab", "Homepage")
st.session_state.setdefault("nav_tabs_cinematch", st.session_state["active_tab"])
st.session_state.setdefault("_pending_tab", None)

st.session_state.setdefault("api_cache", {})
st.session_state.setdefault("detail_cache", {})
st.session_state.setdefault("filter_stack_data", [])
st.session_state.setdefault("watchlist", [])
st.session_state.setdefault("watched_films", [])
st.session_state.setdefault("selected_movie", None)
st.session_state.setdefault("homepage_detail_movie", None)
st.session_state.setdefault("user_reviews", {})

# Default nilai filter
st.session_state.setdefault("f_title", "")
st.session_state.setdefault("f_genre", [])
st.session_state.setdefault("f_duration", (30, 240))
st.session_state.setdefault("f_rating", 50)
st.session_state.setdefault("f_year", (1995, 2026))
st.session_state.setdefault("f_sort", "Rating (Descending)")

history_stack = FilterHistoryStack(st.session_state.filter_stack_data)

st.markdown('<div class="main-title">CineMatch</div>', unsafe_allow_html=True)
st.markdown('<div class="main-tagline">"Connecting you to the right story."</div>', unsafe_allow_html=True)

# 3. bagian halaman login & buat akun baru

if not st.session_state["logged_in"]:
    _, col_login, _ = st.columns([1, 1.4, 1])

    with col_login:
        with st.container(border=True):
            tab_masuk, tab_daftar = st.tabs(
                ["🔑 Login", "📝 Daftar Akun Baru"]
            )

            # ==========================
            # LOGIN
            # ==========================

            with tab_masuk:
                st.caption("Masukkan kredensial Anda untuk masuk.")

                with st.form("form_login_cinematch"):
                    username_input = st.text_input("Username")
                    password_input = st.text_input(
                        "Password",
                        type="password"
                    )

                    submit_login = st.form_submit_button(
                        "Login",
                        type="primary",
                        use_container_width=True
                    )

                if submit_login:
                    user = authenticate_user(
                        username_input,
                        password_input
                    )

                    if user:
                        st.session_state["user_id"] = user["id"]
                        st.session_state["username"] = user["username"]
                        st.session_state["logged_in"] = True

                        # Memuat Watchlist milik pengguna
                        st.session_state["watchlist"] = [
                            item["film"]
                            for item in get_user_watchlist(user["id"])
                        ]

                        # Memuat Watched Films milik pengguna
                        st.session_state["watched_films"] = [
                            item["film"]
                            for item in get_user_watched_films(user["id"])
                        ]

                        st.session_state["active_tab"] = "Homepage"
                        st.session_state["nav_tabs_cinematch"] = "Homepage"
                        st.session_state["_pending_tab"] = None

                        st.rerun()

                    else:
                        st.error(
                            "Login gagal. Username atau password salah."
                        )

            # ==========================
            # REGISTER
            # ==========================

            with tab_daftar:
                st.caption(
                    "Buat profil akun baru untuk masuk ke CineMatch."
                )

                with st.form("form_register_cinematch"):
                    reg_user = st.text_input("Username Baru")

                    reg_pass = st.text_input(
                        "Password Baru",
                        type="password"
                    )

                    reg_confirm = st.text_input(
                        "Konfirmasi Password",
                        type="password"
                    )

                    submit_register = st.form_submit_button(
                        "Buat Akun",
                        type="primary",
                        use_container_width=True
                    )

                if submit_register:
                    u_clean = reg_user.strip()
                    p_clean = reg_pass

                    if not u_clean or not p_clean:
                        st.error(
                            "Username dan password tidak boleh kosong!"
                        )

                    elif p_clean != reg_confirm:
                        st.error(
                            "Konfirmasi password tidak cocok!"
                        )

                    else:
                        berhasil, pesan = register_user(
                            u_clean,
                            p_clean
                        )

                        if berhasil:
                            st.success(
                                f"Akun '{u_clean}' berhasil dibuat! "
                                "Silakan masuk melalui tab Login."
                            )
                        else:
                            st.error(pesan)

    st.stop()


# 4. bagian sidebar (filter2) & API TMDB

with st.sidebar:
    st.markdown(f"👤 Masuk sebagai **{st.session_state['username']}**")
    st.divider()
    st.markdown("### 🎬 Filter & Pencarian")

    title_input = st.text_input(
        "Judul",
        key="f_title",
        placeholder="Cari judul film...",
    )

    genre_input = st.multiselect(
        "Genre",
        options=list(GENRE_MAP.keys()),
        key="f_genre",
        placeholder="Pilih genre...",
    )

    duration_input = st.slider(
        "Durasi Film (menit)",
        min_value=30,
        max_value=240,
        key="f_duration",
        step=5,
    )

    rating_input = st.slider(
        "Minimal Rating (%)",
        min_value=0,
        max_value=100,
        key="f_rating",
        step=5,
    )

    year_input = st.slider(
        "Tahun Rilis",
        min_value=1980,
        max_value=2026,
        key="f_year",
    )

    sort_input = st.selectbox(
        "Urutan",
        options=[
            "Rating (Descending)",
            "Rating (Ascending)",
            "Release Year (Newest)",
            "Release Year (Oldest)",
            "Duration (Shortest)",
            "Duration (Longest)",
            "Title (A-Z)",
        ],
        key="f_sort",
    )

    # Pengambilan data TMDB -> Algoritma Linear Searching -> Algoritma Selection Sort-
    katalog_mentah = ambil_katalog_tmdb(title_input, genre_input, TMDB_KEY)
    katalog_terfilter = filter_katalog_searching(
        katalog_mentah,
        genres=genre_input,
        durasi_range=duration_input,
        rating_min_persen=rating_input,
        tahun_range=year_input,
    )
    katalog_final = urutkan_katalog_selection_sort(katalog_terfilter, sort_input)

    if st.session_state.get("tmdb_error"):
        st.error(st.session_state["tmdb_error"])

    st.caption(f"Menampilkan {len(katalog_final)} dari {len(katalog_mentah)} film.")

    # Tombol Simpan (Push ke Stack) & Batalkan (Pop dari Stack)
    col_save, col_undo = st.columns(2)
    with col_save:
        if st.button("Simpan", use_container_width=True):
            history_stack.push({
                "title": title_input,
                "genre": list(genre_input),
                "duration": duration_input,
                "rating": rating_input,
                "year": year_input,
                "sort": sort_input,
            })
            st.toast(f"Filter disimpan ke Stack! (Total riwayat: {history_stack.size()})")

    with col_undo:
        if st.button("Batalkan", use_container_width=True, disabled=history_stack.is_empty()):
            prev = history_stack.pop()
            if prev:
                st.session_state["f_title"] = prev["title"]
                st.session_state["f_genre"] = prev["genre"]
                st.session_state["f_duration"] = prev["duration"]
                st.session_state["f_rating"] = prev["rating"]
                st.session_state["f_year"] = prev["year"]
                st.session_state["f_sort"] = prev["sort"]
                st.toast("Parameter filter dikembalikan dari riwayat Stack!")
                st.rerun()

    if st.button("🔄 Muat Ulang Data API", use_container_width=True):
        st.session_state.api_cache.clear()
        st.session_state.detail_cache.clear()
        st.rerun()


# 5. bagian navigasi tab & render halaman

if st.session_state.get("_pending_tab"):
    st.session_state["active_tab"] = st.session_state["_pending_tab"]
    st.session_state["nav_tabs_cinematch"] = st.session_state["_pending_tab"]
    st.session_state["_pending_tab"] = None

daftar_tab = ["Homepage", "Watchlist", "Reviews", "Profile"]
tab_terpilih = st.segmented_control(
    "Navigasi",
    options=daftar_tab,
    key="nav_tabs_cinematch",
    label_visibility="collapsed",
)

if tab_terpilih and tab_terpilih != st.session_state["active_tab"]:
    st.session_state["active_tab"] = tab_terpilih
    st.rerun()

st.divider()

if st.session_state["active_tab"] == "Homepage":
    render_tab_homepage(katalog_final)
elif st.session_state["active_tab"] == "Watchlist":
    render_tab_watchlist()
elif st.session_state["active_tab"] == "Reviews":
    render_tab_review(katalog_final)
elif st.session_state["active_tab"] == "Profile":
    render_tab_profile()