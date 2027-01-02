
# StudentTrack — Student Progress & Pass Prediction

A full-stack Flask + PostgreSQL + Machine Learning web application that tracks student study progress and predicts pass probability and risk level.

- Live App: https://studenttrack-0ayh.onrender.com
- Health Check: https://studenttrack-0ayh.onrender.com/api/health
- Current Release: v1.0

---

## Features

- User Authentication: Register, login, and logout with hashed passwords (Werkzeug).
- Student Management (CRUD): Add, view, update (PATCH), and delete student records per user.
- ML Pass Prediction: Predicts student pass probability (%) and risk level (Low / Medium / High risk) using study hours, attendance %, and previous score.
- Cloud Database: Connected to PostgreSQL on Render.

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /api/health | Health check (status: ok) |
| GET | /api/students | List logged-in user's students |
| POST | /api/students | Add a new student |
| PATCH | /api/students/<id> | Update student hours, attendance, or previous score |
| DELETE | /api/students/<id> | Delete a student record |

---

## Tech Stack

- Backend: Python, Flask, Flask-SQLAlchemy
- Database: PostgreSQL (Render)
- Machine Learning: scikit-learn
- Deployment: Render (Gunicorn)
