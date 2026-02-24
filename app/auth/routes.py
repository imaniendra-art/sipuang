from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app.models import User, db
from werkzeug.security import generate_password_hash, check_password_hash

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['nama'] = user.nama_lengkap
            session['role'] = user.role
            session['divisi'] = user.divisi
            
            if user.role == 'admin':
                return redirect(url_for('admin.dashboard'))
            elif user.role == 'ketua':
                return redirect(url_for('pimpinan.dashboard'))
            else:
                return redirect(url_for('user.dashboard'))
        
        flash('Username atau Password salah!', 'danger')
    return render_template('auth/login.html')

@auth_bp.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('auth.login'))

# --- FITUR MODULAR: GANTI PASSWORD (UNTUK SEMUA ROLE) ---
@auth_bp.route('/profile', methods=['GET', 'POST'])
def profile():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
        
    user = User.query.get(session['user_id'])
    
    if request.method == 'POST':
        old_pass = request.form.get('old_password')
        new_pass = request.form.get('new_password')
        confirm_pass = request.form.get('confirm_password')
        
        # 1. Validasi password lama
        if not check_password_hash(user.password, old_pass):
            flash('Password lama Anda salah!', 'danger')
            return redirect(url_for('auth.profile'))
            
        # 2. Validasi kesamaan password baru
        if new_pass != confirm_pass:
            flash('Konfirmasi password baru tidak cocok!', 'danger')
            return redirect(url_for('auth.profile'))
            
        # 3. Simpan password baru
        user.password = generate_password_hash(new_pass, method='pbkdf2:sha256')
        db.session.commit()
        
        flash('Password berhasil diganti! Silakan login kembali.', 'success')
        session.clear() # Paksa login ulang demi keamanan
        return redirect(url_for('auth.login'))
        
    return render_template('auth/profile.html', user=user)