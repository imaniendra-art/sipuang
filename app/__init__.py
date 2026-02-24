from flask import Flask, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
import os

db = SQLAlchemy()

def create_app():
    # 1. Setup Path/Alamat Folder Utama
    basedir = os.path.abspath(os.path.dirname(__file__)) # Folder 'app'
    project_root = os.path.dirname(basedir) # Folder utama project (di luar 'app')
    
    # Setup Alamat Database
    db_path = os.path.join(project_root, 'sipeang.db')

    # Setup Alamat Upload (GARASI FILE) - INI YANG TADI BIKIN ERROR
    upload_folder = os.path.join(project_root, 'static', 'uploads')
    
    # Auto-Create Folder: Kalau folder uploads belum ada, buatkan otomatis
    if not os.path.exists(upload_folder):
        os.makedirs(upload_folder)

    app = Flask(__name__, template_folder='../templates', static_folder='../static')
    
    # 2. Konfigurasi Aplikasi
    app.config['SECRET_KEY'] = 'sipeang_stimi_yapmi_2026'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + db_path
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    # Daftarkan Alamat Upload ke Config agar bisa dipanggil di routes
    app.config['UPLOAD_FOLDER'] = upload_folder

    db.init_app(app)

    # 3. PINTU OTOMATIS (Routing Utama)
    @app.route('/')
    def index():
        # Kalau sudah login, langsung antar ke dashboard masing-masing
        if 'role' in session:
            if session['role'] == 'admin':
                return redirect(url_for('admin.dashboard'))
            elif session['role'] == 'ketua':
                return redirect(url_for('pimpinan.dashboard'))
            else:
                return redirect(url_for('user.dashboard'))
        
        # Kalau belum login, antar ke halaman login (GAMPANG!)
        return redirect(url_for('auth.login'))

    # 4. Registrasi Semua Blueprint
    from app.auth.routes import auth_bp
    from app.user.routes import user_bp
    from app.admin.routes import admin_bp
    from app.pimpinan.routes import pimpinan_bp

    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(user_bp, url_prefix='/user')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(pimpinan_bp, url_prefix='/pimpinan')

    # 5. Jalankan Auto-Patch Database
    from app import models 
    with app.app_context():
        # Coba panggil auto_patch jika ada, jika tidak skip biar ga error
        try:
            models.auto_patch_db(app)
        except AttributeError:
            pass # Skip jika fungsi belum dibuat di models.py
        
        db.create_all() # Pastikan tabel terbuat

    return app