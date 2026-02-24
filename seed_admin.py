from app import create_app, db
from app.models import User
from werkzeug.security import generate_password_hash

app = create_app()

def buat_admin_pertama():
    with app.app_context():
        # Cek apakah admin sudah ada
        admin_ada = User.query.filter_by(role='admin').first()
        if not admin_ada:
            admin_baru = User(
                username='admin',
                password=generate_password_hash('admin123'),
                nama_lengkap='Admin Keuangan STIMI',
                divisi='Keuangan',
                role='admin'
            )
            db.session.add(admin_baru)
            db.session.commit()
            print("✅ Admin berhasil disuntik! Username: admin, Pass: admin123")
        else:
            print("⚠️ User admin sudah ada di database, Pak.")

if __name__ == '__main__':
    buat_admin_pertama()