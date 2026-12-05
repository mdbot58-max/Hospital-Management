import os
from datetime import date
from functools import wraps
import mysql.connector
from mysql.connector import Error
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-development-secret-before-deployment")
app.config["WTF_CSRF_ENABLED"] = True
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["PERMANENT_SESSION_LIFETIME"] = 3600
csrf = CSRFProtect(app)

DB = dict(
    host=os.environ.get("DB_HOST", "localhost"),
    port=int(os.environ.get("DB_PORT", "3306")),
    user=os.environ.get("DB_USER", "root"),
    password=os.environ.get("DB_PASSWORD", "root"),
    database=os.environ.get("DB_NAME", "hospitaldb"),
)

DOCTORS = [
    {"name": "Dr. Kumar", "specialty": "Cardiology"},
    {"name": "Dr. Priya", "specialty": "General Medicine"},
    {"name": "Dr. Arun", "specialty": "Orthopedics"},
    {"name": "Dr. Meena", "specialty": "Pediatrics"},
]


def connection(with_database=True):
    config = DB.copy()
    if not with_database:
        config.pop("database", None)
    return mysql.connector.connect(**config)


def initialize_database(create_db=False):
    if create_db:
        db = connection(False)
        cur = db.cursor()
        try:
            cur.execute(
                f"CREATE DATABASE IF NOT EXISTS `{DB['database']}` CHARACTER SET utf8mb4"
            )
            db.commit()
        finally:
            cur.close()
            db.close()

    db = connection(True)
    cur = db.cursor()
    try:
        cur.execute("""CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(80) NOT NULL UNIQUE,
            password_hash VARCHAR(255) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""")
        cur.execute("""CREATE TABLE IF NOT EXISTS patients (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(120) NOT NULL,
            age INT NOT NULL,
            gender VARCHAR(20) NOT NULL,
            phone VARCHAR(20) NOT NULL,
            disease VARCHAR(255) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""")
        cur.execute("""CREATE TABLE IF NOT EXISTS appointments (
            id INT AUTO_INCREMENT PRIMARY KEY,
            patient_id INT NOT NULL,
            doctor VARCHAR(120) NOT NULL,
            date DATE NOT NULL,
            time TIME NOT NULL,
            status VARCHAR(30) NOT NULL DEFAULT 'Scheduled',
            FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE
        )""")
        db.commit()
    finally:
        cur.close()
        db.close()


def query(sql, params=(), one=False):
    db = connection()
    cur = db.cursor(dictionary=True)
    try:
        cur.execute(sql, params)
        return cur.fetchone() if one else cur.fetchall()
    finally:
        cur.close()
        db.close()


def execute(sql, params=()):
    db = connection()
    cur = db.cursor()
    try:
        cur.execute(sql, params)
        db.commit()
        return cur.lastrowid
    except Exception:
        db.rollback()
        raise
    finally:
        cur.close()
        db.close()


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "error")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper


