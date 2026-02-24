from flask import Blueprint, render_template, session, redirect, url_for, flash, request, current_app
from app.models import User, Divisi, Pengajuan, Anggaran, Periode, Proker, RABItem, db
from sqlalchemy import func
from werkzeug.security import generate_password_hash
from werkzeug.utils import secure_filename
import os

admin_bp = Blueprint('admin', __name__)

# --- 1. DASHBOARD ---
@admin_bp.route('/dashboard')
def dashboard():
    if session.get('role') != 'admin': return redirect(url_for('auth.login'))
    
    p_aktif = Periode.query.filter_by(is_aktif=True).first()
    if not p_aktif: return redirect(url_for('admin.kelola_periode'))

    pagu_data = Anggaran.query.filter_by(periode_id=p_aktif.id).first()
    total_pagu = pagu_data.total_dana_masuk if pagu_data else 0
    total_cair = db.session.query(func.sum(Pengajuan.nominal_disetujui)).filter(Pengajuan.periode_id == p_aktif.id, Pengajuan.status.in_(['Approved', 'Completed'])).scalar() or 0
    sisa_saldo = total_pagu - total_cair
    total_rencana = db.session.query(func.sum(Proker.nominal_disetujui)).filter(Proker.periode_id == p_aktif.id, Proker.status == 'Disetujui').scalar() or 0

    units = db.session.query(User.divisi).filter(User.role == 'user').distinct().all()
    chart_labels = [u[0] for u in units]
    data_cair = [db.session.query(func.sum(Pengajuan.nominal_disetujui)).join(User).filter(User.divisi == l, Pengajuan.status.in_(['Approved', 'Completed']), Pengajuan.periode_id == p_aktif.id).scalar() or 0 for l in chart_labels]
    data_proker = [db.session.query(func.sum(Proker.nominal_disetujui)).join(User).filter(User.divisi == l, Proker.status == 'Disetujui', Proker.periode_id == p_aktif.id).scalar() or 0 for l in chart_labels]

    antrean_cair = Pengajuan.query.filter_by(periode_id=p_aktif.id, status='Pending').all()
    verified_cair = Pengajuan.query.filter_by(periode_id=p_aktif.id, status='Verified').all()
    list_acc = Pengajuan.query.filter_by(periode_id=p_aktif.id, status='Approved').all()
    riwayat_cair = Pengajuan.query.filter_by(periode_id=p_aktif.id, status='Completed').order_by(Pengajuan.id.desc()).limit(10).all()
    proker_pending = Proker.query.filter_by(periode_id=p_aktif.id, status='Pending').count()

    return render_template('admin/dashboard.html', p_aktif=p_aktif, total_pagu=total_pagu, total_cair=total_cair, sisa_saldo=sisa_saldo, total_rencana=total_rencana, chart_labels=chart_labels, data_cair=data_cair, data_proker=data_proker, antrean_cair=antrean_cair, verified_cair=verified_cair, list_acc=list_acc, riwayat_cair=riwayat_cair, proker_pending=proker_pending)

# --- 2. PERIODE ---
@admin_bp.route('/kelola-periode', methods=['GET', 'POST'])
def kelola_periode():
    if session.get('role') != 'admin': return redirect(url_for('auth.login'))
    if request.method == 'POST':
        Periode.query.update({Periode.is_aktif: False})
        db.session.add(Periode(nama=request.form.get('nama'), tahun=request.form.get('tahun'), is_aktif=True))
        db.session.commit()
        return redirect(url_for('admin.kelola_periode'))
    return render_template('admin/kelola_periode.html', periodes=Periode.query.order_by(Periode.id.desc()).all())

@admin_bp.route('/set-aktif/<int:id>')
def set_aktif(id):
    if session.get('role') != 'admin': return redirect(url_for('auth.login'))
    Periode.query.update({Periode.is_aktif: False})
    p = Periode.query.get_or_404(id)
    p.is_aktif = True
    db.session.commit()
    return redirect(url_for('admin.kelola_periode'))

