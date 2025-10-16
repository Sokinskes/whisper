from flask import Flask, send_from_directory
import os

app = Flask(__name__)

SHARE_DIR = "/app/share"  # 容器内共享目录

@app.route('/download/<filename>')
def download_file(filename):
    return send_from_directory(SHARE_DIR, filename, as_attachment=True)

@app.route('/list')
def list_files():
    files = os.listdir(SHARE_DIR)
    return "\n".join(files)

if __name__ == '__main__':
    app.run(host="0.0.0.0", port=8000)