import streamlit as st

from services.json_db import update_profile, load_data


def render_tab_profile():
    """Merender halaman Profile untuk melihat dan memperbarui akun."""

    st.title("Halaman Profile")

    user_id = st.session_state.get("user_id")
    current_user = st.session_state.get("username", "")

    if not user_id:
        st.warning("Silakan login terlebih dahulu.")
        return

    st.info(f"Username aktif saat ini: **{current_user}**")

    st.subheader("Form Ubah Username & Password")

    new_username = st.text_input(
        "Username Baru",
        value=current_user,
        key="profile_username"
    )

    new_password = st.text_input(
        "Password Baru",
        value="",
        type="password",
        placeholder="Kosongkan jika tidak ingin mengubah password",
        key="profile_password"
    )

    if st.button("Ubah", key="btn_ubah_profile", type="primary"):

        u_clean = new_username.strip()
        p_clean = new_password.strip()

        if not u_clean:
            st.error("Username tidak boleh kosong!")

        else:
            berhasil, pesan = update_profile(
                user_id,
                u_clean,
                p_clean if p_clean else None
            )

            if berhasil:
                st.session_state["username"] = u_clean
                st.success(pesan)
                st.rerun()
            else:
                st.error(pesan)

    st.divider()

    # Menampilkan jumlah akun yang terdaftar
    data = load_data()
    daftar_username = [
        user["username"] for user in data["users"]
    ]

    st.caption(
        f"Total akun terdaftar saat ini: "
        f"{len(daftar_username)} akun"
    )

    # Logout
    st.divider()

    if st.button("Logout", key="btn_logout_profile"):

        st.session_state["user_id"] = None
        st.session_state["username"] = ""
        st.session_state["logged_in"] = False

        # Membersihkan data akun dari session
        st.session_state["watchlist"] = []
        st.session_state["watched_films"] = []
        st.session_state["user_reviews"] = {}

        st.session_state["homepage_detail_movie"] = None
        st.session_state["selected_movie"] = None

        st.session_state["active_tab"] = "Homepage"

        st.rerun()
