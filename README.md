# Online Exam System

A beginner-friendly Flask-based online exam system with webcam proctoring and cheating detection.

## 🚀 Overview

This project provides a simple online exam interface where users can log in, answer multiple-choice questions, and have their webcam monitored for cheating behaviors using OpenCV face detection.

The system includes:
- User login and exam session management
- Question navigation with next/previous controls
- Answer submission and score calculation
- Proctoring logic that detects suspicious webcam behavior
- Admin evidence pages for reviewing cheating incidents

## 📁 Project Structure

- `app.py` — Main Flask application and exam routes
- `proctor.py` — Webcam service and cheating detection logic
- `haarcascade_frontalface_default.xml` — OpenCV face detection model
- `templates/` — HTML templates for pages
- `static/` — CSS for styling
- `questions.txt` — present in repo but current question set is hard-coded in `app.py`

## ✅ Prerequisites

- Python 3.9+ installed
- MongoDB running locally on `mongodb://localhost:27017/`
- A webcam connected for live proctoring

## 📦 Required Python packages

Install the following packages in your virtual environment:

```bash
pip install Flask pymongo opencv-python numpy
```

> Note: If you want a lightweight install without GUI support, you may try `opencv-python-headless`, but webcam support may require the normal `opencv-python` package.

## 🔧 Setup

1. Create and activate a virtual environment:

```bash
python -m venv .venv
.\.venv\Scripts\activate
```

2. Install dependencies:

```bash
pip install Flask pymongo opencv-python numpy
```

3. Start MongoDB locally:

- On Windows with MongoDB installed, run `mongod` or use the MongoDB service.

4. Add test users to the database.

The app expects users to already exist in MongoDB. You can create a user manually:

```python
from pymongo import MongoClient
client = MongoClient('mongodb://localhost:27017/')
db = client['online_exam']
db.users.insert_one({'username': 'student1', 'password': 'password123'})
```

For admin evidence pages, create an admin user:

```python
db.users.insert_one({'username': 'admin', 'password': 'adminpass'})
```

## ▶ Running the app

Run the Flask app:

```bash
python app.py
```

Then open your browser at:

```
http://127.0.0.1:5000/
```

## 🧠 How it works

### Login and exam flow
- Users log in via `login.html`
- After login, the app starts the webcam service and opens the exam page
- Questions are stored in `app.py` and displayed one at a time
- Answers are stored in the session until submission
- Score is calculated and the result page is shown

### Proctoring
- The browser streams webcam frames to the Flask backend
- `proctor.py` uses OpenCV face detection to inspect each image
- If suspicious behavior is detected, the app records a cheating incident in MongoDB and forces exam termination
- Evidence is saved to GridFS for later review

### Admin evidence
- The `/admin_evidence` route shows cheating reports
- Admin pages require the logged-in user to be `admin`
- Evidence images are served from MongoDB GridFS

## ✏️ Customization

- Update the question set directly in `app.py` inside the `QUESTIONS` list
- Replace or improve the webcam detection logic in `proctor.py`
- Adjust templates under `templates/` for UI changes
- Add user registration or stronger authentication if needed

## 💡 Notes for beginners

- This app uses Flask sessions to track the user and answers
- MongoDB is used to store users, exam results, and cheating evidence
- OpenCV is used for webcam image capture and face detection
- There is no built-in registration page, so users must be added manually to the database

## 🛠 Troubleshooting

- If the webcam does not start, verify your camera is connected and accessible
- If MongoDB is not available, the app will fail when trying to read/write data
- If the proctoring model fails, ensure `haarcascade_frontalface_default.xml` is present in the project root

## 📌 Summary

This repo is a good learning project for beginners who want to explore:
- Flask web applications
- Session-based exam flow
- MongoDB storage with `pymongo`
- Basic webcam proctoring with OpenCV

If you want, I can also add a `requirements.txt` file or improve the README with a quick start section. 🎉