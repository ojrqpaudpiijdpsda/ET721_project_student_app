# ET721 Project Student App

# STRUCTURE

The project has a static folder, a templates folder, and `app.py`. The Flask app uses blueprints for authentication, tasks, the blog, and image uploads.

The static folder holds the javascript scripts for all the actions you can do, as well as the css file which is the style of the app

The Templates folder, holds all the as the folder states, the templates for all the apps, so every route you see the template from those html files, every html file is connected to the css so every page should have the same style

`app.py` holds the routes and database connections. The home route sends visitors to sign in or create an account. Once signed in, the dashboard links to the task list, student blog, and image library. Those feature routes require an active login. Tasks and uploaded images are scoped to the signed-in account; blog posts are shared with the community.

The app runs at `http://127.0.0.1:5000`; its route groups are `/auth/`, `/todo/`, `/blog/`, and `/image/`. Set a private `SECRET_KEY` environment variable before deploying outside a local development environment.

# FILES

## Static files

The `static` folder contains browser-side code and stylesheets.

- `todo_style.css` - Main application stylesheet. It defines the shared layout, navigation, authentication screens, dashboard cards, task list, blog editor and post list, image library, and responsive styles.
- `todo_script.js` - Handles task operations: loading the current user's tasks, adding tasks, editing tasks, deleting tasks, and displaying success or error messages.
- `imageuploader_script.js` - Handles image uploads and deletions with JavaScript `fetch()` requests. It validates the selected file, sends it to the image routes, reloads after a successful upload, and removes a deleted image card.
- `login_script.js` - Checks that a password entered in a login form is at least six characters long.
- `app_script.js` - Legacy JavaScript for the earlier item CRUD demo. It creates, loads, updates, and deletes items by calling `/items` API endpoints.

## Templates

The `templates` folder contains Jinja HTML templates rendered by Flask.

- `base.html` - Main layout used by the current StudySpace pages. It loads `todo_style.css`, displays the signed-in navigation and logout form, shows flashed messages, and provides content and script blocks for child templates.
- `dashboard.html` - Signed-in dashboard that welcomes the user and links to the task list, student blog, and image library.
- `login.html` - Sign-in page with email and password fields and a link to account creation.
- `signup.html` - Account-registration page with name, email, and password fields and a link back to sign-in.
- `todoindex.html` - Task-list page with a task input, add button, task status message, and container for the tasks rendered by `todo_script.js`.
- `blogs.html` - Community blog page that lists posts and provides an empty state when no posts exist.
- `blogsindex.html` - Blog-post editor with name, email, title, and content fields.
- `imgupaloderindex.html` - Image library page with the upload form, image gallery, full-image links, and delete controls. It loads `imageuploader_script.js`.
- `appindex.html` - Legacy item-creation and item-management demo page that loads `app_script.js`.
- `delete.html` - Legacy result page shown after an item is deleted, including the deleted item ID and values.
- `update.html` - Legacy result page shown after an item is updated, including the item ID and new value.
- `error.html` - Legacy generic error page that displays a server-provided error message.

# SET UP

## Requirements

- Ubuntu/Linux or WSL
- Python 3
- MySQL Server
- A MySQL user that can connect from `localhost` or `127.0.0.1`

## 1. Open the project

```bash
cd /workspaces/ET721_project_student_app
```

## 2. Activate the virtual environment

Linux/macOS:

```bash
source virtual/bin/activate
```

Windows PowerShell:

```powershell
virtual\Scripts\Activate.ps1
```

If the existing virtual environment cannot be used, create and activate a new one:

```bash
python3 -m venv virtual
source virtual/bin/activate
```

## 3. Install Python packages

```bash
python -m pip install flask mysql-connector-python
```

## 4. Start MySQL

Check and start MySQL with:

```bash
sudo service mysql status
sudo service mysql start
```

Log in as a MySQL administrator:

```bash
sudo mysql
```

## 5. Create databases and the application user

The app uses these database names by default:

- `blogDB`
- `flask_auth`
- `todo_db`
- `image_app`

Run the following in the MySQL shell:

```sql
CREATE DATABASE IF NOT EXISTS blogDB;
CREATE DATABASE IF NOT EXISTS flask_auth;
CREATE DATABASE IF NOT EXISTS todo_db;
CREATE DATABASE IF NOT EXISTS image_app;

CREATE USER IF NOT EXISTS 'flaskuser'@'localhost' IDENTIFIED BY 'password123';
CREATE USER IF NOT EXISTS 'flaskuser'@'127.0.0.1' IDENTIFIED BY 'password123';
GRANT ALL PRIVILEGES ON blogDB.* TO 'flaskuser'@'localhost';
GRANT ALL PRIVILEGES ON blogDB.* TO 'flaskuser'@'127.0.0.1';
GRANT ALL PRIVILEGES ON flask_auth.* TO 'flaskuser'@'localhost';
GRANT ALL PRIVILEGES ON flask_auth.* TO 'flaskuser'@'127.0.0.1';
GRANT ALL PRIVILEGES ON todo_db.* TO 'flaskuser'@'localhost';
GRANT ALL PRIVILEGES ON todo_db.* TO 'flaskuser'@'127.0.0.1';
GRANT ALL PRIVILEGES ON image_app.* TO 'flaskuser'@'localhost';
GRANT ALL PRIVILEGES ON image_app.* TO 'flaskuser'@'127.0.0.1';
FLUSH PRIVILEGES;
```

