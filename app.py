from flask import Flask, render_template_string, request, redirect, url_for, send_file
import sqlite3
import pandas as pd
import os
from datetime import datetime

app = Flask(__name__)

DB_PATH = "/var/data/breakdowns.db"
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

# Initialize database
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS breakdowns (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    machine_no TEXT,
                    issue_detail TEXT,
                    start_time TEXT,
                    informed_to TEXT,
                    end_time TEXT,
                    corrective_action TEXT,
                    remarks TEXT
                )''')
    conn.commit()
    conn.close()

init_db()

# Home page with forms and dashboard
@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        if "report" in request.form:
            machine_no = request.form["machine_no"]
            issue_detail = request.form["issue_detail"]
            start_time = request.form["start_time"]
            informed_to = request.form["informed_to"]

            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute("INSERT INTO breakdowns (machine_no, issue_detail, start_time, informed_to) VALUES (?, ?, ?, ?)",
                      (machine_no, issue_detail, start_time, informed_to))
            conn.commit()
            conn.close()
        
        elif "close" in request.form:
            bid = request.form["id"]
            end_time = request.form["end_time"]
            corrective_action = request.form["corrective_action"]
            remarks = request.form["remarks"]

            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute("UPDATE breakdowns SET end_time=?, corrective_action=?, remarks=? WHERE id=?",
                      (end_time, corrective_action, remarks, bid))
            conn.commit()
            conn.close()

        return redirect(url_for("index"))

    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM breakdowns", conn)
    conn.close()

    # Calculate total time
    if not df.empty:
        df["Total Time (min)"] = df.apply(
            lambda row: (datetime.fromisoformat(row["end_time"]) - datetime.fromisoformat(row["start_time"])).total_seconds()/60
            if row["end_time"] else None, axis=1)

    # HTML Template
    html = """
    <html>
    <head>
        <title>Breakdown Reporting System</title>
    </head>
    <body style="font-family: Arial; margin: 20px;">
        <h1>Breakdown Reporting System</h1>
        
        <h2>Report Breakdown (Operator)</h2>
        <form method="post">
            Machine No: <input type="text" name="machine_no" required><br><br>
            Issue Detail: <input type="text" name="issue_detail" required><br><br>
            Start Time: <input type="datetime-local" name="start_time" required><br><br>
            Informed To: <input type="text" name="informed_to" required><br><br>
            <button type="submit" name="report">Report Breakdown</button>
        </form>
        
        <h2>Close Breakdown (Technician)</h2>
        <form method="post">
            Breakdown ID: <input type="number" name="id" required><br><br>
            End Time: <input type="datetime-local" name="end_time" required><br><br>
            Corrective Action: <input type="text" name="corrective_action" required><br><br>
            Remarks: <input type="text" name="remarks"><br><br>
            <button type="submit" name="close">Close Breakdown</button>
        </form>

        <h2>Dashboard</h2>
        {{ table|safe }}

        <h2>Download Data</h2>
        <a href="/download_csv"><button>⬇️ Download CSV</button></a>
        <a href="/download_excel"><button>⬇️ Download Excel</button></a>
    </body>
    </html>
    """

    return render_template_string(html, table=df.to_html(index=False))

# CSV download route
@app.route("/download_csv")
def download_csv():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM breakdowns", conn)
    conn.close()
    file_path = "/var/data/breakdown_export.csv"
    df.to_csv(file_path, index=False)
    return send_file(file_path, as_attachment=True)

# Excel download route
@app.route("/download_excel")
def download_excel():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM breakdowns", conn)
    conn.close()
    file_path = "/var/data/breakdown_export.xlsx"
    df.to_excel(file_path, index=False)
    return send_file(file_path, as_attachment=True)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
