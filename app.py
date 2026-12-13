import base64, hashlib, hmac, io, json, os, secrets, threading, time
import qrcode
from dotenv import load_dotenv
from flask import Flask, abort, jsonify, redirect, render_template, request, session
from werkzeug.middleware.proxy_fix import ProxyFix
import ai

load_dotenv()
app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)
app.secret_key = os.getenv("SECRET_KEY") or secrets.token_hex(16)
app.config["MAX_CONTENT_LENGTH"] = 15 * 1024 * 1024
RELEVANT, SAME, LIMIT = 0.55, 0.85, 3   # tune these using your own test data
lock = threading.RLock()
DB = json.load(open("data.json")) if os.path.exists("data.json") else {}

def save():
    with open("data.json", "w") as f:
        json.dump(DB, f)

def get(sid):
    return DB.get(sid) or abort(404)

def teacher(sid):
    if sid not in session.get("teach", []):
        abort(403)
    return get(sid)

def student(sid):
    uid = session.get("join", {}).get(sid)
    if not uid:
        abort(403)
    return get(sid), uid

def token(sid, step=0):
    msg = f"{sid}:{int(time.time() // 30) - step}".encode()
    return hmac.new(app.secret_key.encode(), msg, hashlib.sha256).hexdigest()[:16]

@app.get("/")
def home():
    return render_template("home.html")

@app.post("/create")
def create():
    topic = request.form.get("topic", "").strip()
    f = request.files.get("ppt")
    try:
        slides = ai.read_ppt(f.read()) if f and f.filename else []
    except Exception:
        return "Could not read that file. Upload a .pptx file.", 400
    topic = topic or next((s[:80] for s in slides if s), "")
    if not topic:
        return "Enter a topic or upload a PPT with text.", 400
    refs = [(topic, 0)] + [(f"{topic}: {s}", 0) for s in ai.subtopics(topic)]
    refs += [(s[:600], i) for i, s in enumerate(slides, 1) if s.strip()]
    vecs = ai.embed([r[0] for r in refs])
    sid = secrets.token_hex(3)
    old = DB.get((session.get("teach") or [""])[-1])
    carry = [dict(d, by="", check={}, quiz={}) for d in old["doubts"] if not d["off"] and not d.get("solved")] if old and request.form.get("carry") else []
    with lock:
        DB[sid] = {"topic": topic, "refs": [[v, r[1]] for v, r in zip(vecs, refs)],
                   "open_until": time.time() + 120, "students": [], "doubts": carry}
        save()
    session["teach"] = session.get("teach", []) + [sid]
    return redirect(f"/teacher/{sid}")

@app.get("/teacher/<sid>")
def dashboard(sid):
    return render_template("teacher.html", sid=sid, s=teacher(sid))

@app.get("/api/<sid>/qr")
def qr(sid):
    s = teacher(sid)
    url = f"{request.host_url}join/{sid}/{token(sid)}"
    buf = io.BytesIO()
    qrcode.make(url).save(buf, format="PNG")
    return jsonify(url=url, img=base64.b64encode(buf.getvalue()).decode(),
                   left=max(0, int(s["open_until"] - time.time())))

@app.post("/api/<sid>/open")
def reopen(sid):
    with lock:
        teacher(sid)["open_until"] = time.time() + 120
        save()
    return jsonify(ok=True)

@app.get("/join/<sid>/<t>")
def join(sid, t):
    s = get(sid)
    joined = session.get("join", {})
    if sid not in joined:
        fresh = any(hmac.compare_digest(t, token(sid, i)) for i in (0, 1))
        if not fresh or time.time() > s["open_until"]:
            return "This QR has expired or entry is closed. Ask your teacher.", 403
        joined[sid] = secrets.token_hex(8)
        session["join"] = joined
        with lock:
            s["students"].append(joined[sid])
            save()
    return redirect(f"/room/{sid}")

@app.get("/room/<sid>")
def room(sid):
    s, _ = student(sid)
    return render_template("student.html", sid=sid, s=s)

@app.post("/api/<sid>/ask")
def submit(sid):
    s, uid = student(sid)
    text = (request.json.get("text") or "").strip()[:300]
    if len(text) < 5:
        return jsonify(msg="Write a little more so your teacher understands.")
    v = ai.embed([text])[0]
    score, slide = max((ai.sim(v, r), n) for r, n in s["refs"])
    with lock:
        if sum(d["by"] == uid for d in s["doubts"]) >= LIMIT:
            return jsonify(msg=f"You have used all {LIMIT} doubts.")
        off = score < RELEVANT
        match = None if off else next((d for d in s["doubts"] if not d["off"] and ai.sim(v, d["vec"]) > SAME), None)
        if match:
            if uid not in match["votes"]:
                match["votes"].append(uid)
            msg = "Someone asked this too, so we added your vote."
        else:
            s["doubts"].append({"id": secrets.token_hex(4), "text": text, "vec": v, "by": uid,
                "votes": [uid], "off": off, "slide": slide, "answer": None, "shown": False, "check": {}, "quiz": {}, "solved": False})
            msg = "This looks off-topic. Your teacher can review it, or you can rephrase." if off else "Doubt sent."
        save()
    return jsonify(msg=msg)

