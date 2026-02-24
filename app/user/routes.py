import os
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app
from app.models import Proker, Periode, Pengajuan, RABItem, db
from sqlalchemy import func
from werkzeug.utils import secure_filename

user_bp = Blueprint('user', __name__)

# --- 1. DASHBOARD USER ---
@user_bp.route('/dashboard')
def dashboard():
    if session.get('role') != 'user': return redirect(url_for('auth.login'))
    
    p_aktif = Periode.query.filter_by(is_aktif=True).first()
    if not p_aktif: return render_template('user/proker_empty.html') 

    user_id = session.get('user_id')

    my_proker = Proker.query.filter_by(user_id=user_id, periode_id=p_aktif.id).all()
    total_estimasi = sum(p.estimasi_biaya for p in my_proker)

    all_pengajuan = Pengajuan.query.filter_by(user_id=user_id, periode_id=p_aktif.id).all()
    total_diajukan = sum(p.nominal_diajukan for p in all_pengajuan)
    sisa_menunggu = sum(p.nominal_diajukan for p in all_pengajuan if p.status in ['Pending', 'Verified'])
    total_cair = sum(p.nominal_disetujui for p in all_pengajuan if p.status in ['Approved', 'Completed'])

    pengajuan_list = Pengajuan.query.filter_by(user_id=user_id, periode_id=p_aktif.id)\
                                    .order_by(Pengajuan.id.desc()).limit(10).all()

    return render_template('user/dashboard.html', 
                           p_aktif=p_aktif,
                           total_estimasi=total_estimasi,
                           total_diajukan=total_diajukan,
                           sisa_menunggu=sisa_menunggu,
                           total_cair=total_cair,
                           pengajuan=pengajuan_list)

# --- 2. HALAMAN PROKER (RENCANA) ---
@user_bp.route('/proker', methods=['GET', 'POST'])
def proker():
    if session.get('role') != 'user': return redirect(url_for('auth.login'))
    
    p_aktif = Periode.query.filter_by(is_aktif=True).first()
    user_id = session.get('user_id')
    
    my_proker = Proker.query.filter_by(user_id=user_id, periode_id=p_aktif.id).all()
    total_estimasi = sum(p.estimasi_biaya for p in my_proker)
    total_acc = sum(p.nominal_disetujui for p in my_proker if p.status == 'Disetujui')
    
    is_locked = any(p.status in ['Disetujui', 'Ditolak'] for p in my_proker)

    if request.method == 'POST':
        if is_locked:
            flash('Perencanaan sudah divalidasi. Tidak bisa tambah baru.', 'danger')
            return redirect(url_for('user.proker'))

        baru = Proker(
            user_id=user_id, periode_id=p_aktif.id,
            nama_kegiatan=request.form.get('nama_kegiatan'),
            deskripsi=request.form.get('deskripsi'),
            estimasi_biaya=float(request.form.get('estimasi_biaya')),
            status='Pending'
        )
        db.session.add(baru)
        db.session.commit()
        flash('Kegiatan ditambahkan.', 'success')
        return redirect(url_for('user.proker'))

    return render_template('user/proker.html', proker=my_proker, p_aktif=p_aktif, 
                           total_estimasi=total_estimasi, total_acc=total_acc, is_locked=is_locked)

@user_bp.route('/hapus-proker/<int:id>')
def hapus_proker(id):
    if session.get('role') != 'user': return redirect(url_for('auth.login'))
    p = Proker.query.get_or_404(id)
    if p.user_id == session.get('user_id') and p.status != 'Disetujui':
        db.session.delete(p)
        db.session.commit()
    return redirect(url_for('user.proker'))

