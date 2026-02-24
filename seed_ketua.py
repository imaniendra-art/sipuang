from app import create_app, db
from app.models import User
from werkzeug.security import generate_password_hash

app = create_app()

with app.app_context():
    exists = User.query.filter_by(username='ketua').first()
    if not exists:
        u = User(
            username='ketua',
            password=generate_password_hash('ketua123', method='pbkdf2:sha256'),
            nama_lengkap='Dr. Ketua STIMI',
            divisi='Pimpinan',
            role='ketua'
        )
        db.session.add(u)
        db.session.commit()
        print("✅ Akun Ketua Berhasil Dibuat! (User: ketua, Pass: ketua123)")
    else:
        # UPDATE PASSWORD BIAR VALID (Compatibility Fix)
        exists.password = generate_password_hash('ketua123', method='pbkdf2:sha256')
        db.session.commit()
        print("✅ Password Ketua diperbarui ke format yang kompatibel (pbkdf2:sha256).")