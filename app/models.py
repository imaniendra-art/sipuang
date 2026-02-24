from . import db
from datetime import datetime
from sqlalchemy import inspect, text

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    nama_lengkap = db.Column(db.String(100))
    divisi = db.Column(db.String(50)) 
    role = db.Column(db.String(20), default='user') 

class Divisi(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nama = db.Column(db.String(50), unique=True, nullable=False)

class Periode(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nama = db.Column(db.String(50), nullable=False) 
    tahun = db.Column(db.String(20), nullable=False) 
    is_aktif = db.Column(db.Boolean, default=False)

class Pengajuan(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    periode_id = db.Column(db.Integer, db.ForeignKey('periode.id'))
    judul = db.Column(db.String(200), nullable=False)
    deskripsi = db.Column(db.Text)
    nominal_diajukan = db.Column(db.Float, default=0.0)
    nominal_disetujui = db.Column(db.Float, default=0.0)
    status = db.Column(db.String(20), default='Pending')
    jenis_pengajuan = db.Column(db.String(50), default='Proker') 
    lampiran = db.Column(db.String(200))
    tgl_pengajuan = db.Column(db.DateTime, default=datetime.utcnow)
    
    # --- KOLOM CATATAN LENGKAP ---
    catatan_admin = db.Column(db.Text) # Admin ke Ketua
    catatan_untuk_user = db.Column(db.Text) # Admin ke User
    catatan_ketua = db.Column(db.Text) # Ketua ke User
    catatan_ketua_untuk_admin = db.Column(db.Text) # NEW: Ketua ke Admin
    
    # --- KOLOM BUKTI ---
    bukti_transfer_admin = db.Column(db.String(255), nullable=True) 
    bukti_bayar = db.Column(db.String(255), nullable=True)          
    foto_barang = db.Column(db.String(255), nullable=True)          
    
    pemohon = db.relationship('User', backref=db.backref('semua_pengajuan', cascade="all, delete-orphan"))
    periode = db.relationship('Periode', backref='semua_pengajuan')
    rincian_rab = db.relationship('RABItem', backref='pengajuan', cascade="all, delete-orphan")

class RABItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    pengajuan_id = db.Column(db.Integer, db.ForeignKey('pengajuan.id'), nullable=False)
    nama_item = db.Column(db.String(200), nullable=False)
    jumlah = db.Column(db.Float, default=1)
    satuan = db.Column(db.String(50)) 
    harga_satuan = db.Column(db.Float, default=0)
    total_harga = db.Column(db.Float, default=0)

class Anggaran(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    periode_id = db.Column(db.Integer, db.ForeignKey('periode.id'))
    tahun = db.Column(db.String(20), nullable=True) 
    total_dana_masuk = db.Column(db.Float, default=0)
    keterangan = db.Column(db.Text)

class Proker(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    periode_id = db.Column(db.Integer, db.ForeignKey('periode.id'), nullable=False)
    nama_kegiatan = db.Column(db.String(200), nullable=False)
    deskripsi = db.Column(db.Text)
    estimasi_biaya = db.Column(db.Float, default=0) 
    nominal_disetujui = db.Column(db.Float, default=0) 
    status = db.Column(db.String(20), default='Pending') 
    catatan_admin = db.Column(db.String(255))
    pemohon = db.relationship('User', backref='list_proker')
    periode = db.relationship('Periode', backref='list_proker')

def auto_patch_db(app):
    with app.app_context():
        db.create_all()
        inspector = inspect(db.engine)
        with db.engine.connect() as conn:
            cols_p = [c['name'] for c in inspector.get_columns('pengajuan')]
            
            if 'jenis_pengajuan' not in cols_p:
                conn.execute(text('ALTER TABLE pengajuan ADD COLUMN jenis_pengajuan VARCHAR(50) DEFAULT "Proker"'))
            if 'catatan_untuk_user' not in cols_p:
                conn.execute(text('ALTER TABLE pengajuan ADD COLUMN catatan_untuk_user TEXT'))
            if 'catatan_ketua_untuk_admin' not in cols_p:
                conn.execute(text('ALTER TABLE pengajuan ADD COLUMN catatan_ketua_untuk_admin TEXT'))
                print("✅ Kolom catatan_ketua_untuk_admin ditambahkan")
            
            for col in ['bukti_transfer_admin', 'bukti_bayar', 'foto_barang']:
                if col not in cols_p:
                    conn.execute(text(f'ALTER TABLE pengajuan ADD COLUMN {col} VARCHAR(255)'))
            conn.commit()