# --- 3. ANGGARAN & PROKER ---
@admin_bp.route('/kelola-anggaran', methods=['GET', 'POST'])
def kelola_anggaran():
    if session.get('role') != 'admin': return redirect(url_for('auth.login'))
    p_aktif = Periode.query.filter_by(is_aktif=True).first()
    if request.method == 'POST':
        nominal = float(request.form.get('nominal', 0))
        exist = Anggaran.query.filter_by(periode_id=p_aktif.id).first()
        if exist: exist.total_dana_masuk = nominal
        else: db.session.add(Anggaran(periode_id=p_aktif.id, tahun=p_aktif.tahun, total_dana_masuk=nominal))
        db.session.commit()
        return redirect(url_for('admin.dashboard'))
    return render_template('admin/kelola_anggaran.html', p_aktif=p_aktif)

@admin_bp.route('/kelola-proker')
def kelola_proker():
    if session.get('role') != 'admin': return redirect(url_for('auth.login'))
    p_aktif = Periode.query.filter_by(is_aktif=True).first()
    divisis = Divisi.query.all()
    data_rekap = []
    total_global_acc = 0
    for d in divisis:
        prokers = db.session.query(Proker).join(User).filter(User.divisi == d.nama, Proker.periode_id == p_aktif.id).all()
        if prokers:
            total_acc = sum(p.nominal_disetujui for p in prokers if p.status == 'Disetujui')
            data_rekap.append({'nama_divisi': d.nama, 'jumlah_proker': len(prokers), 'total_request': sum(p.estimasi_biaya for p in prokers), 'total_disetujui': total_acc})
            total_global_acc += total_acc
    pagu_data = Anggaran.query.filter_by(periode_id=p_aktif.id).first()
    return render_template('admin/kelola_proker_index.html', data_rekap=data_rekap, total_global_acc=total_global_acc, batas_pagu=pagu_data.total_dana_masuk if pagu_data else 0)

@admin_bp.route('/detail-proker/<nama_divisi>')
def detail_proker_divisi(nama_divisi):
    if session.get('role') != 'admin': return redirect(url_for('auth.login'))
    p_aktif = Periode.query.filter_by(is_aktif=True).first()
    list_proker = db.session.query(Proker).join(User).filter(User.divisi == nama_divisi, Proker.periode_id == p_aktif.id).order_by(Proker.id.desc()).all()
    return render_template('admin/kelola_proker_detail.html', nama_divisi=nama_divisi, proker=list_proker, total_req=sum(p.estimasi_biaya for p in list_proker), total_acc=sum(p.nominal_disetujui for p in list_proker if p.status == 'Disetujui'))

@admin_bp.route('/validasi-proker/<int:id>', methods=['POST'])
def validasi_proker(id):
    if session.get('role') != 'admin': return redirect(url_for('auth.login'))
    p = Proker.query.get_or_404(id)
    p.status = request.form.get('aksi')
    p.catatan_admin = request.form.get('catatan')
    nominal = request.form.get('input_nominal_admin')
    if nominal: p.nominal_disetujui = float(nominal)
    db.session.commit()
    return redirect(url_for('admin.detail_proker_divisi', nama_divisi=p.pemohon.divisi))

# --- 5. PENGAJUAN (VERIFIKASI TERPISAH) ---
@admin_bp.route('/daftar-pengajuan')
def daftar_pengajuan():
    if session.get('role') != 'admin': return redirect(url_for('auth.login'))
    p_aktif = Periode.query.filter_by(is_aktif=True).first()
    antrean = Pengajuan.query.filter_by(periode_id=p_aktif.id).order_by(Pengajuan.id.desc()).all()
    return render_template('admin/daftar_pengajuan.html', antrean=antrean, p_aktif=p_aktif)

