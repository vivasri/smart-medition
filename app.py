from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
from datetime import datetime
import os
import requests
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "fallback_secret")

DATABASE = "database.db"


# ---------------- DATABASE INIT ----------------
def init_db():
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()

    # Users table
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT
        )
    """)

    # Medication table
    c.execute("""
        CREATE TABLE IF NOT EXISTS medication (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            dose_time TEXT,
            taken INTEGER DEFAULT 0,
            date TEXT
        )
    """)

    conn.commit()
    conn.close()


init_db()


# ---------------- LOGIN ----------------
@app.route("/", methods=["GET", "POST"])
def login():
    error = None

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect(DATABASE)
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
        user = c.fetchone()
        conn.close()

        if user:
            session["user"] = username
            return redirect(url_for("dashboard"))
        else:
            error = "Invalid username or password"

    return render_template("login.html", error=error)


# ---------------- SIGNUP ----------------
@app.route("/signup", methods=["GET", "POST"])
def signup():
    error = None

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        try:
            conn = sqlite3.connect(DATABASE)
            c = conn.cursor()
            c.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
            conn.commit()
            conn.close()
            return redirect(url_for("login"))
        except:
            error = "Username already exists"

    return render_template("signup.html", error=error)


# ---------------- DASHBOARD ----------------
@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():
    if "user" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()

    if request.method == "POST":
        name = request.form["name"]
        dose_time = request.form["dose_time"]
        today = datetime.now().strftime("%Y-%m-%d")

        c.execute("INSERT INTO medication (name, dose_time, date) VALUES (?, ?, ?)",
                  (name, dose_time, today))
        conn.commit()

    c.execute("SELECT * FROM medication")
    meds = c.fetchall()
    conn.close()

    return render_template("index.html", meds=meds)


# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect(url_for("login"))


@app.route("/taken/<int:id>")
def taken(id):
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    c.execute("UPDATE medication SET taken = 1 WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return redirect(url_for("dashboard"))


@app.route("/delete/<int:id>")
def delete(id):
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    c.execute("DELETE FROM medication WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return redirect(url_for("dashboard"))


# ---------------- FREE AI CHATBOT ----------------
HF_TOKEN = os.getenv("HF_TOKEN")
MODEL = "bigscience/bloom-560m"


@app.route("/chat", methods=["POST"])
def chat():
    user_message = request.json.get("message")

    headers = {
        "Authorization": f"Bearer {HF_TOKEN}",
        "Content-Type": "application/json",
    }

    payload = {
        "inputs": user_message,
        "parameters": {"max_new_tokens": 60},
    }

    try:
        response = requests.post(
            f"https://api-inference.huggingface.co/models/{MODEL}",
            headers=headers,
            json=payload,
            timeout=30,
        )

        data = response.json()

        if isinstance(data, list):
            reply = data[0]["generated_text"]
        else:
            reply = "AI is loading… please try again."

    except Exception:
        reply = "Error connecting to AI service."

    return {"reply": reply}


if __name__ == "__main__":
    app.run(debug=True)
