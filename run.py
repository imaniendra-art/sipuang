from app import create_app

app = create_app()

if __name__ == '__main__':
    # host='0.0.0.0' mengizinkan akses dari HP/Laptop lain dalam satu WiFi
    # port=5005 pintu masuk aplikasi
    # debug=True memantau perubahan kodingan secara real-time
    app.run(host='0.0.0.0', port=5005, debug=True)