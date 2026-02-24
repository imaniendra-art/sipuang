from app import create_app, db
from app.models import Pengajuan, Proker, Anggaran
import os
import shutil

app = create_app()

with app.app_context():
    print("--- MEMULAI PEMBERSIHAN DATABASE ---")
    
    # 1. Hapus Semua Pengajuan (Data Transaksi)
    num_pengajuan = db.session.query(Pengajuan).delete()
    print(f"✅ {num_pengajuan} Data Pengajuan dihapus.")

    # 2. Hapus Semua Proker (Rencana Kerja)
    num_proker = db.session.query(Proker).delete()
    print(f"✅ {num_proker} Data Proker dihapus.")

    # 3. Reset Anggaran/Pagu (Opsional: Biar Admin input ulang Pagu saat demo)
    # Kalau mau Pagu tetap ada, kasih tanda pagar (#) di 2 baris bawah ini
    num_anggaran = db.session.query(Anggaran).delete()
    print(f"✅ Data Pagu Anggaran di-reset ke 0.")

    # Commit perubahan ke Database
    db.session.commit()
    print("--- DATABASE BERSIH ---")

    # 4. Bersihkan File Gambar (Bukti Transfer & LPJ)
    # Kita hapus file fisiknya biar memori laptop tidak penuh sampah
    folder_upload = os.path.join(app.root_path, 'static/uploads')
    
    if os.path.exists(folder_upload):
        print(f"🧹 Membersihkan folder uploads: {folder_upload}")
        for filename in os.listdir(folder_upload):
            file_path = os.path.join(folder_upload, filename)
            try:
                if os.path.isfile(file_path) or os.path.islink(file_path):
                    os.unlink(file_path) # Hapus file
            except Exception as e:
                print(f"Gagal menghapus {file_path}. Reason: {e}")
    else:
        # Kalau folder belum ada, buat baru biar rapi
        os.makedirs(folder_upload)
        
    print("✨ SELESAI! SIPEANG sudah bersih dan siap Demo.")