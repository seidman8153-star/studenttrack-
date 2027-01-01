import os
from functools import wraps
 
from dotenv import load_dotenv
from flask import Flask, render_template, request, jsonify, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import mlcore
load_dotenv()
 
app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-change-me")
db_url = os.environ.get("DATABASE_URL", "sqlite:///studenttrack.db")
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql://", 1)
app.config["SQLALCHEMY_DATABASE_URI"] = db_url
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
db = SQLAlchemy(app)
 
 
# ---------- Models ----------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    students = db.relationship("Student", backref="owner", lazy=True)
 
 
class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(60), nullable=False)
    hours = db.Column(db.Float, nullable=False)
    attendance = db.Column(db.Float, nullable=False)
    previous = db.Column(db.Float, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
 
    def status(self):
        if self.attendance < 75 or self.previous < 50:
            return "At risk"
        return "On track"
 
    def to_dict(self):
        return {"id": self.id, "name": self.name, "hours": self.hours,
                "attendance": self.attendance, "previous": self.previous,
                "status": self.status()}
 
 
with app.app_context():
    db.create_all()
 
 
# ---------- Helpers ----------
def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return jsonify(error="Login required"), 401
        return view(*args, **kwargs)
    return wrapped
 
 
def get_my_student(student_id):
    student = db.session.get(Student, student_id)
    if student is None or student.user_id != session["user_id"]:
        return None
    return student
 
 
def parse_student(data):
    """Validate the JSON body. Returns (values, error_message)."""
    name = str(data.get("name", "")).strip()
    try:
        hours = float(data.get("hours"))
        attendance = float(data.get("attendance"))
        previous = float(data.get("previous"))
    except (TypeError, ValueError):
        return None, "Hours, attendance and previous score must be numbers"
    if not name or len(name) > 60:
        return None, "Name is required (max 60 characters)"
    if not (0 <= hours <= 60 and 0 <= attendance <= 100
            and 0 <= previous <= 100):
        return None, "Values are out of range"
    return {"name": name, "hours": hours,
            "attendance": attendance, "previous": previous}, None
 
 
# ---------- Page ----------
@app.route("/")
def home():
    return render_template("index.html")
 
 
# ---------- Auth API ----------
@app.post("/api/register")
def register():
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip()
    password = str(data.get("password", ""))
    if len(username) < 3 or len(password) < 6:
        return jsonify(error="Username min 3, password min 6 characters"), 400
    if User.query.filter_by(username=username).first():
        return jsonify(error="Username already taken"), 409
    user = User(username=username,
                password_hash=generate_password_hash(password))
    db.session.add(user)
    db.session.commit()
    session["user_id"] = user.id
    return jsonify(username=user.username), 201
 
 
@app.post("/api/login")
def login():
    data = request.get_json(silent=True) or {}
    user = User.query.filter_by(username=str(data.get("username", ""))).first()
    if not user or not check_password_hash(
            user.password_hash, str(data.get("password", ""))):
        return jsonify(error="Wrong username or password"), 401
    session["user_id"] = user.id
    return jsonify(username=user.username)
 
 
@app.post("/api/logout")
def logout():
    session.clear()
    return jsonify(ok=True)
 
 
@app.get("/api/me")
@login_required
def me():
    user = db.session.get(User, session["user_id"])
    return jsonify(username=user.username)
 
 
# ---------- Students API ----------
@app.get("/api/students")
@login_required
def list_students():
    rows = (Student.query.filter_by(user_id=session["user_id"])
            .order_by(Student.id.desc()).all())
    return jsonify([s.to_dict() for s in rows])
 
 
@app.post("/api/students")
@login_required
def create_student():
    values, error = parse_student(request.get_json(silent=True) or {})
    if error:
        return jsonify(error=error), 400
    student = Student(user_id=session["user_id"], **values)
    db.session.add(student)
    db.session.commit()
    return jsonify(student.to_dict()), 201
 
 
@app.delete("/api/students/<int:student_id>")
@login_required
def delete_student(student_id):
    student = get_my_student(student_id)
    if student is None:
        return jsonify(error="Student not found"), 404
    db.session.delete(student)
    db.session.commit()
    return "", 204
 
 # ---------- Machine learning ----------
@app.get("/api/students/<int:student_id>/predict")
@login_required
def predict(student_id):
    student = get_my_student(student_id)
    if student is None:
        return jsonify(error="Student not found"), 404
    chance = mlcore.pass_chance(
        student.hours, student.attendance, student.previous)
    if chance is None:
        return jsonify(error="Model not found. Run: flask --app app train"), 503
    return jsonify(pass_chance=chance, risk=mlcore.risk_level(chance))
 
 
@app.cli.command("train")
def train_command():
    """Train the ML model. Run: flask --app app train"""
    accuracy = mlcore.train_and_save()
    print(f"Model trained. Test accuracy: {accuracy:.0%}")

@app.route("/api/health", methods=["GET"])
def health_check():
  return jsonify({"status": "ok", "service": "StudentTrack Flask API"}), 200
 @app.route("/api/students/<int:student_id>", methods=["PATCH"])
def update_student(student_id):
    student = get_my_student(student_id)
    if student is None:
        return jsonify(error="Student not found"), 404

    data = request.get_json(silent=True) or {}
    if "hours" in data:
        student.hours = float(data["hours"])
    if "attendance" in data:
        student.attendance = float(data["attendance"])
     if "previous" in data:
        student.previous = float(data["previous"])

    db.session.commit()
    return jsonify(
        id=student.id,
        hours=student.hours,
        attendance=student.attendance,
        previous=student.previous,
    ), 200 
if __name__ == "__main__":
    app.run(debug=True)