@admin_bp.route('/verifikasi-detail/<int:id>', methods=['GET'])
def verifikasi_detail(id):
    if session.get('role') != 'admin': return redirect(url_for('auth.login'))
    p = Pengajuan.query.get_or_404(id)
    return render_template('admin/verifikasi_detail.html', p=p)

@admin_bp.route('/verifikasi-pengajuan/<int:id>', methods=['POST'])
def verifikasi_pengajuan(id):
    if session.get('role') != 'admin': return redirect(url_for('auth.login'))
    p = Pengajuan.query.get_or_404(id)
    
    aksi = request.form.get('aksi')
    p.status = aksi
    p.catatan_admin = request.form.get('catatan_admin') 
    p.catatan_untuk_user = request.form.get('catatan_untuk_user') 
    
    if aksi == 'Verified':
        nom = request.form.get('nominal_disetujui')
        p.nominal_disetujui = float(nom) if nom else p.nominal_diajukan
    elif aksi == 'Rejected':
        p.nominal_disetujui = 0
        
    db.session.commit()
    flash('Pengajuan berhasil diproses.', 'success')
    return redirect(url_for('admin.daftar_pengajuan'))

# --- 6. MASTER DATA UNIT & USER ---
@admin_bp.route('/kelola-divisi', methods=['GET', 'POST'])
def kelola_divisi():
    if session.get('role') != 'admin': return redirect(url_for('auth.login'))
    if request.method == 'POST':
        db.session.add(Divisi(nama=request.form.get('nama_divisi')))
        db.session.commit()
        flash('Unit kerja berhasil ditambahkan.', 'success')
        return redirect(url_for('admin.kelola_divisi'))
    return render_template('admin/kelola_divisi.html', divisi=Divisi.query.all())

@admin_bp.route('/hapus-divisi/<int:id>')
def hapus_divisi(id):
    if session.get('role') != 'admin': return redirect(url_for('auth.login'))
    d = Divisi.query.get_or_404(id)
    db.session.delete(d)
    db.session.commit()
    flash('Unit kerja berhasil dihapus.', 'success')
    return redirect(url_for('admin.kelola_divisi'))

@admin_bp.route('/kelola-user', methods=['GET', 'POST'])
def kelola_user():
    if session.get('role') != 'admin': return redirect(url_for('auth.login'))
    if request.method == 'POST':
        u = User(nama_lengkap=request.form.get('nama'), username=request.form.get('username'), password=generate_password_hash(request.form.get('password')), role=request.form.get('role'), divisi=request.form.get('divisi'))
        db.session.add(u)
        db.session.commit()
        flash('User baru berhasil ditambahkan.', 'success')
        return redirect(url_for('admin.kelola_user'))
    return render_template('admin/kelola_user.html', users=User.query.all(), divisi_list=Divisi.query.all())

@admin_bp.route('/hapus-user/<int:id>')
def hapus_user(id):
    if session.get('role') != 'admin': return redirect(url_for('auth.login'))
    u = User.query.get_or_404(id)
    if u.username == 'admin':
        flash('Error: Akun Admin Utama tidak boleh dihapus!', 'danger')
    else:
        db.session.delete(u)
        db.session.commit()
        flash(f'Akun {u.nama_lengkap} berhasil dihapus.', 'success')
    return redirect(url_for('admin.kelola_user'))

@admin_bp.route('/reset-password/<int:id>', methods=['POST'])
def reset_password(id):
    if session.get('role') != 'admin': return redirect(url_for('auth.login'))
    u = User.query.get_or_404(id)
    new_password = request.form.get('new_password')
    if new_password:
        u.password = generate_password_hash(new_password)
        db.session.commit()
        flash(f'Password untuk akun @{u.username} berhasil di-reset.', 'success')
    return redirect(url_for('admin.kelola_user'))

