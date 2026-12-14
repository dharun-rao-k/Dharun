from flask import Flask, render_template, request, redirect
import sqlite3
from datetime import datetime

app = Flask(__name__)

# ---------- AI STYLE LOGIC ----------
def predict_category(text):
    text = text.lower()
    if "water" in text:
        return "Water"
    if "road" in text:
        return "Road"
    if "hostel" in text or "food" in text:
        return "Hostel"
    if "power" in text or "electric" in text:
        return "Electricity"
    return "General"

# ---------- LOGIN ----------
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        # In real app → validate credentials here
        return redirect("/dashboard")
    return render_template("login.html")

# ---------- DASHBOARD ----------
@app.route("/dashboard")
def dashboard():
    try:
        conn = sqlite3.connect("database.db")
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM complaints")
        total = cur.fetchone()[0]
    except sqlite3.Error as e:
        print(f"DB error in dashboard: {e}")  # ← in production → use logging
        total = 0
    finally:
        conn.close() if 'conn' in locals() else None

    return render_template("dashboard.html", total=total)

# ---------- COMPLAINT ----------
@app.route("/complaint", methods=["GET", "POST"])
def complaint():
    if request.method == "POST":
        issue = request.form.get("issue", "").strip()
        
        if not issue:
            # Could redirect back with error → for now just skip bad submissions
            return redirect("/complaint")

        category = predict_category(issue)

        try:
            conn = sqlite3.connect("database.db")
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO complaints (issue, category, status) VALUES (?, ?, ?)",
                (issue, category, "Pending")
            )
            conn.commit()
            submitted = True
        except sqlite3.Error as e:
            print(f"DB insert error: {e}")
            submitted = False
        finally:
            conn.close() if 'conn' in locals() else None

        # Using query param so JS can show toast (no flash → no session needed)
        if submitted:
            return redirect("/dashboard?submitted=1")
        else:
            return redirect("/complaint?error=1")   # optional: can show error in JS later

    return render_template("complaint.html")

# ---------- ADMIN ----------
@app.route("/admin")
def admin():
    try:
        conn = sqlite3.connect("database.db")
        cur = conn.cursor()
        cur.execute("SELECT * FROM complaints ORDER BY id DESC")  # newest first
        data = cur.fetchall()
    except sqlite3.Error as e:
        print(f"DB read error in admin: {e}")
        data = []
    finally:
        conn.close() if 'conn' in locals() else None

    return render_template("admin.html", complaints=data)

# ---------- STATUS UPDATE ----------
@app.route("/solve/<int:id>")
def solve(id):
    try:
        conn = sqlite3.connect("database.db")
        cur = conn.cursor()
        cur.execute(
            "UPDATE complaints SET status = 'Solved' WHERE id = ?",
            (id,)
        )
        if cur.rowcount == 0:
            print(f"No complaint found with id {id}")
        conn.commit()
        updated = True
    except sqlite3.Error as e:
        print(f"DB update error: {e}")
        updated = False
    finally:
        conn.close() if 'conn' in locals() else None

    if updated:
        return redirect("/admin?updated=1")
    else:
        return redirect("/admin?error=1")   # optional

if __name__ == "__main__":
    app.run(debug=True)