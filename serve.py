from waitress import serve
from app import create_app

app = create_app()

if __name__ == '__main__':
    print("Server SIPEANG sudah menyala di port 5005...")
    # host 0.0.0.0 artinya bisa diakses dari perangkat lain
    serve(app, host='0.0.0.0', port=5005)