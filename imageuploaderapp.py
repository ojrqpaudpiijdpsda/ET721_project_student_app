import os
import uuid

from flask import Flask, jsonify, render_template, request
import mysql.connector
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = os.path.join(app.root_path, "static", "uploads")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
allowed_extensions = {"png", "jpg", "jpeg", "gif"}
db_config = {
    "host": os.getenv("DB_HOST", "localhost"),
    "user": os.getenv("DB_USER", "flaskuser"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "image_app"),
}


def get_db_connection():
    return mysql.connector.connect(**db_config)


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in allowed_extensions


def valid_image_signature(file):
    signature = file.stream.read(12)
    file.stream.seek(0)

    png = signature.startswith(b"\x89PNG\r\n\x1a\n")
    jpg = signature.startswith(b"\xff\xd8\xff")
    gif = signature.startswith((b"GIF87a", b"GIF89a"))
    return png or jpg or gif


@app.route("/")
def index():
    conn = get_db_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("select * from images order by uploaded_at desc")
            images = cursor.fetchall()
        finally:
            cursor.close()
    finally:
        conn.close()
    return render_template("imgupaloderindex.html", images=images)


@app.route("/upload", methods=["POST"])
def upload_image():
    if "image" not in request.files:
        return jsonify({"error": "No file found"}), 400

    file = request.files["image"]

    if file.filename == "":
        return jsonify({"error": "No selected file"}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": "Invalid file type!"}), 400

    if not valid_image_signature(file):
        return jsonify(
            {"error": "The uploaded file is not a valid PNG, JPG, or GIF image"}
        ), 400

    extension = file.filename.rsplit(".", 1)[1].lower()
    original_name = secure_filename(file.filename)
    stem = os.path.splitext(original_name)[0] or "image"
    filename = f"{stem}-{uuid.uuid4().hex}.{extension}"
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)

    conn = get_db_connection()
    cursor = None
    try:
        cursor = conn.cursor()
        file.save(filepath)
        cursor.execute("INSERT INTO images(filename) values(%s)", (filename,))
        conn.commit()
        return jsonify({"message": "Image uploaded successfully"})
    except Exception:
        if os.path.exists(filepath):
            os.remove(filepath)
        conn.rollback()
        app.logger.exception("Image upload failed")
        return jsonify({"error": "Image upload failed"}), 500
    finally:
        if cursor is not None:
            cursor.close()
        conn.close()


@app.route("/delete/<int:id>", methods=["DELETE"])
def delete_image(id):
    conn = get_db_connection()
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT filename FROM images WHERE id = %s", (id,))
        image = cursor.fetchone()

        if image is None:
            return jsonify({"error": "Image not found"}), 404

        cursor.execute("DELETE FROM images WHERE id = %s", (id,))
        conn.commit()

        filepath = os.path.join(app.config["UPLOAD_FOLDER"], image["filename"])
        if os.path.exists(filepath):
            os.remove(filepath)
    except Exception:
        conn.rollback()
        app.logger.exception("Image deletion failed")
        return jsonify({"error": "Image deletion failed"}), 500
    finally:
        if cursor is not None:
            cursor.close()
        conn.close()

    return jsonify({"message": "Image deleted successfully"})


@app.errorhandler(413)
def request_too_large(error):
    return jsonify({"error": "Image exceeds the 16 MB upload limit"}), 413


if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "0") == "1")