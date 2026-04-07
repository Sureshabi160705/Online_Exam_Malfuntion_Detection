from flask import Flask, render_template, request, redirect, session, Response, url_for, jsonify
from pymongo import MongoClient
from proctor import (
    start_camera_service,
    stop_camera_service,
    set_current_user,
    clear_current_user,
    get_frame_bytes,
)
from proctor import camera_service
from proctor import detect_faces_in_image_bytes
import gridfs
from bson.objectid import ObjectId
from datetime import datetime
import time

app = Flask(__name__)
app.secret_key = "secure_exam_key"

client = MongoClient("mongodb://localhost:27017/")
db = client["online_exam"]

QUESTIONS = [
    ("What is the correct file extension for Python files?", "C"),
    ("Which defines a block of code in Python?", "B"),
    ("Which keyword defines a function?", "B"),
    ("Single-line comment symbol?", "C"),
    ("Mutable data type?", "C"),
    ("type(3.14)?", "B"),
    ("Function to get length?", "C"),
    ("Correct print syntax?", "B"),
    ("Exponentiation operator?", "B"),
    ("What is PEP 8?", "C")
]

@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = db.users.find_one({
            "username": request.form["username"],
            "password": request.form["password"]
        })
        if user:
            session["user"] = user["username"]
            return redirect("/exam")
    return render_template("login.html")

@app.route("/exam", methods=["GET", "POST"])
def exam():
    if "user" not in session:
        return redirect("/")

    username = session["user"]
    # ensure camera service running and set current user
    start_camera_service()
    set_current_user(username)

    # initialize answers storage in session
    if "answers" not in session:
        session["answers"] = {}

    # determine question index
    idx = int(request.args.get("q", 0))
    idx = max(0, min(idx, len(QUESTIONS) - 1))

    if request.method == "POST":
        action = request.form.get("action")
        choice = request.form.get("choice")
        # save answer
        if choice is not None:
            answers = session.get("answers", {})
            answers[str(idx)] = choice
            session["answers"] = answers

        if action == "next":
            next_idx = min(len(QUESTIONS) - 1, idx + 1)
            return redirect(url_for("exam") + f"?q={next_idx}")
        elif action == "prev":
            prev_idx = max(0, idx - 1)
            return redirect(url_for("exam") + f"?q={prev_idx}")
        elif action == "submit":
            # finalize: compute score
            answers = session.get("answers", {})
            score = 0
            for i, q in enumerate(QUESTIONS):
                if answers.get(str(i)) == q[1]:
                    score += 1

            # check for any cheating records for this user
            recent_cheat = db.exam_results.find_one({"username": username, "cheating_status": "Cheating"})
            if recent_cheat:
                # clear user session and camera assignment
                clear_current_user()
                session.clear()
                return redirect("/cheated")

            result = "Pass" if score >= 5 else "Fail"
            db.exam_results.insert_one({
                "username": username,
                "score": score,
                "result": result,
                "cheating_status": "No Cheating",
                "timestamp": datetime.utcnow() if 'datetime' in globals() else None
            })

            # cleanup
            clear_current_user()
            session.clear()
            return redirect("/result")

    question, _ = QUESTIONS[idx]
    selected = session.get("answers", {}).get(str(idx))
    return render_template("exam.html", question=question, index=idx, total=len(QUESTIONS), selected=selected)


@app.route("/cheated")
def cheated():
    return render_template("cheated.html")

@app.route("/result")
def result():
    return render_template("result.html")


@app.route('/video_feed')
def video_feed():
    def gen():
        while True:
            frame = get_frame_bytes()
            if frame:
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
            else:
                time.sleep(0.1)

    return Response(gen(), mimetype='multipart/x-mixed-replace; boundary=frame')


@app.route('/check_cheat')
def check_cheat():
    if 'user' not in session:
        return jsonify({'cheat': False})
    username = session['user']
    found = db.exam_results.find_one({'username': username, 'cheating_status': 'Cheating'})
    return jsonify({'cheat': bool(found)})


@app.route('/camera_status')
def camera_status():
    status = camera_service.get_status()
    return jsonify(status)


@app.route('/upload_frame', methods=['POST'])
def upload_frame():
    """Accepts a webcam snapshot from the browser (multipart/form-data file field 'image').
    Runs face detection and returns JSON {cheating: bool, faces: int}.
    """
    if 'user' not in session:
        return jsonify({'error': 'not_logged_in'}), 401

    f = request.files.get('image')
    if not f:
        return jsonify({'error': 'no_file'}), 400

    img_bytes = f.read()
    result = detect_faces_in_image_bytes(session['user'], img_bytes)
    # If detected cheating, client will be redirected via poll or immediate response
    return jsonify(result)


@app.route('/admin_evidence')
def admin_evidence():
    # require admin
    if 'user' not in session or session.get('user') != 'admin':
        return redirect('/')

    # fetch cheating records with gridfs ids
    docs = list(db.exam_results.find({'cheating_status': 'Cheating'}).sort('timestamp', -1))
    # group by username for quick links
    users = sorted(list({d.get('username') for d in docs if d.get('username')}))
    return render_template('admin_evidence.html', docs=docs, users=users)


@app.route('/admin_evidence/<username>')
def admin_evidence_user(username):
    # require admin
    if 'user' not in session or session.get('user') != 'admin':
        return redirect('/')

    docs = list(db.exam_results.find({'username': username, 'cheating_status': 'Cheating'}).sort('timestamp', -1))
    return render_template('admin_user_evidence.html', username=username, docs=docs)


@app.route('/evidence/<id>')
def evidence(id):
    # serve image stored in GridFS by id
    try:
        fs = gridfs.GridFS(db)
        grid_id = ObjectId(id)
        gf = fs.get(grid_id)
        data = gf.read()
        return Response(data, mimetype=gf.content_type or 'image/jpeg')
    except Exception as e:
        return f'Error retrieving evidence: {e}', 404

if __name__ == "__main__":
    app.run(debug=True)
