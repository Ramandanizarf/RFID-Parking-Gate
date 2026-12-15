
from flask import (
    Flask, request, jsonify, render_template,
    redirect, url_for, session, flash
)
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import datetime
import sqlite3
import os
import secrets

app = Flask(__name__)

app.secret_key = os.environ.get(
    "SECRET_KEY",
    "ganti-dengan-secret-key-yang-panjang"
)

DB_NAME = "emoney.db"

# Akun admin awal untuk praktikum
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"


# =========================
# KONEKSI DATABASE
# =========================

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


# =========================
# INISIALISASI DATABASE
# =========================

def init_db():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS kartu (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            uid TEXT UNIQUE NOT NULL,
            nama TEXT NOT NULL,
            saldo INTEGER NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'aktif'
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transaksi (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            uid TEXT NOT NULL,
            jenis TEXT NOT NULL,
            nominal INTEGER NOT NULL,
            waktu TEXT NOT NULL,
            keterangan TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS parkir (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            uid TEXT NOT NULL,
            waktu_masuk TEXT NOT NULL,
            waktu_keluar TEXT,
            tarif INTEGER DEFAULT 0,
            status TEXT DEFAULT 'masuk'
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS log_rfid (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            uid TEXT NOT NULL,
            waktu TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS admin (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS registrasi_pending (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            nama TEXT NOT NULL,
            saldo INTEGER NOT NULL DEFAULT 0,
            waktu TEXT NOT NULL
        )
    """)

    # Kolom tambahan untuk status popup registrasi
    kolom_pending = {
        row["name"]
        for row in cursor.execute("PRAGMA table_info(registrasi_pending)").fetchall()
    }
    if "status" not in kolom_pending:
        cursor.execute("ALTER TABLE registrasi_pending ADD COLUMN status TEXT NOT NULL DEFAULT 'waiting'")
    if "uid" not in kolom_pending:
        cursor.execute("ALTER TABLE registrasi_pending ADD COLUMN uid TEXT")

    # Membuat akun admin awal jika belum ada
    cursor.execute(
        "SELECT id FROM admin WHERE username = ?",
        (ADMIN_USERNAME,)
    )

    if cursor.fetchone() is None:
        password_hash = generate_password_hash(ADMIN_PASSWORD)

        cursor.execute("""
            INSERT INTO admin (username, password)
            VALUES (?, ?)
        """, (ADMIN_USERNAME, password_hash))

    conn.commit()
    conn.close()

    print("Database berhasil disiapkan!")


# =========================
# KEAMANAN LOGIN DAN FORM
# =========================

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "admin_id" not in session:
            return redirect(url_for("login"))

        return f(*args, **kwargs)

    return decorated_function


def valid_csrf():
    token = request.form.get("csrf_token", "")

    return (
        bool(session.get("csrf_token"))
        and secrets.compare_digest(
            token,
            session["csrf_token"]
        )
    )


@app.context_processor
def inject_csrf():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)

    return {
        "csrf_token": session["csrf_token"]
    }


# =========================
# HALAMAN LOGIN
# =========================

@app.route("/")
def home():
    if "admin_id" in session:
        return redirect(url_for("dashboard"))

    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():

    if "admin_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        if not valid_csrf():
            return "Permintaan tidak valid", 400

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        conn = get_db()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM admin WHERE username = ?",
            (username,)
        )

        admin = cursor.fetchone()
        conn.close()

        if admin and check_password_hash(
            admin["password"], password
        ):
            session.clear()
            session["admin_id"] = admin["id"]
            session["username"] = admin["username"]
            session["csrf_token"] = secrets.token_hex(32)

            return redirect(url_for("dashboard"))

        flash("Username atau password salah!", "error")

    return render_template("login.html")


# =========================
# LOGOUT
# =========================

@app.route("/logout", methods=["POST"])
@login_required
def logout():

    if not valid_csrf():
        return "Permintaan tidak valid", 400

    session.clear()

    return redirect(url_for("login"))


# =========================
# DASHBOARD ADMIN
# =========================


@app.route("/dashboard")
@login_required
def dashboard():

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) AS total FROM kartu")
    total_kartu = cursor.fetchone()["total"]

    cursor.execute("""
        SELECT COALESCE(SUM(saldo), 0) AS total
        FROM kartu
        WHERE status = 'aktif'
    """)
    total_saldo = cursor.fetchone()["total"]

    cursor.execute("""
        SELECT * FROM kartu
        ORDER BY id DESC
    """)
    daftar_kartu = cursor.fetchall()

    cursor.execute("""
        SELECT * FROM transaksi
        ORDER BY id DESC
        LIMIT 10
    """)
    daftar_transaksi = cursor.fetchall()

    cursor.execute("""
        SELECT * FROM parkir
        ORDER BY id DESC
        LIMIT 20
    """)
    daftar_parkir = cursor.fetchall()

    conn.close()

    return render_template(
        "dashboard.html",
        total_kartu=total_kartu,
        total_saldo=total_saldo,
        daftar_kartu=daftar_kartu,
        daftar_transaksi=daftar_transaksi,
        daftar_parkir=daftar_parkir,
        username=session.get("username")
    )


# =========================
# TOP-UP SALDO
# =========================

@app.route("/topup", methods=["POST"])
@login_required
def topup():

    if not valid_csrf():
        return "Permintaan tidak valid", 400

    uid = request.form.get("uid", "").strip().upper()
    nominal_input = request.form.get("nominal", "").strip()

    try:
        nominal = int(nominal_input)

        if nominal <= 0:
            raise ValueError

    except ValueError:
        flash("Nominal top-up harus lebih dari nol!", "error")
        return redirect(url_for("dashboard"))

    conn = get_db()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            SELECT * FROM kartu
            WHERE uid = ? AND status = 'aktif'
        """, (uid,))

        kartu = cursor.fetchone()

        if kartu is None:
            flash("Kartu tidak ditemukan atau tidak aktif!", "error")

        else:
            waktu = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            # Menambah saldo kartu
            cursor.execute("""
                UPDATE kartu
                SET saldo = saldo + ?
                WHERE uid = ? AND status = 'aktif'
            """, (nominal, uid))

            # Menyimpan riwayat top-up
            cursor.execute("""
                INSERT INTO transaksi
                (uid, jenis, nominal, waktu, keterangan)
                VALUES (?, ?, ?, ?, ?)
            """, (
                uid,
                "topup",
                nominal,
                waktu,
                "Top-up oleh admin"
            ))

            conn.commit()

            flash(
                f"Top-up berhasil! Saldo sekarang Rp{ kartu['saldo'] + nominal :,}",
                "success"
            )

    except Exception:
        conn.rollback()
        flash("Top-up gagal diproses!", "error")

    finally:
        conn.close()

    return redirect(url_for("dashboard"))


# =========================
# AKTIFKAN / NONAKTIFKAN KARTU
# =========================

@app.route("/kartu/<int:kartu_id>/status", methods=["POST"])
@login_required
def ubah_status_kartu(kartu_id):

    if not valid_csrf():
        flash("Permintaan tidak valid!", "error")
        return redirect(url_for("dashboard"))

    aksi = request.form.get("aksi", "").strip()

    if aksi not in ("aktifkan", "nonaktifkan"):
        flash("Aksi tidak valid!", "error")
        return redirect(url_for("dashboard"))

    conn = get_db()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "SELECT * FROM kartu WHERE id = ?",
            (kartu_id,)
        )
        kartu = cursor.fetchone()

        if kartu is None:
            flash("Data kartu tidak ditemukan!", "error")
            return redirect(url_for("dashboard"))

        if aksi == "nonaktifkan":

            # Periksa apakah kartu masih memiliki sesi parkir aktif
            cursor.execute("""
                SELECT id FROM parkir
                WHERE uid = ? AND status = 'masuk'
                LIMIT 1
            """, (kartu["uid"],))

            parkir_aktif = cursor.fetchone()

            if parkir_aktif is not None:
                flash(
                    "Kartu tidak dapat dinonaktifkan karena masih digunakan untuk parkir!",
                    "error"
                )
                return redirect(url_for("dashboard"))

            if kartu["status"] == "tidak_aktif":
                flash("Kartu sudah tidak aktif!", "error")
                return redirect(url_for("dashboard"))

            cursor.execute("""
                UPDATE kartu
                SET status = 'tidak_aktif'
                WHERE id = ?
            """, (kartu_id,))

            conn.commit()

            flash(
                f"Kartu {kartu['uid']} berhasil dinonaktifkan. Saldo dan riwayat tetap tersimpan.",
                "success"
            )

        else:
            if kartu["status"] == "aktif":
                flash("Kartu sudah aktif!", "error")
                return redirect(url_for("dashboard"))

            cursor.execute("""
                UPDATE kartu
                SET status = 'aktif'
                WHERE id = ?
            """, (kartu_id,))

            conn.commit()

            flash(
                f"Kartu {kartu['uid']} berhasil diaktifkan kembali!",
                "success"
            )

    except Exception as e:
        conn.rollback()
        print("Kesalahan perubahan status kartu:", e)
        flash("Gagal mengubah status kartu!", "error")

    finally:
        conn.close()

    return redirect(url_for("dashboard"))


@app.route("/start-registration", methods=["POST"])
@login_required
def start_registration():
    if not valid_csrf():
        return "Permintaan tidak valid", 400

    nama = request.form.get("nama", "").strip()
    saldo_input = request.form.get("saldo", "0").strip()

    if not nama:
        flash("Nama pemilik wajib diisi!", "error")
        return redirect(url_for("dashboard"))

    try:
        saldo = int(saldo_input)
        if saldo < 0:
            raise ValueError
    except ValueError:
        flash("Saldo harus berupa angka nonnegatif!", "error")
        return redirect(url_for("dashboard"))

    conn = get_db()
    try:
        waktu = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn.execute("""
            INSERT INTO registrasi_pending (id, nama, saldo, waktu, status, uid)
            VALUES (1, ?, ?, ?, 'waiting', NULL)
            ON CONFLICT(id) DO UPDATE SET
                nama = excluded.nama,
                saldo = excluded.saldo,
                waktu = excluded.waktu,
                status = 'waiting',
                uid = NULL
        """, (nama, saldo, waktu))
        conn.commit()
    except Exception as e:
        conn.rollback()
        print("Kesalahan registrasi:", e)
        flash("Gagal memulai registrasi kartu!", "error")
    finally:
        conn.close()

    return redirect(url_for("dashboard"))


@app.route("/registration-status")
@login_required
def registration_status():
    conn = get_db()
    try:
        pending = conn.execute(
            "SELECT nama, saldo, status, uid FROM registrasi_pending WHERE id = 1"
        ).fetchone()

        if pending is None:
            return jsonify({"active": False})

        return jsonify({
            "active": True,
            "nama": pending["nama"],
            "saldo": pending["saldo"],
            "status": pending["status"],
            "uid": pending["uid"]
        })
    finally:
        conn.close()


@app.route("/confirm-registration", methods=["POST"])
@login_required
def confirm_registration():
    if not valid_csrf():
        return jsonify({"success": False, "message": "Permintaan tidak valid."}), 400

    conn = get_db()
    try:
        cursor = conn.cursor()
        cursor.execute("BEGIN IMMEDIATE")
        pending = cursor.execute(
            "SELECT * FROM registrasi_pending WHERE id = 1"
        ).fetchone()

        if pending is None or pending["status"] != "detected" or not pending["uid"]:
            conn.rollback()
            return jsonify({
                "success": False,
                "message": "Belum ada kartu baru yang siap dikonfirmasi."
            }), 400

        uid = pending["uid"]
        waktu = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        cursor.execute("SELECT uid FROM kartu WHERE uid = ?", (uid,))
        if cursor.fetchone() is not None:
            cursor.execute("""
                UPDATE registrasi_pending
                SET status = 'already_registered'
                WHERE id = 1
            """)
            conn.commit()
            return jsonify({
                "success": False,
                "message": "Kartu ternyata sudah terdaftar.",
                "status": "already_registered",
                "uid": uid
            }), 409

        cursor.execute("""
            INSERT INTO kartu (uid, nama, saldo)
            VALUES (?, ?, ?)
        """, (uid, pending["nama"], pending["saldo"]))

        if pending["saldo"] > 0:
            cursor.execute("""
                INSERT INTO transaksi (uid, jenis, nominal, waktu, keterangan)
                VALUES (?, 'saldo_awal', ?, ?, 'Saldo awal saat registrasi')
            """, (uid, pending["saldo"], waktu))

        cursor.execute("DELETE FROM registrasi_pending WHERE id = 1")
        conn.commit()

        print("\\n=== REGISTRASI KARTU BERHASIL ===")
        print("UID:", uid, "| Nama:", pending["nama"], "| Saldo:", pending["saldo"])
        return jsonify({
            "success": True,
            "message": "Kartu berhasil didaftarkan.",
            "uid": uid,
            "nama": pending["nama"],
            "saldo": pending["saldo"]
        })
    except Exception as e:
        conn.rollback()
        print("Kesalahan konfirmasi registrasi:", e)
        return jsonify({"success": False, "message": "Registrasi gagal diproses."}), 500
    finally:
        conn.close()




@app.route("/retry-registration", methods=["POST"])
@login_required
def retry_registration():
    if not valid_csrf():
        return jsonify({"success": False, "message": "Permintaan tidak valid."}), 400

    conn = get_db()
    try:
        cursor = conn.execute("""
            UPDATE registrasi_pending
            SET status = 'waiting', uid = NULL
            WHERE id = 1 AND status = 'already_registered'
        """)
        conn.commit()

        if cursor.rowcount != 1:
            return jsonify({
                "success": False,
                "message": "Tidak ada kartu lama yang perlu dipindai ulang."
            }), 409

        return jsonify({
            "success": True,
            "message": "Siap memindai kartu baru. Silakan tempelkan kartu."
        })
    finally:
        conn.close()

@app.route("/cancel-registration", methods=["POST"])
@login_required
def cancel_registration():
    if not valid_csrf():
        return jsonify({"success": False, "message": "Permintaan tidak valid."}), 400

    conn = get_db()
    try:
        conn.execute("DELETE FROM registrasi_pending WHERE id = 1")
        conn.commit()
        return jsonify({"success": True, "message": "Registrasi dibatalkan."})
    finally:
        conn.close()


# =========================
# TRANSAKSI PARKIR RFID
# =========================

TARIF_PARKIR = 2000

@app.route("/rfid", methods=["POST"])
def receive_rfid():

    data = request.get_json(silent=True) or {}
    uid = data.get("uid")

    if not isinstance(uid, str) or not uid.strip():
        return jsonify({
            "status": "error",
            "message": "UID tidak valid"
        }), 400

    uid = uid.strip().upper()
    waktu = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = get_db()
    cursor = conn.cursor()

    try:
        # Memastikan transaksi database berjalan berurutan
        cursor.execute("BEGIN IMMEDIATE")

        # Mencatat setiap pembacaan kartu
        cursor.execute("""
            INSERT INTO log_rfid (uid, waktu)
            VALUES (?, ?)
        """, (uid, waktu))

                # =================================
        # MODE REGISTRASI KARTU BARU
        # =================================

        cursor.execute("""
            SELECT * FROM registrasi_pending
            WHERE id = 1
        """)

        pending = cursor.fetchone()

        if pending is not None and pending["status"] == "waiting":
            cursor.execute("SELECT uid FROM kartu WHERE uid = ?", (uid,))
            kartu_lama = cursor.fetchone()

            if kartu_lama is not None:
                status = "already_registered"
                print("\\n=== KARTU SUDAH TERDAFTAR ===")
            else:
                status = "detected"
                print("\\n=== KARTU BARU TERDETEKSI ===")

            cursor.execute("""
                UPDATE registrasi_pending
                SET status = ?, uid = ?
                WHERE id = 1
            """, (status, uid))
            conn.commit()

            return jsonify({
                "status": status,
                "message": (
                    "Kartu sudah terdaftar. Silakan batalkan atau mulai registrasi ulang."
                    if status == "already_registered"
                    else "Kartu baru terdeteksi. Menunggu konfirmasi admin."
                ),
                "uid": uid
            }), 200

        if pending is not None and pending["status"] in ("detected", "already_registered"):
            conn.commit()
            return jsonify({
                "status": pending["status"],
                "message": "Menunggu tindakan admin.",
                "uid": pending["uid"]
            }), 200

        # Memeriksa kartu
        cursor.execute("""
            SELECT * FROM kartu
            WHERE uid = ?
        """, (uid,))

        
        kartu = cursor.fetchone()

        # Memeriksa apakah kartu terdaftar
        if kartu is None:
            conn.commit()

            print("\n=== KARTU TIDAK TERDAFTAR ===")
            print("UID    :", uid)
            print("Status :", "KARTU BELUM TERDAFTAR")
            print("Akses  :", "DITOLAK")

            return jsonify({
                "status": "unknown",
                "message": "Kartu belum terdaftar",
                "uid": uid
            }), 200

        if kartu["status"] != "aktif":
            conn.commit()

            return jsonify({
                "status": "inactive",
                "message": "Kartu tidak aktif",
                "uid": uid
            }), 200

        # Mencari sesi parkir yang masih aktif
        cursor.execute("""
            SELECT * FROM parkir
            WHERE uid = ? AND status = 'masuk'
            ORDER BY id DESC
            LIMIT 1
        """, (uid,))

        parkir = cursor.fetchone()

        # =================================
        # JIKA BELUM PARKIR: CATAT MASUK
        # =================================

        
        if parkir is None:

            cursor.execute("""
                INSERT INTO parkir
                (uid, waktu_masuk, tarif, status)
                VALUES (?, ?, 0, 'masuk')
            """, (uid, waktu))

            cursor.execute("""
                INSERT INTO transaksi
                (uid, jenis, nominal, waktu, keterangan)
                VALUES (?, ?, ?, ?, ?)
            """, (
                uid,
                "parkir_masuk",
                0,
                waktu,
                "Kendaraan masuk parkir"
            ))

            conn.commit()

            print("\n=== KENDARAAN MASUK ===")
            print("UID            :", uid)
            print("Nama           :", kartu["nama"])
            print("Waktu masuk    :", waktu)
            print("Saldo tersedia : Rp", kartu["saldo"])
            print("Tarif parkir   : Rp", TARIF_PARKIR)

            return jsonify({
                "status": "masuk",
                "message": "Kendaraan berhasil masuk",
                "uid": uid,
                "nama": kartu["nama"],
                "waktu_masuk": waktu,
                "saldo": kartu["saldo"],
                "tarif": TARIF_PARKIR
            }), 200


        # =================================
        # JIKA SUDAH PARKIR: PROSES KELUAR
        # =================================

        saldo = kartu["saldo"]

        if saldo < TARIF_PARKIR:
            conn.commit()

            print("\n=== SALDO TIDAK MENCUKUPI ===")
            print("UID       :", uid)
            print("Saldo     :", saldo)
            print("Tarif     :", TARIF_PARKIR)

            return jsonify({
                "status": "insufficient",
                "message": "Saldo tidak mencukupi",
                "saldo": saldo,
                "tarif": TARIF_PARKIR
            }), 200

        # Memotong saldo hanya jika masih mencukupi
        cursor.execute("""
            UPDATE kartu
            SET saldo = saldo - ?
            WHERE uid = ?
            AND saldo >= ?
            AND status = 'aktif'
        """, (TARIF_PARKIR, uid, TARIF_PARKIR))

        if cursor.rowcount != 1:
            conn.rollback()

            return jsonify({
                "status": "error",
                "message": "Gagal memvalidasi saldo"
            }), 409

        # Menyelesaikan sesi parkir
        cursor.execute("""
            UPDATE parkir
            SET waktu_keluar = ?,
                tarif = ?,
                status = 'keluar'
            WHERE id = ?
            AND status = 'masuk'
        """, (waktu, TARIF_PARKIR, parkir["id"]))

        if cursor.rowcount != 1:
            conn.rollback()

            return jsonify({
                "status": "error",
                "message": "Sesi parkir sudah selesai"
            }), 409

        # Mencatat transaksi pembayaran
        cursor.execute("""
            INSERT INTO transaksi
            (uid, jenis, nominal, waktu, keterangan)
            VALUES (?, ?, ?, ?, ?)
        """, (
            uid,
            "parkir_keluar",
            TARIF_PARKIR,
            waktu,
            "Pembayaran tarif parkir"
        ))

        saldo_akhir = saldo - TARIF_PARKIR

        conn.commit()

        print("\n=== KENDARAAN KELUAR ===")
        print("UID          :", uid)
        print("Nama         :", kartu["nama"])
        print("Waktu masuk  :", parkir["waktu_masuk"])
        print("Waktu keluar :", waktu)
        print("Tarif        : Rp", TARIF_PARKIR)
        print("Saldo akhir  : Rp", saldo_akhir)

        return jsonify({
            "status": "keluar",
            "message": "Pembayaran parkir berhasil",
            "uid": uid,
            "waktu_masuk": parkir["waktu_masuk"],
            "waktu_keluar": waktu,
            "tarif": TARIF_PARKIR,
            "saldo": saldo_akhir
        }), 200

    except Exception as e:

        conn.rollback()
        print("Kesalahan transaksi:", e)

        return jsonify({
            "status": "error",
            "message": "Terjadi kesalahan pada transaksi"
        }), 500

    finally:
        conn.close()

# =========================
# MENJALANKAN SERVER
# =========================

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False
    )