@app.get("/api/<sid>/state")
def state(sid):
    boss = sid in session.get("teach", [])
    s, uid = (get(sid), None) if boss else student(sid)
    out = []
    with lock:
        for d in s["doubts"]:
            if not boss and d["off"]:
                continue
            c = list(d["check"].values())
            a, mine = d["answer"] if boss or d["shown"] else None, d.get("quiz", {}).get(uid)
            if a and a.get("quiz") and not boss and mine is None:
                a = dict(a, quiz={k: v for k, v in a["quiz"].items() if k != "answer"})
            picks = list(d.get("quiz", {}).values())
            out.append({"solved": d.get("solved", False), "mine": mine,
                "replies": [r["text"] for r in d.get("replies", [])],        
                "picks": [picks.count(i) for i in range(4)], "id": d["id"], "text": d["text"], "votes": len(d["votes"]), "off": d["off"],
                "slide": d["slide"], "voted": uid in d["votes"], "got": c.count(True), "stuck": c.count(False),
                "answer": a, "shown": d["shown"]})
    out.sort(key=lambda d: -d["votes"])
    return jsonify(doubts=out, joined=len(s["students"]))

@app.post("/api/<sid>/<did>/<action>")
def act(sid, did, action):
    is_teacher = action in ("explain", "show", "allow", "solve")
    s = teacher(sid) if is_teacher else student(sid)[0]
    uid = session.get("join", {}).get(sid)
    d = next((d for d in s["doubts"] if d["id"] == did), None) or abort(404)
    if action == "explain":
        try:
            answer = ai.explain(s["topic"], d["text"])
        except Exception as e:
            print("Explain failed:", e)
            return jsonify(msg="AI did not respond. Check your API key and try again."), 502
    with lock:
        if action == "explain":
            d["answer"], d["shown"], d["quiz"] = answer, False, {}
        elif action == "show":
            d["shown"] = bool(d["answer"])
        elif action == "solve":
            d["solved"] = not d.get("solved")
        elif action == "quiz" and d["shown"]:
            pick = (request.json or {}).get("pick")
            if pick in (0, 1, 2, 3):
                d.setdefault("quiz", {}).setdefault(uid, pick)
        elif action == "allow":
            d["off"] = False
        elif action == "vote" and uid not in d["votes"]:
            d["votes"].append(uid)
        elif action in ("got", "stuck"):
            d["check"][uid] = action == "got"
        save()
    return jsonify(ok=True)

@app.get("/study")
def study_page():
    return render_template("study.html")

@app.post("/api/study")
def study():
    question = request.form.get("question", "").strip()[:1000]
    f = request.files.get("pdf")
    try:
        chunks = ai.read_pdf(f.read()) if f and f.filename else []
        if f and f.filename and not chunks:
            return jsonify(msg="This PDF has no readable text. Scanned pages are not supported yet."), 400
        if not question and not chunks:
            return jsonify(msg="Type a question or add a PDF."), 400
        out = ai.study(question or "Explain the main ideas of these notes", chunks)
    except Exception as e:
        print("Study failed:", e)
        return jsonify(msg="Could not answer. Check the file and your API key."), 502
    out["picture"] = ai.find_image(out["image"]) if out.get("image") else None
    return jsonify(out)

@app.get("/notes/<sid>")
def notes(sid):
    s = get(sid) if sid in session.get("teach", []) else student(sid)[0]
    return render_template("notes.html", s=s, items=[d for d in s["doubts"] if d["shown"]])
@app.post("/api/<sid>/<did>/reply")
def reply(sid, did):
    s, uid = student(sid)
    d = next((d for d in s["doubts"] if d["id"] == did), None) or abort(404)
    text = (request.json.get("text") or "").strip()[:400]
    if d["by"] == uid:
        return jsonify(msg="This is your own doubt.")
    if len(text) < 10:
        return jsonify(msg="Write a fuller answer.")
    if any(r["by"] == uid for r in d.get("replies", [])):
        return jsonify(msg="You already answered this.")
    try:
        ok = ai.check_answer(s["topic"], d["text"], text)
    except Exception as e:
        print("Check failed:", e)
        return jsonify(msg="Could not check now. Try again.")
    if not ok:
        return jsonify(msg="AI could not accept this answer. Improve it and try again.")
    with lock:
        d.setdefault("replies", []).append({"by": uid, "text": text})
        save()
    return jsonify(ok=True, msg="Your answer is now visible.")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
