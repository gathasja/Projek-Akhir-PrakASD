import streamlit as st


def render_tab_profile():
    """Merender halaman Profile untuk melihat dan memperbarui username serta password."""
    st.title("Halaman Profile")
    current_user = st.session_state.get("username", "admin")
    users_db = st.session_state.setdefault("users_db", {"admin": "password"})

    st.info(f"Username aktif saat ini: **{current_user}**")

    st.subheader("Form Ubah Username & Password")
    new_username = st.text_input("Username Baru", value=current_user)
    new_password = st.text_input(
        "Password Baru",
        value="",
        type="password",
        placeholder="Kosongkan jika tidak ingin mengubah password",
    )

    if st.button("Ubah", key="btn_ubah_profile", type="primary"):
        u_clean = new_username.strip()
        p_clean = new_password.strip()

        if not u_clean:
            st.error("Username tidak boleh kosong!")
        elif u_clean != current_user and u_clean in users_db:
            st.error(f"Username '{u_clean}' sudah dipakai akun lain!")
        else:
            password_lama = users_db.pop(current_user, st.session_state.get("password", "password"))
            password_final = p_clean if p_clean else password_lama

            users_db[u_clean] = password_final
            st.session_state["username"] = u_clean
            st.session_state["password"] = password_final
            st.success("Profile berhasil diperbarui!")
            st.rerun()

    st.divider()
    st.caption(f"Total akun terdaftar saat ini: {len(users_db)} akun ({', '.join(users_db.keys())})")

    if st.button("Logout", key="btn_logout_profile"):
        st.session_state["logged_in"] = False
        st.session_state["active_tab"] = "Homepage"
        st.session_state["homepage_detail_movie"] = None
        st.rerun()