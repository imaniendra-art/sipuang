from flask import Blueprint, render_template, session, redirect, url_for, request, flash
from app.models import User, Pengajuan, Anggaran, Periode, Proker, db
from sqlalchemy import func
from datetime import datetime

pimpinan_bp = Blueprint('pimpinan', __name__)

# --- 1. DASHBOARD PIMPINAN ---
@pimpinan_bp.route('/dashboard')
def dashboard():
    if session.get('role') != 'ketua': return redirect(url_for('auth.login'))
    
    p_aktif = Periode.query.filter_by(is_aktif=True).first()
    if not p_aktif:
        return render_template('pimpinan/dashboard.html', p_aktif=None, total_pagu=0, sisa_saldo=0, dana_acc=0, jml_menunggu=0, menunggu_acc=[], history_acc=[], chart_labels=[], data_cair=[])

    pagu_data = Anggaran.query.filter_by(periode_id=p_aktif.id).first()
    total_pagu = pagu_data.total_dana_masuk if pagu_data else 0
    dana_acc = db.session.query(func.sum(Pengajuan.nominal_disetujui)).filter(Pengajuan.periode_id == p_aktif.id, Pengajuan.status.in_(['Approved', 'Completed'])).scalar() or 0
    sisa_saldo = total_pagu - dana_acc

    menunggu_acc = Pengajuan.query.filter_by(periode_id=p_aktif.id, status='Verified').order_by(Pengajuan.tgl_pengajuan.asc()).all()
    jml_menunggu = len(menunggu_acc)

    history_acc = Pengajuan.query.filter(Pengajuan.periode_id == p_aktif.id, Pengajuan.status.in_(['Approved', 'Rejected', 'Completed'])).order_by(Pengajuan.id.desc()).limit(10).all()

    units = db.session.query(User.divisi).filter(User.role == 'user').distinct().all()
    chart_labels = []
    data_cair = []
    for u in units:
        nama_divisi = u[0]
        if nama_divisi:
            chart_labels.append(nama_divisi)
            total_per_unit = db.session.query(func.sum(Pengajuan.nominal_disetujui)).join(User).filter(User.divisi == nama_divisi, Pengajuan.periode_id == p_aktif.id, Pengajuan.status.in_(['Approved', 'Completed'])).scalar() or 0
            data_cair.append(total_per_unit)

    return render_template('pimpinan/dashboard.html', p_aktif=p_aktif, total_pagu=total_pagu, sisa_saldo=sisa_saldo, dana_acc=dana_acc, jml_menunggu=jml_menunggu, menunggu_acc=menunggu_acc, history_acc=history_acc, chart_labels=chart_labels, data_cair=data_cair)

# --- 2. DETAIL & PROSES KEPUTUSAN ---
@pimpinan_bp.route('/detail-approval/<int:id>')
def detail_approval(id):
    if session.get('role') != 'ketua': return redirect(url_for('auth.login'))
    p = Pengajuan.query.get_or_404(id)
    return render_template('pimpinan/detail_approval.html', p=p)

@pimpinan_bp.route('/proses-approval/<int:id>', methods=['POST'])
def proses_approval(id):
    if session.get('role') != 'ketua': return redirect(url_for('auth.login'))
    p = Pengajuan.query.get_or_404(id)
    
    # Ambil nilai dari form
    aksi = request.form.get('aksi') # Tombol Approved atau Rejected
    p.catatan_ketua = request.form.get('catatan_ketua') # Catatan untuk User
    p.catatan_ketua_untuk_admin = request.form.get('catatan_ketua_untuk_admin') # Catatan untuk Admin
    
    p.status = aksi

    if aksi == 'Approved':
        try:
            nominal_input = request.form.get('nominal_final')
            p.nominal_disetujui = float(nominal_input) if nominal_input else p.nominal_disetujui
        except ValueError:
            pass # Pertahankan nominal yang ada jika input error
        
        flash(f'Sukses: Pengajuan "{p.judul}" telah DISETUJUI. Menunggu pencairan Admin.', 'success')
    else:
        p.nominal_disetujui = 0
        flash(f'Keputusan: Pengajuan "{p.judul}" telah DITOLAK.', 'danger')
        
    db.session.commit()
    return redirect(url_for('pimpinan.dashboard'))