@app.route("/")
def home():
    return redirect(url_for("dashboard" if "user_id" in session else "login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if len(username) < 3 or len(password) < 8:
            flash("Username must have 3+ characters and password 8+ characters.", "error")
        elif query("SELECT id FROM users WHERE username=%s", (username,), one=True):
            flash("Username already exists.", "error")
        else:
            try:
                execute(
                    "INSERT INTO users(username,password_hash) VALUES(%s,%s)",
                    (username, generate_password_hash(password)),
                )
                flash("Account created. Please log in.", "success")
                return redirect(url_for("login"))
            except Error:
                flash("Could not create account.", "error")
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = query("SELECT * FROM users WHERE username=%s", (username,), one=True)
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session.permanent = True
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("dashboard"))
        flash("Invalid username or password.", "error")
    return render_template("login.html")


@app.route("/logout", methods=["POST"])
@login_required
def logout():
    session.clear()
    flash("Logged out successfully.", "success")
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    patient_count = query("SELECT COUNT(*) AS total FROM patients", one=True)["total"]
    appointment_count = query("SELECT COUNT(*) AS total FROM appointments", one=True)["total"]
    recent = query("SELECT * FROM patients ORDER BY id DESC LIMIT 5")
    return render_template(
        "dashboard.html",
        patient_count=patient_count,
        appointment_count=appointment_count,
        recent=recent,
        username=session["username"],
        doctor_count=len(DOCTORS),
    )


@app.route("/patients")
@login_required
def patients():
    term = request.args.get("search", "").strip()
    if term:
        records = query(
            "SELECT * FROM patients WHERE name LIKE %s OR phone LIKE %s ORDER BY id DESC",
            (f"%{term}%", f"%{term}%"),
        )
    else:
        records = query("SELECT * FROM patients ORDER BY id DESC")
    return render_template("patients.html", patients=records, search=term)


def patient_fields():
    name = request.form.get("name", "").strip()
    gender = request.form.get("gender", "").strip()
    phone = request.form.get("phone", "").strip()
    disease = request.form.get("disease", "").strip()
    try:
        age = int(request.form.get("age", ""))
    except ValueError:
        age = -1
    if not name or not phone or not disease or not 0 <= age <= 125 or gender not in ("Male", "Female", "Other"):
        raise ValueError("Enter valid patient details in every field.")
    return name, age, gender, phone, disease


@app.route("/add_patient", methods=["GET", "POST"])
@login_required
def add_patient():
    if request.method == "POST":
        try:
            execute(
                "INSERT INTO patients(name,age,gender,phone,disease) VALUES(%s,%s,%s,%s,%s)",
                patient_fields(),
            )
            flash("Patient added successfully.", "success")
            return redirect(url_for("patients"))
        except ValueError as exc:
            flash(str(exc), "error")
    return render_template("add_patient.html")


@app.route("/patient_details/<int:id>")
@login_required
def patient_details(id):
    patient = query("SELECT * FROM patients WHERE id=%s", (id,), one=True)
    if patient is None:
        abort(404)
    return render_template("patient_details.html", patient=patient)


@app.route("/edit_patient/<int:id>", methods=["GET", "POST"])
@login_required
def edit_patient(id):
    patient = query("SELECT * FROM patients WHERE id=%s", (id,), one=True)
    if patient is None:
        abort(404)
    if request.method == "POST":
        try:
            values = patient_fields()
            execute(
                """UPDATE patients SET name=%s,age=%s,gender=%s,phone=%s,disease=%s
                   WHERE id=%s""",
                (*values, id),
            )
            flash("Patient updated successfully.", "success")
            return redirect(url_for("patients"))
        except ValueError as exc:
            flash(str(exc), "error")
    return render_template("edit_patient.html", patient=patient)


@app.route("/delete_patient/<int:id>", methods=["POST"])
@login_required
def delete_patient(id):
    execute("DELETE FROM patients WHERE id=%s", (id,))
    flash("Patient deleted. Related appointments were also removed.", "success")
    return redirect(url_for("patients"))


@app.route("/appointment", methods=["GET", "POST"])
@login_required
def appointment():
    patients_list = query("SELECT id,name FROM patients ORDER BY name")
    if request.method == "POST":
        try:
            patient_id = int(request.form.get("patient_id", ""))
            doctor = request.form.get("doctor", "")
            appt_date = request.form.get("date", "")
            appt_time = request.form.get("time", "")
            if not query("SELECT id FROM patients WHERE id=%s", (patient_id,), one=True):
                raise ValueError("Select a valid patient.")
            if doctor not in [d["name"] for d in DOCTORS]:
                raise ValueError("Select a valid doctor.")
            if date.fromisoformat(appt_date) < date.today():
                raise ValueError("Appointment date cannot be in the past.")
            if not appt_time or len(appt_time) != 5:
                raise ValueError("Choose an appointment time.")
            execute(
                """INSERT INTO appointments(patient_id,doctor,date,time)
                   VALUES(%s,%s,%s,%s)""",
                (patient_id, doctor, appt_date, appt_time),
            )
            flash("Appointment booked.", "success")
            return redirect(url_for("appointments"))
        except (ValueError, Error) as exc:
            flash(f"Could not book appointment: {exc}", "error")
    return render_template(
        "appointment.html",
        patients=patients_list,
        doctors=DOCTORS,
        today=date.today().isoformat(),
    )


@app.route("/appointments")
@login_required
def appointments():
    records = query(
        """SELECT a.*,p.name AS patient_name FROM appointments a
           JOIN patients p ON p.id=a.patient_id
           ORDER BY a.date DESC,a.time DESC"""
    )
    return render_template("appointments.html", appointments=records)


@app.route("/delete_appointment/<int:id>", methods=["POST"])
@login_required
def delete_appointment(id):
    execute("DELETE FROM appointments WHERE id=%s", (id,))
    flash("Appointment removed.", "success")
    return redirect(url_for("appointments"))


@app.route("/about")
@login_required
def about():
    return render_template("about.html")


@app.route("/services")
@login_required
def services():
    return render_template("services.html")


@app.route("/doctors")
@login_required
def doctors():
    return render_template("doctors.html", doctors=DOCTORS)


@app.route("/profile")
@login_required
def profile():
    return render_template("profile.html", username=session["username"])


@app.route("/contact", methods=["GET", "POST"])
@login_required
def contact():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        message = request.form.get("message", "").strip()
        if name and message:
            flash("Demo message received on this page; it was not sent or stored.", "success")
            return redirect(url_for("contact"))
        flash("Enter your name and message.", "error")
    return render_template("contact.html")


@app.errorhandler(404)
def page_not_found(error):
    return render_template("404.html"), 404


try:
    initialize_database(create_db=False)
except Exception as exc:
    app.logger.warning("Database initialization skipped/failed at startup: %s", exc)


if __name__ == "__main__":
    initialize_database(create_db=True)
    app.run(debug=True)
