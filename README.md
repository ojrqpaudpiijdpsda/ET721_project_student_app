# ET721 Project Student App

# STRUCTURE

The structure of the project is a static folder, a templates folder, and the app.py

The static folder holds the javascript scripts for all the actions you can do, as well as the css file which is the style of the app

The Templates folder, holds all the as the folder states, the templates for all the apps, so every route you see the template from those html files, every html file is connected to the css so every page should have the same style

app.py holds all the routes and connections, so when you run it, itll connect first to the home route, which is the start, in there you can click on the different functions and itll show the templates, it will then send the data back to the javascript scripts from the static folder into the database, which then saves your data into the datbase so the next time you log in, itll all be there.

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
python -m pip install flask flask-sqlalchemy mysql-connector-python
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
    task VARCHAR(255) NOT NULL
);

USE image_app;
CREATE TABLE IF NOT EXISTS images (
    id INT AUTO_INCREMENT PRIMARY KEY,
    filename VARCHAR(255) NOT NULL,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
EXIT;
```

## 6. Optional environment variables

The app includes defaults for the included MySQL setup. Override values only when needed:

```bash
export DB_HOST=127.0.0.1
export DB_USER=flaskuser
export DB_PASSWORD=password123
export DB_NAME=flask_auth
export SECRET_KEY=change-this-secret-key

export IMAGE_DB_HOST=127.0.0.1
export IMAGE_DB_USER=flaskuser
export IMAGE_DB_PASSWORD=password123
export IMAGE_DB_NAME=image_app

export FLASK_DEBUG=0
```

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
