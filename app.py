import os
from urllib.parse import urlparse
import pg8000.native
from flask import Flask, request, render_template_string, redirect, url_for

app = Flask(__name__)

DATABASE_URL = os.environ.get("DATABASE_URL")

def get_db_connection():
    url = urlparse(DATABASE_URL)
    return pg8000.native.Connection(
        user=url.username,
        password=url.password,
        host=url.hostname,
        port=url.port or 5432,
        database=url.path.lstrip("/"),
        ssl_context=True
    )

def init_db():
    if not DATABASE_URL:
        return
    conn = get_db_connection()
    conn.run("""
        CREATE TABLE IF NOT EXISTS repair_requests (
            id SERIAL PRIMARY KEY,
            client_name VARCHAR(100) NOT NULL,
            device_model VARCHAR(100) NOT NULL,
            problem_desc TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    conn.close()

init_db()

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="uk">
<head>
    <meta charset="UTF-8">
    <title>Хмарний веб-застосунок Flask + PostgreSQL</title>
    <style>
        body { font-family: Arial, sans-serif; max-width: 800px; margin: 40px auto; padding: 0 20px; background: #f4f6f9; }
        .card { background: white; padding: 25px; border-radius: 8px; box-shadow: 0 2px 6px rgba(0,0,0,0.1); margin-bottom: 25px; }
        h2 { margin-top: 0; color: #2c3e50; }
        input, textarea { width: 100%; padding: 10px; margin: 8px 0 15px; border: 1px solid #ccc; border-radius: 4px; box-sizing: border-box; }
        button { background: #2980b9; color: white; border: none; padding: 12px 20px; border-radius: 4px; cursor: pointer; font-size: 16px; }
        button:hover { background: #1f6391; }
        table { width: 100%; border-collapse: collapse; margin-top: 10px; }
        th, td { border: 1px solid #ddd; padding: 10px; text-align: left; }
        th { background: #2980b9; color: white; }
    </style>
</head>
<body>
    <div class="card">
        <h2>Реєстрація заявки на сервісне обслуговування</h2>
        <form method="POST" action="/add">
            <label>Ім'я клієнта:</label>
            <input type="text" name="client_name" placeholder="Наприклад: Михайло Непийвода" required>
            
            <label>Модель пристрою:</label>
            <input type="text" name="device_model" placeholder="Наприклад: Lenovo Legion 5" required>
            
            <label>Опис несправності:</label>
            <textarea name="problem_desc" rows="3" placeholder="Опишіть проблему..." required></textarea>
            
            <button type="submit">Зберегти в хмарну БД</button>
        </form>
    </div>

    <div class="card">
        <h2>Збережені дані користувачів (PostgreSQL)</h2>
        <table>
            <tr>
                <th>ID</th>
                <th>Клієнт</th>
                <th>Пристрій</th>
                <th>Опис проблеми</th>
                <th>Дата створення</th>
            </tr>
            {% for row in records %}
            <tr>
                <td>{{ row[0] }}</td>
                <td>{{ row[1] }}</td>
                <td>{{ row[2] }}</td>
                <td>{{ row[3] }}</td>
                <td>{{ row[4].strftime('%Y-%m-%d %H:%M') }}</td>
            </tr>
            {% endfor %}
        </table>
    </div>
</body>
</html>
"""

@app.route("/", methods=["GET"])
def index():
    conn = get_db_connection()
    records = conn.run("SELECT id, client_name, device_model, problem_desc, created_at FROM repair_requests ORDER BY id DESC;")
    conn.close()
    return render_template_string(HTML_TEMPLATE, records=records)

@app.route("/add", methods=["POST"])
def add_record():
    client_name = request.form.get("client_name")
    device_model = request.form.get("device_model")
    problem_desc = request.form.get("problem_desc")

    conn = get_db_connection()
    conn.run(
        "INSERT INTO repair_requests (client_name, device_model, problem_desc) VALUES (:name, :model, :desc);",
        name=client_name, model=device_model, desc=problem_desc
    )
    conn.close()
    return redirect(url_for("index"))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
