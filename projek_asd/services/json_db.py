import json
import hashlib
import hmac
import os
import uuid
from pathlib import Path

# Lokasi database.json di folder utama projek_asd
DATABASE_FILE = Path(__file__).resolve().parent.parent / "database.json"


def load_data():
    """Membaca seluruh data dari database.json."""
    if not DATABASE_FILE.exists():
        data = {
            "users": [],
            "reviews": [],
            "watchlist": [],
            "watched_films": []
        }
        save_data(data)
        return data

    with open(DATABASE_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def save_data(data):
    """Menyimpan seluruh data ke database.json."""
    with open(DATABASE_FILE, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)


def hash_password(password, salt=None):
    """Mengubah password menjadi hash agar tidak disimpan sebagai teks biasa."""
    if salt is None:
        salt = os.urandom(16).hex()

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        100_000
    ).hex()

    return password_hash, salt


def register_user(username, password):
    """Mendaftarkan akun pengguna baru."""
    data = load_data()
    username = username.strip()

    if not username or not password:
        return False, "Username dan password tidak boleh kosong."

    if any(user["username"].lower() == username.lower()
           for user in data["users"]):
        return False, "Username sudah terdaftar."

    password_hash, salt = hash_password(password)

    user = {
        "id": str(uuid.uuid4()),
        "username": username,
        "password_hash": password_hash,
        "salt": salt
    }

    data["users"].append(user)
    save_data(data)

    return True, "Akun berhasil dibuat."


def authenticate_user(username, password):
    """Memeriksa username dan password saat login."""
    data = load_data()

    for user in data["users"]:
        if user["username"].lower() == username.strip().lower():
            password_hash, _ = hash_password(password, user["salt"])

            if hmac.compare_digest(password_hash, user["password_hash"]):
                return user

            return None

    return None


def update_profile(user_id, new_username, new_password=None):
    """Memperbarui username dan/atau password pengguna."""
    data = load_data()
    new_username = new_username.strip()

    if not new_username:
        return False, "Username tidak boleh kosong."

    for user in data["users"]:
        if (user["id"] != user_id and
                user["username"].lower() == new_username.lower()):
            return False, "Username sudah digunakan akun lain."

    for user in data["users"]:
        if user["id"] == user_id:
            user["username"] = new_username

            if new_password:
                password_hash, salt = hash_password(new_password)
                user["password_hash"] = password_hash
                user["salt"] = salt

            save_data(data)
            return True, "Profile berhasil diperbarui."

    return False, "Akun tidak ditemukan."


def get_user_watchlist(user_id):
    data = load_data()
    return [
        item for item in data["watchlist"]
        if item["user_id"] == user_id
    ]


def get_user_watched_films(user_id):
    data = load_data()
    return [
        item for item in data["watched_films"]
        if item["user_id"] == user_id
    ]


from datetime import datetime


def add_review(user_id, movie_id, nama_film, rating, review, is_anonymous=False):
    """Menyimpan review film ke database JSON."""
    data = load_data()

    review_baru = {
        "id": str(uuid.uuid4()),
        "user_id": user_id,
        "movie_id": movie_id,
        "nama_film": nama_film,
        "rating": rating,
        "review": review.strip(),
        "is_anonymous": is_anonymous,
        "created_at": datetime.now().isoformat(timespec="seconds")
    }

    data["reviews"].append(review_baru)
    save_data(data)

    return True


def get_movie_reviews(movie_id):
    """Mengambil seluruh review berdasarkan ID film."""
    data = load_data()
    daftar_review = []

    for review in data["reviews"]:
        if str(review["movie_id"]) == str(movie_id):

            # Cari username pemilik review
            user = next(
                (
                    u for u in data["users"]
                    if u["id"] == review["user_id"]
                ),
                None
            )

            # Sembunyikan identitas jika anonymous
            nama = "Anonymous"

            if not review["is_anonymous"] and user:
                nama = user["username"]

            daftar_review.append({
                **review,
                "nama": nama
            })

    return daftar_review


def add_to_watchlist(user_id, film):
    """Menambahkan film ke watchlist pengguna."""
    data = load_data()

    sudah_ada = any(
        item["user_id"] == user_id
        and str(item["film"]["id"]) == str(film["id"])
        for item in data["watchlist"]
    )

    if sudah_ada:
        return False

    data["watchlist"].append({
        "user_id": user_id,
        "film": film.copy()
    })

    save_data(data)
    return True


def remove_from_watchlist(user_id, movie_id):
    """Menghapus film dari watchlist pengguna."""
    data = load_data()

    data["watchlist"] = [
        item for item in data["watchlist"]
        if not (
            item["user_id"] == user_id
            and str(item["film"]["id"]) == str(movie_id)
        )
    ]

    save_data(data)


def update_watchlist_film(user_id, movie_id, updates):
    """Memperbarui data film di watchlist."""
    data = load_data()

    for item in data["watchlist"]:
        if (
            item["user_id"] == user_id
            and str(item["film"]["id"]) == str(movie_id)
        ):
            item["film"].update(updates)

    save_data(data)


def move_to_watched(user_id, movie_id):
    """Memindahkan film dari watchlist ke watched films."""
    data = load_data()

    film_ditemukan = None

    for item in data["watchlist"]:
        if (
            item["user_id"] == user_id
            and str(item["film"]["id"]) == str(movie_id)
        ):
            film_ditemukan = item["film"].copy()
            break

    if film_ditemukan is None:
        return False

    sudah_ada = any(
        item["user_id"] == user_id
        and str(item["film"]["id"]) == str(movie_id)
        for item in data["watched_films"]
    )

    if sudah_ada:
        return False

    data["watchlist"] = [
        item for item in data["watchlist"]
        if not (
            item["user_id"] == user_id
            and str(item["film"]["id"]) == str(movie_id)
        )
    ]

    data["watched_films"].append({
        "user_id": user_id,
        "film": film_ditemukan
    })

    save_data(data)
    return True


def move_back_to_watchlist(user_id, movie_id):
    """Mengembalikan film dari watched ke watchlist."""
    data = load_data()

    film_ditemukan = None

    for item in data["watched_films"]:
        if (
            item["user_id"] == user_id
            and str(item["film"]["id"]) == str(movie_id)
        ):
            film_ditemukan = item["film"].copy()
            break

    if film_ditemukan is None:
        return False

    sudah_ada = any(
        item["user_id"] == user_id
        and str(item["film"]["id"]) == str(movie_id)
        for item in data["watchlist"]
    )

    if sudah_ada:
        return False

    data["watched_films"] = [
        item for item in data["watched_films"]
        if not (
            item["user_id"] == user_id
            and str(item["film"]["id"]) == str(movie_id)
        )
    ]

    data["watchlist"].append({
        "user_id": user_id,
        "film": film_ditemukan
    })

    save_data(data)
    return True


def remove_from_watched(user_id, movie_id):
    """Menghapus film dari daftar watched."""
    data = load_data()

    data["watched_films"] = [
        item for item in data["watched_films"]
        if not (
            item["user_id"] == user_id
            and str(item["film"]["id"]) == str(movie_id)
        )
    ]

    save_data(data)


def update_watched_film(user_id, movie_id, updates):
    """Memperbarui data film yang sudah ditonton."""
    data = load_data()

    for item in data["watched_films"]:
        if (
            item["user_id"] == user_id
            and str(item["film"]["id"]) == str(movie_id)
        ):
            item["film"].update(updates)

    save_data(data)
