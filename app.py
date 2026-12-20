import os

from flask import (
    Flask,
    abort,
    jsonify,
    redirect,
    request,
    send_from_directory,
    session,
    url_for,
)

import blogapp
import imageuploaderapp
import loginapp
import todoapp


app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", loginapp.app.secret_key)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024


def update_task():
    data = request.get_json()
    if not data or not data.get("id") or not data.get("task"):
        return jsonify({"status": "error", "message": "Task ID and value are required"}), 400
    cursor = todoapp.db.cursor()
    cursor.execute(
        "UPDATE tasks SET task = %s WHERE id = %s",
        (data["task"].strip(), data["id"]),
    )
    todoapp.db.commit()
    cursor.close()
    return jsonify({"status": "updated"})


def get_image(id):
    connection = imageuploaderapp.get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT filename FROM images WHERE id = %s", (id,))
        image = cursor.fetchone()
    finally:
        cursor.close()
        connection.close()
    if image is None:
        abort(404)
    return image["filename"]


def preview_image(id):
    return send_from_directory(
        imageuploaderapp.app.config["UPLOAD_FOLDER"],
        get_image(id),
    )


def download_image(id):
    return send_from_directory(
        imageuploaderapp.app.config["UPLOAD_FOLDER"],
        get_image(id),
        as_attachment=True,
    )


@app.route("/")
def home():
    return loginapp.home()


@app.route("/login", methods=["GET", "POST"])
def login():
    return loginapp.login()


@app.route("/signup", methods=["GET", "POST"])
def signup():
    return loginapp.signup()


@app.route("/logout", methods=["GET", "POST"])
def logout():
    return loginapp.logout()


@app.route("/dashboard")
def dashboard():
    return loginapp.dashboard()


@app.route("/tasks")
def tasks():
    return todoapp.index()


@app.route("/get_tasks")
def get_tasks():
    return todoapp.get_tasks()


@app.route("/add_task", methods=["POST"])
def add_task():
    return todoapp.add_task()


@app.route("/update_task", methods=["PUT"])
def update_task_route():
    return update_task()


@app.route("/delete_task", methods=["POST"])
def delete_task():
    return todoapp.delete_task()


@app.route("/blogs")
def blogs():
    return blogapp.blogs()


@app.route("/blogs/new")
def blogsindex():
    return blogapp.index()


@app.route("/add_blog", methods=["POST"])
def add_blog():
    return blogapp.add_blog()


@app.route("/notes")
def notes():
    return imageuploaderapp.index()


@app.route("/upload", methods=["POST"])
def upload_image():
    return imageuploaderapp.upload_image()


@app.route("/delete/<int:id>", methods=["DELETE"])
def delete_image(id):
    return imageuploaderapp.delete_image(id)


@app.route("/notes/<int:id>/preview")
def preview_image_route(id):
    return preview_image(id)


@app.route("/notes/<int:id>/download")
def download_image_route(id):
    return download_image(id)

PROTECTED_ENDPOINTS = {
    "dashboard",
    "tasks",
    "get_tasks",
    "add_task",
    "update_task_route",
    "delete_task",
    "blogs",
    "blogsindex",
    "add_blog",
    "notes",
    "upload_image",
    "delete_image",
    "preview_image_route",
    "download_image_route",
}
JSON_ENDPOINTS = {
    "get_tasks",
    "add_task",
    "update_task_route",
    "delete_task",
    "upload_image",
    "delete_image",
}

app.register_error_handler(413, imageuploaderapp.request_too_large)


@app.before_request
def require_login_for_features():
    if request.endpoint not in PROTECTED_ENDPOINTS or "username" in session:
        return None
    if request.endpoint in JSON_ENDPOINTS:
        return jsonify({"error": "Please log in to continue."}), 401
    return redirect(url_for("login"))


@app.context_processor
def add_current_username():
    return {"current_username": session.get("username")}


if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "0") == "1")