# --- 7. LAPORAN ---
@admin_bp.route('/laporan')
def laporan():
    if session.get('role') != 'admin': return redirect(url_for('auth.login'))
    p_aktif = Periode.query.filter_by(is_aktif=True).first()
    rekap = []
    for d in Divisi.query.all():
        pagu = db.session.query(func.sum(Proker.nominal_disetujui)).join(User).filter(User.divisi == d.nama, Proker.periode_id == p_aktif.id, Proker.status == 'Disetujui').scalar() or 0
        cair = db.session.query(func.sum(Pengajuan.nominal_disetujui)).join(User).filter(User.divisi == d.nama, Pengajuan.periode_id == p_aktif.id, Pengajuan.status.in_(['Approved', 'Completed'])).scalar() or 0
        if pagu > 0 or cair > 0: rekap.append({'divisi': d.nama, 'pagu': pagu, 'realisasi': cair, 'sisa': pagu - cair})
    return render_template('admin/laporan_index.html', p_aktif=p_aktif, rekap=rekap)

# ROUTE BARU: Detail Laporan Per Unit
@admin_bp.route('/laporan-unit/<nama_divisi>')
def laporan_unit(nama_divisi):
    if session.get('role') != 'admin': return redirect(url_for('auth.login'))
    p_aktif = Periode.query.filter_by(is_aktif=True).first()
    
    # Ambil riwayat pencairan untuk divisi ini
    transaksi = db.session.query(Pengajuan).join(User).filter(
        User.divisi == nama_divisi,
        Pengajuan.periode_id == p_aktif.id,
        Pengajuan.status.in_(['Approved', 'Completed'])
    ).order_by(Pengajuan.tgl_pengajuan.desc()).all()
    
    total_realisasi = sum(t.nominal_disetujui for t in transaksi)
    
    return render_template('admin/laporan_unit.html', 
                           nama_divisi=nama_divisi, 
                           p_aktif=p_aktif, 
                           transaksi=transaksi, 
                           total_realisasi=total_realisasi)

# ROUTE BARU: Cetak Laporan (Print A4)
@admin_bp.route('/laporan-cetak/<nama_divisi>')
def laporan_cetak(nama_divisi):
    if session.get('role') != 'admin': return redirect(url_for('auth.login'))
    p_aktif = Periode.query.filter_by(is_aktif=True).first()
    
    # Ambil riwayat pencairan (diurutkan dari yang paling lama ke baru untuk arsip cetak)
    transaksi = db.session.query(Pengajuan).join(User).filter(
        User.divisi == nama_divisi,
        Pengajuan.periode_id == p_aktif.id,
        Pengajuan.status.in_(['Approved', 'Completed'])
    ).order_by(Pengajuan.tgl_pengajuan.asc()).all()
    
    total_realisasi = sum(t.nominal_disetujui for t in transaksi)
    
    # Asumsi Bapak punya atau akan buat 'laporan_cetak.html'
    return render_template('admin/laporan_cetak.html', 
                           nama_divisi=nama_divisi, 
                           p_aktif=p_aktif, 
                           transaksi=transaksi, 
                           total_realisasi=total_realisasi)

# --- 8. PENCAIRAN ---
@admin_bp.route('/pencairan-dana/<int:id>', methods=['POST'])
def pencairan_dana(id):
    if session.get('role') != 'admin': return redirect(url_for('auth.login'))
    p = Pengajuan.query.get_or_404(id)
    file = request.files.get('bukti_bayar')
    
    if file and file.filename != '':
        upload_folder = os.path.join(current_app.static_folder, 'uploads')
        if not os.path.exists(upload_folder):
            os.makedirs(upload_folder) 
            
        filename = secure_filename(f"transfer_{p.id}_{file.filename}")
        file.save(os.path.join(upload_folder, filename))
        p.bukti_transfer_admin = filename 
        
    p.status = 'Completed'
    db.session.commit()
    flash('Dana berhasil dicairkan!', 'success')
    return redirect(url_for('admin.dashboard'))