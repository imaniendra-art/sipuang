from app import create_app, db
from app.models import User
from werkzeug.security import generate_password_hash

app = create_app()

with app.app_context():
    # Tambah user divisi BAAK
    user_exists = User.query.filter_by(username='stafbaak').first()
    if not user_exists:
        u = User(
            username='stafbaak',
            password=generate_password_hash('user123', method='pbkdf2:sha256'),
            nama_lengkap='Staf BAAK STIMI',
            divisi='BAAK',
            role='user'
        )
        db.session.add(u)
        db.session.commit()
        print("✅ User Test Berhasil Dibuat! (User: stafbaak, Pass: user123)")
    else:
        # UPDATE PASSWORD BIAR VALID (Compatibility Fix)
        user_exists.password = generate_password_hash('user123', method='pbkdf2:sha256')
        db.session.commit()
        print("✅ Password User stafbaak diperbarui ke format yang kompatibel (pbkdf2:sha256).")