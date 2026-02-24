import sqlite3
import os

def force_add_column():
    # Path ke database Bapak
    db_path = os.path.join(os.getcwd(), 'sipeang.db')
    
    if not os.path.exists(db_path):
        print("❌ File database tidak ditemukan, Pak!")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    print(f"🛠️  Menghubungi jantung database: {db_path}")

    try:
        # Kita paksa tambah kolom lampiran ke tabel pengajuan
        cursor.execute("ALTER TABLE pengajuan ADD COLUMN lampiran VARCHAR(200)")
        conn.commit()
        print("✅ Kolom [lampiran] BERHASIL dipaksa masuk!")
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e).lower():
            print("⚠️  Kolom [lampiran] sebenarnya sudah ada, Pak. Masalahnya cuma di sinkronisasi.")
        else:
            print(f"❌ Error Lain: {e}")
    finally:
        conn.close()
        print("🔌 Koneksi ditutup. Silakan jalankan ulang run.py")

if __name__ == "__main__":
    force_add_column()
    