# --- 3. FITUR PENCAIRAN (FIXED DIGITAL RAB & INSIDENTIL) ---
@user_bp.route('/tambah-pengajuan', methods=['GET', 'POST'])
def tambah_pengajuan():
    if session.get('role') != 'user': return redirect(url_for('auth.login'))
    p_aktif = Periode.query.filter_by(is_aktif=True).first()
    user_id = session.get('user_id')

    proker_acc = Proker.query.filter_by(user_id=user_id, periode_id=p_aktif.id, status='Disetujui').all()
    total_plafon = db.session.query(func.sum(Proker.nominal_disetujui)).filter(
        Proker.user_id == user_id, Proker.periode_id == p_aktif.id, Proker.status == 'Disetujui'
    ).scalar() or 0

    list_p = Pengajuan.query.filter(Pengajuan.user_id == user_id, Pengajuan.periode_id == p_aktif.id, 
                                    Pengajuan.status.in_(['Approved', 'Completed', 'Pending', 'Verified'])).all()
    terpakai = sum(p.nominal_disetujui if p.status in ['Approved', 'Completed'] else p.nominal_diajukan for p in list_p)
    sisa_dana = total_plafon - terpakai

    if request.method == 'POST':
        jenis = request.form.get('jenis_pengajuan')
        judul = request.form.get('judul')
        items = request.form.getlist('rab_item[]')
        jumlahs = request.form.getlist('rab_jumlah[]')
        satuans = request.form.getlist('rab_satuan[]')
        hargas = request.form.getlist('rab_harga[]')

        total_nominal = 0
        rab_objects = []

        for i in range(len(items)):
            if items[i]:
                subtotal = float(jumlahs[i]) * float(hargas[i])
                total_nominal += subtotal
                rab_objects.append(RABItem(nama_item=items[i], jumlah=float(jumlahs[i]), satuan=satuans[i],
                                           harga_satuan=float(hargas[i]), total_harga=subtotal))

        if jenis == 'Proker' and total_nominal > sisa_dana:
            flash(f'Gagal! Nominal melebihi sisa plafon Proker (Rp {sisa_dana:,.0f}).', 'danger')
            return redirect(url_for('user.tambah_pengajuan'))
        
        baru_pengajuan = Pengajuan(user_id=user_id, periode_id=p_aktif.id, judul=judul, 
                                   jenis_pengajuan=jenis, nominal_diajukan=total_nominal, status='Pending')
        baru_pengajuan.rincian_rab = rab_objects
        db.session.add(baru_pengajuan)
        db.session.commit()
        flash('Pengajuan berhasil dikirim!', 'success')
        return redirect(url_for('user.dashboard'))

    return render_template('user/tambah_pengajuan.html', sisa_dana=sisa_dana, total_plafon=total_plafon, 
                           p_aktif=p_aktif, proker_acc=proker_acc)

# --- 4. KONFIRMASI PENCAIRAN ---
@user_bp.route('/konfirmasi-cair/<int:id>', methods=['POST'])
def konfirmasi_cair(id):
    if session.get('role') != 'user': return redirect(url_for('auth.login'))
    p = Pengajuan.query.get_or_404(id)
    if p.user_id != session.get('user_id'): return redirect(url_for('user.dashboard'))
    if p.status == 'Approved':
        p.status = 'Completed'
        db.session.commit()
        flash('Dana telah dikonfirmasi diterima.', 'success')
    return redirect(url_for('user.dashboard'))

# --- 5. UPLOAD BUKTI LPJ ---
@user_bp.route('/upload-lpj/<int:id>', methods=['POST'])
def upload_lpj(id):
    if session.get('role') != 'user': return redirect(url_for('auth.login'))
    p = Pengajuan.query.get_or_404(id)
    if p.user_id != session.get('user_id') or p.status != 'Completed': 
        return redirect(url_for('user.dashboard'))

    file_nota = request.files.get('bukti_bayar')
    file_foto = request.files.get('foto_barang')
    
    # --- PENGAMAN FOLDER OTOMATIS ---
    upload_folder = os.path.join(current_app.static_folder, 'uploads')
    if not os.path.exists(upload_folder):
        os.makedirs(upload_folder) # Buat folder otomatis jika belum ada

    if file_nota and file_nota.filename != '':
        f_nota = secure_filename(f"nota_{p.id}_{file_nota.filename}")
        file_nota.save(os.path.join(upload_folder, f_nota))
        p.bukti_bayar = f_nota

    if file_foto and file_foto.filename != '':
        f_foto = secure_filename(f"foto_{p.id}_{file_foto.filename}")
        file_foto.save(os.path.join(upload_folder, f_foto))
        p.foto_barang = f_foto

    db.session.commit()
    flash('LPJ berhasil diunggah!', 'success')
    return redirect(url_for('user.dashboard'))