Exit MySQL:

```sql
EXIT;
```

Create the tables expected by the app:

```bash
mysql -uflaskuser -ppassword123
```

```sql
USE flask_auth;
CREATE TABLE IF NOT EXISTS users (
    userid INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(255) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL
);

USE blogDB;
CREATE TABLE IF NOT EXISTS users (
    userid INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(255) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS blog (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    title VARCHAR(255) NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(userid)
);

USE todo_db;
CREATE TABLE IF NOT EXISTS tasks (
    id INT AUTO_INCREMENT PRIMARY KEY,
    task VARCHAR(255) NOT NULL,
    user_id INT NOT NULL,
    INDEX idx_tasks_user_id (user_id)
);

USE image_app;
CREATE TABLE IF NOT EXISTS images (
    id INT AUTO_INCREMENT PRIMARY KEY,
    filename VARCHAR(255) NOT NULL,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    user_id INT NOT NULL,
    INDEX idx_images_user_id (user_id)
);
EXIT;
```

The login code accepts either `userid` (the schema above) or `id` as the auth table's integer primary-key column, so existing installations using `id` do not need to rename it.

For an existing installation, add nullable ownership columns to preserve existing rows:

```sql
ALTER TABLE todo_db.tasks ADD COLUMN user_id INT NULL;
ALTER TABLE image_app.images ADD COLUMN user_id INT NULL;
CREATE INDEX idx_tasks_user_id ON todo_db.tasks (user_id);
CREATE INDEX idx_images_user_id ON image_app.images (user_id);
```

Rows with no `user_id` are legacy data and are not shown to users; assign them to the correct account only if their ownership is known. Back up existing uploaded files before moving them from `static/uploads` into `instance/uploads`. New uploads are stored outside the public static directory.

## 6. Optional environment variables

The app includes defaults for the local MySQL setup. Override values only when needed. Generate and retain a private `SECRET_KEY` for deployments that need sessions to survive process restarts:

```bash
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
export DB_HOST=127.0.0.1
export DB_USER=flaskuser
export DB_PASSWORD=password123
export DB_NAME=flask_auth

export BLOG_DB_HOST=127.0.0.1
export BLOG_DB_USER=flaskuser
export BLOG_DB_PASSWORD=password123
export BLOG_DB_NAME=blogDB

export TODO_DB_HOST=127.0.0.1
export TODO_DB_USER=flaskuser
export TODO_DB_PASSWORD=password123
export TODO_DB_NAME=todo_db

export IMAGE_DB_HOST=127.0.0.1
export IMAGE_DB_USER=flaskuser
export IMAGE_DB_PASSWORD=password123
export IMAGE_DB_NAME=image_app

export SESSION_COOKIE_SECURE=0
export FLASK_DEBUG=0
```

Set `SESSION_COOKIE_SECURE=1` when serving the app over HTTPS.

## 7. Run the app

```bash
python app.py
```

Open:

- Home: `http://127.0.0.1:5000/`
- Login: `http://127.0.0.1:5000/auth/login`
- Todo: `http://127.0.0.1:5000/todo/`
- Blog: `http://127.0.0.1:5000/blog/`
- Image uploader: `http://127.0.0.1:5000/image/`

Press `Ctrl+C` to stop the server.

## 8. Run the app step by step

After setup and MySQL are complete, run these commands from the project folder:

```bash
cd /workspaces/ET721_project_student_app
source virtual/bin/activate
sudo service mysql start
python app.py
```

Do not close the terminal while the app is running. When startup succeeds, open the local address printed in the terminal. The default address is:

```text
http://127.0.0.1:5000/
```

To run with the project virtual-environment Python without activating it first:

```bash
sudo service mysql start
virtual/bin/python app.py
```

For development reloads, enable debug mode:

```bash
export FLASK_DEBUG=1
python app.py
```

Verify the app in a browser:

- `http://127.0.0.1:5000/`
- `http://127.0.0.1:5000/auth/login`
- `http://127.0.0.1:5000/todo/`
- `http://127.0.0.1:5000/blog/`
- `http://127.0.0.1:5000/image/`

## 9. Stop the app

Press `Ctrl+C` in the terminal running `python app.py`.
