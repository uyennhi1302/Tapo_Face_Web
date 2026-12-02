import csv
import hmac
import io
import json
import os
import secrets
import sqlite3
import threading
import time
from contextlib import contextmanager
from datetime import datetime
from functools import wraps
from pathlib import Path
from urllib.parse import quote

os.environ.setdefault("OPENCV_FFMPEG_CAPTURE_OPTIONS", "rtsp_transport;tcp")

import cv2
import faiss
import numpy as np
from flask import (
    Flask, Response, abort, flash, jsonify, redirect, render_template_string,
    request, session, url_for,
)
from insightface.app import FaceAnalysis
from werkzeug.security import check_password_hash, generate_password_hash


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)
CONFIG = json.loads((ROOT / "config.json").read_text(encoding="utf-8-sig"))
CAMERAS = CONFIG["cameras"]
THRESHOLD = float(CONFIG["threshold"])
COOLDOWN = int(CONFIG["cooldown_seconds"])

if len(CAMERAS) != 2 or CAMERAS[0]["ip"] == CAMERAS[1]["ip"]:
    raise ValueError("Hãy cấu hình hai camera có IP khác nhau.")

app = Flask(__name__)
key_file = DATA / "session.key"
if not key_file.exists():
    key_file.write_bytes(secrets.token_bytes(32))
app.secret_key = key_file.read_bytes()
app.config.update(MAX_CONTENT_LENGTH=24 * 1024 * 1024, SESSION_COOKIE_SAMESITE="Lax")


@contextmanager
def database():
    conn = sqlite3.connect(DATA / "attendance.db", timeout=20)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        with conn:
            yield conn
    finally:
        conn.close()


with database() as db:
    db.executescript("""
    PRAGMA journal_mode=WAL;
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL, role TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS employees(
        code TEXT PRIMARY KEY, name TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS faces(
        id INTEGER PRIMARY KEY, code TEXT NOT NULL REFERENCES employees(code)
        ON DELETE CASCADE, vector BLOB NOT NULL, photo BLOB NOT NULL
    );
    CREATE TABLE IF NOT EXISTS attendance(
        id INTEGER PRIMARY KEY, code TEXT NOT NULL, name TEXT NOT NULL,
        room TEXT NOT NULL, stamp INTEGER NOT NULL, score REAL NOT NULL,
        state TEXT NOT NULL, photo BLOB NOT NULL
    );
    CREATE INDEX IF NOT EXISTS attendance_lookup ON attendance(code,room,stamp);
    CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY, v TEXT NOT NULL);
    INSERT OR IGNORE INTO settings VALUES('mode','auto');
    """)


def current_user():
    with database() as db:
        return db.execute(
            "SELECT id,username,role FROM users WHERE id=?", (session.get("uid"),)
        ).fetchone()


def staff(admin=False):
    def decorate(fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            user = current_user()
            if not user:
                return redirect(url_for("login"))
            if admin and user["role"] != "Admin":
                abort(403)
            return fn(*args, **kwargs)
        return wrapped
    return decorate


@app.before_request
def protect_forms():
    session.setdefault("csrf", secrets.token_hex(24))
    if request.method == "POST":
        if not hmac.compare_digest(session["csrf"], request.form.get("csrf", "")):
            abort(400, "Phiên biểu mẫu đã hết hạn. Hãy tải lại trang.")


STYLE = """
<meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Điểm danh nhân viên</title>
<style>
:root{--navy:#102e56;--blue:#185bc0;--line:#d4e1ef}*{box-sizing:border-box}body{margin:0;background:#edf3fa;color:var(--navy);font:16px/1.55 'Segoe UI',Arial,sans-serif}main{width:min(1200px,96%);margin:auto;padding:20px 8px 64px}header{display:flex;align-items:center;justify-content:space-between;gap:18px;flex-wrap:wrap;background:linear-gradient(115deg,#102e56,#164f98);color:white;border-radius:18px;padding:24px clamp(18px,4vw,44px)}h1,h2,h3{line-height:1.25}h1{margin:0;font-size:clamp(23px,4vw,36px)}h2{margin:0 0 16px;font-size:22px}h3{margin-top:24px;font-size:17px}section{background:white;border:1px solid var(--line);border-radius:16px;padding:clamp(16px,3vw,30px);margin:16px 0;box-shadow:0 5px 22px #193d6710;scroll-margin-top:12px}nav{display:flex;gap:7px;flex-wrap:wrap;margin:16px 0}nav a{background:#dceaff;padding:7px 15px;border-radius:24px;text-decoration:none;font-weight:600}a{color:#124f9f}form{display:flex;align-items:center;flex-wrap:wrap;gap:8px}input,select,button{font:inherit;max-width:100%;border-radius:8px;padding:9px 12px}input,select{border:1px solid #adc3da;background:#fbfdff;color:var(--navy)}button{background:var(--blue);color:white;border:0;cursor:pointer;font-weight:600}button:hover{background:#104a9e}button[value=delete]{color:#94352b;background:#fff0eb}:focus-visible{outline:3px solid #42a4ff;outline-offset:2px}.inline{display:inline-flex;margin:4px 6px 4px 0}.cams{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;margin-top:18px}.cams article{overflow:hidden;background:#0c223e;color:white;border-radius:12px;padding:12px}.cams span{font-size:14px;color:#c8ddf9}.cams img,.feed{display:block;width:100%;aspect-ratio:16/9;object-fit:contain;background:#091c34;border-radius:8px;margin-top:8px}.feed{display:grid;place-items:center;color:#a3bfe0}.cams img:not([src]),.cams img[src]+.feed{display:none}section>div[id]{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:15px;margin-top:12px}th,td{text-align:left;padding:11px;border-bottom:1px solid var(--line)}th{background:#eaf2ff;color:#244d80}tr:hover td{background:#f7faff}.msg:not(:empty){background:#e2edff;border-left:4px solid var(--blue);padding:12px}main:has(form[action=""]) section,main:has(section:only-of-type):not(:has(header)) section{max-width:480px;margin:12vh auto;padding:32px}main:not(:has(header)) form{display:grid;margin-top:24px}@media(max-width:680px){.cams{grid-template-columns:1fr}header{padding:18px}td,th{padding:7px}}
</style>
"""
TOKEN = '<input type="hidden" name="csrf" value="{{session.csrf}}">'
MESSAGES = '{% for msg in get_flashed_messages() %}<p class="msg">{{msg}}</p>{% endfor %}'


def page(body, **values):
    return render_template_string(
        STYLE + "<main>" + MESSAGES + body.replace("@TOKEN", TOKEN) + "</main>",
        **values,
    )


def back(message):
    flash(message)
    return redirect(url_for("home"))


@app.route("/setup", methods=["GET", "POST"])
def setup():
    with database() as db:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT 1 FROM users LIMIT 1").fetchone():
            return redirect(url_for("login"))
        if request.method == "POST":
            name = request.form["username"].strip()
            password = request.form["password"]
            if name and len(password) >= 8:
                db.execute("INSERT INTO users(username,password,role) VALUES(?,?,?)",
                           (name, generate_password_hash(password), "Admin"))
                flash("Đã tạo Admin. Bạn có thể đăng nhập.")
                return redirect(url_for("login"))
            flash("Nhập tên tài khoản và mật khẩu ít nhất 8 ký tự.")
    return page("""<section><h1>Đăng ký Admin đầu tiên</h1>
    <form method=post>@TOKEN<input name=username placeholder="Tên tài khoản" required>
    <input type=password name=password minlength=8 placeholder="Mật khẩu" required>
    <button>Tạo Admin</button></form></section>""")


@app.route("/login", methods=["GET", "POST"])
def login():
    with database() as db:
        if not db.execute("SELECT 1 FROM users LIMIT 1").fetchone():
            return redirect(url_for("setup"))
        if request.method == "POST":
            user = db.execute("SELECT * FROM users WHERE username=?",
                              (request.form["username"].strip(),)).fetchone()
            if user and check_password_hash(user["password"], request.form["password"]):
                session.clear()
                session["uid"] = user["id"]
                return redirect(url_for("home"))
            flash("Tên đăng nhập hoặc mật khẩu chưa đúng.")
    return page("""<section><h1>Đăng nhập quản lý điểm danh</h1>
    <form method=post>@TOKEN<input name=username placeholder="Tên tài khoản" required>
    <input type=password name=password placeholder="Mật khẩu" required>
    <button>Đăng nhập</button></form></section>""")


@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


vision_lock = threading.RLock()
model = None
fallback_model = None
face_index = None
face_codes = []


def _load_engine(det_size, det_thresh=None):
    """Khởi tạo InsightFace theo kích thước dò mặt và ngưỡng tùy chọn."""
    engine = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"],
                          allowed_modules=["detection", "recognition"])
    kwargs = {"ctx_id": -1, "det_size": det_size}
    if det_thresh is not None:
        kwargs["det_thresh"] = det_thresh
    engine.prepare(**kwargs)
    return engine


def detect(image, fallback=False):
    global model, fallback_model
    with vision_lock:
        if model is None:
            model = _load_engine((640, 640))
        faces = model.get(image)
        if not faces and fallback:
            if fallback_model is None:
                fallback_model = _load_engine((320, 320), det_thresh=0.30)
            faces = fallback_model.get(image)
        return faces


def nearest(vector):
    global face_index, face_codes
    with vision_lock:
        if face_index is None:
            with database() as db:
                rows = db.execute("SELECT code,vector FROM faces ORDER BY id").fetchall()
            index = faiss.IndexFlatIP(len(vector))
            if rows:
                matrix = np.stack([np.frombuffer(r["vector"], np.float32) for r in rows])
                index.add(np.ascontiguousarray(matrix))
            face_codes = [r["code"] for r in rows]
            face_index = index
        if not face_codes:
            return None, None
        scores, ids = face_index.search(
            np.ascontiguousarray(vector.reshape(1, -1), dtype=np.float32), 1
        )
        return face_codes[int(ids[0, 0])], float(scores[0, 0])


def jpeg(image):
    ok, encoded = cv2.imencode(".jpg", image)
    if not ok:
        raise ValueError("Không thể mã hóa ảnh.")
    return encoded.tobytes()


def read_photo(upload):
    raw = np.frombuffer(upload.read(), np.uint8)
    if not raw.size:
        raise ValueError("File ảnh trống.")
    photo = cv2.imdecode(raw, cv2.IMREAD_COLOR)
    if photo is None:
        raise ValueError("Không đọc được ảnh. Hãy dùng JPG hoặc PNG.")
    faces = detect(photo, fallback=True)
    if len(faces) != 1:
        raise ValueError(f"Ảnh có {len(faces)} khuôn mặt. Cần đúng một khuôn mặt.")
    return photo, faces[0].normed_embedding.astype(np.float32)


@app.post("/employee")
@staff()
def employee():
    global face_index
    code = request.form["code"].strip()
    action = request.form["action"]
    name = request.form.get("name", "").strip()
    if not code or (action in ("add", "edit") and not name):
        return back("Hãy nhập mã và họ tên nhân viên.")
    with vision_lock, database() as db:
        if action == "add":
            try:
                db.execute("INSERT INTO employees VALUES(?,?)", (code, name))
            except sqlite3.IntegrityError:
                return back("Mã nhân viên đã tồn tại.")
        elif action == "edit":
            if not db.execute("UPDATE employees SET name=? WHERE code=?", (name, code)).rowcount:
                return back("Không tìm thấy nhân viên.")
        elif action == "delete":
            db.execute("DELETE FROM employees WHERE code=?", (code,))
            face_index = None
        else:
            abort(400)
    return back("Đã cập nhật danh sách nhân viên.")


@app.post("/faces")
@staff()
def enroll():
    global face_index
    code = request.form["code"].strip()
    samples = []
    for upload in request.files.getlist("photos"):
        try:
            photo, vector = read_photo(upload)
            samples.append((code, vector.tobytes(), jpeg(photo)))
        except ValueError as exc:
            return back(f"{upload.filename}: {exc} Chưa lưu đợt đăng ký này.")
    if not samples:
        return back("Hãy chọn ảnh đăng ký.")
    with vision_lock, database() as db:
        if not db.execute("SELECT 1 FROM employees WHERE code=?", (code,)).fetchone():
            return back("Hãy thêm nhân viên trước khi đăng ký ảnh.")
        db.executemany("INSERT INTO faces(code,vector,photo) VALUES(?,?,?)", samples)
        face_index = None
    return back(f"Đã lưu {len(samples)} ảnh và vector cho {code}.")


def record(code, score, room, evidence):
    now = int(time.time())
    with database() as db:
        db.execute("BEGIN IMMEDIATE")
        emp = db.execute("SELECT name FROM employees WHERE code=?", (code,)).fetchone()
        if not emp:
            return
        recent = db.execute("""
            SELECT room,stamp FROM attendance WHERE code=?
            ORDER BY stamp DESC,id DESC LIMIT 1
        """, (code,)).fetchone()
        if recent and recent["room"] == room and now - recent["stamp"] < COOLDOWN:
            return
        mode = db.execute("SELECT v FROM settings WHERE k='mode'").fetchone()[0]
        state = "Đã ghi nhận" if mode == "auto" else "Chờ duyệt"
        db.execute("""INSERT INTO attendance(code,name,room,stamp,score,state,photo)
                      VALUES(?,?,?,?,?,?,?)""",
                   (code, emp["name"], room, now, score, state, jpeg(evidence)))


camera_lock = threading.Lock()
workers = {}
frames = {}
camera_status = {i: "Chưa bật" for i in range(2)}


def camera_worker(i):
    cam = CAMERAS[i]
    user = quote(cam["username"], safe="")
    password = quote(cam["password"], safe="")
    address = f"rtsp://{user}:{password}@{cam['ip']}:554/{cam['stream']}"
    while True:
        capture = None
        try:
            camera_status[i] = "Đang kết nối"
            capture = cv2.VideoCapture(address, cv2.CAP_FFMPEG, [
                cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 5000,
                cv2.CAP_PROP_READ_TIMEOUT_MSEC, 5000,
            ])
            if not capture.isOpened():
                raise ValueError("Không mở được RTSP. Kiểm tra IP và tài khoản camera.")
            last_processed = 0
            while True:
                ok, frame = capture.read()
                if not ok:
                    raise ValueError("Mất luồng hình. Đang kết nối lại.")
                if time.monotonic() - last_processed < 0.4:
                    continue
                last_processed = time.monotonic()
                camera_status[i] = "Đang xử lý"
                for face in detect(frame.copy()):
                    code, score = nearest(face.normed_embedding)
                    x, y, right, bottom = map(int, face.bbox)
                    crop = frame[max(y, 0):max(bottom, 0), max(x, 0):max(right, 0)]
                    matched = code is not None and score >= THRESHOLD
                    label = f"{code} {score:.3f}" if matched else "Chua xac dinh"
                    if matched and crop.size:
                        record(code, score, cam["room"], crop)
                    color = (70, 190, 80) if matched else (30, 140, 240)
                    cv2.rectangle(frame, (x, y), (right, bottom), color, 2)
                    cv2.putText(frame, label, (max(x, 0), max(y - 8, 18)),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.65, color, 2)
                with camera_lock:
                    frames[i] = jpeg(frame)
                camera_status[i] = "Trực tuyến"
        except Exception as exc:
            camera_status[i] = str(exc).replace(address, "[RTSP]")
            with camera_lock:
                frames.pop(i, None)
        finally:
            if capture is not None:
                capture.release()
        time.sleep(3)


@app.post("/cameras/start")
@staff()
def start_cameras():
    with camera_lock:
        for i in range(2):
            if i not in workers or not workers[i].is_alive():
                worker = threading.Thread(target=camera_worker, args=(i,), daemon=True)
                workers[i] = worker
                worker.start()
    return back("Đã bật kết nối hai camera.")


@app.get("/frame/<int:i>")
@staff()
def frame_image(i):
    with camera_lock:
        data = frames.get(i)
    if data is None:
        abort(404)
    return Response(data, mimetype="image/jpeg", headers={"Cache-Control": "no-store"})


@app.post("/mode")
@staff()
def mode():
    value = request.form["mode"]
    if value not in ("auto", "review"):
        abort(400)
    with database() as db:
        db.execute("UPDATE settings SET v=? WHERE k='mode'", (value,))
    return back("Đã đổi chế độ điểm danh.")


@app.post("/review/<int:event>")
@staff()
def review(event):
    state = {"yes": "Đã ghi nhận", "no": "Từ chối"}.get(request.form["decision"])
    if state is None:
        abort(400)
    with database() as db:
        changed = db.execute("UPDATE attendance SET state=? WHERE id=? AND state='Chờ duyệt'",
                             (state, event)).rowcount
    return back("Đã lưu quyết định." if changed else "Bản ghi đã được xử lý.")


@app.get("/photo/<int:event>")
@staff()
def evidence(event):
    with database() as db:
        row = db.execute("SELECT photo FROM attendance WHERE id=?", (event,)).fetchone()
    if not row:
        abort(404)
    return Response(row["photo"], mimetype="image/jpeg",
                    headers={"Cache-Control": "private, no-store"})


@app.post("/accounts")
@staff(admin=True)
def accounts():
    name = request.form["username"].strip()
    role = request.form["role"]
    password = request.form.get("password", "")
    if not name or role not in ("Admin", "Quản lý"):
        abort(400)
    with database() as db:
        db.execute("BEGIN IMMEDIATE")
        old = db.execute("SELECT * FROM users WHERE username=?", (name,)).fetchone()
        if old is None:
            if len(password) < 8:
                return back("Tài khoản mới cần mật khẩu ít nhất 8 ký tự.")
            db.execute("INSERT INTO users(username,password,role) VALUES(?,?,?)",
                       (name, generate_password_hash(password), role))
        else:
            if old["role"] == "Admin" and role != "Admin":
                admins = db.execute("SELECT count(*) FROM users WHERE role='Admin'").fetchone()[0]
                if admins <= 1:
                    return back("Hệ thống cần ít nhất một Admin.")
            if password and len(password) < 8:
                return back("Mật khẩu mới cần ít nhất 8 ký tự.")
            db.execute("UPDATE users SET role=?,password=? WHERE id=?",
                       (role, generate_password_hash(password) if password else old["password"],
                        old["id"]))
    return back("Đã lưu tài khoản và quyền truy cập.")


def local_time(stamp):
    return datetime.fromtimestamp(stamp).strftime("%d/%m/%Y %H:%M:%S")


@app.get("/export.csv")
@staff()
def export_csv():
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Mã nhân viên", "Họ tên", "Phòng", "Thời gian", "Tương đồng", "Trạng thái"])
    with database() as db:
        for row in db.execute("SELECT code,name,room,stamp,score,state FROM attendance ORDER BY id DESC"):
            values = [row["code"], row["name"], row["room"], local_time(row["stamp"]),
                      round(row["score"], 4), row["state"]]
            writer.writerow(["'" + v if isinstance(v, str) and v.lstrip().startswith(
                ("=", "+", "-", "@")) else v for v in values])
    return Response("\ufeff" + output.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=diem_danh.csv"})


@app.post("/evaluate")
@staff()
def evaluate():
    expected = request.form["expected"].strip()
    with database() as db:
        if not db.execute("SELECT 1 FROM faces LIMIT 1").fetchone():
            return back("Hãy đăng ký dữ liệu khuôn mặt trước khi đánh giá.")
        if expected and not db.execute("SELECT 1 FROM faces WHERE code=?", (expected,)).fetchone():
            return back("Mã cần đánh giá chưa có vector đăng ký.")
    correct = wrong_id = rejected = skipped = 0
    for upload in request.files.getlist("photos"):
        try:
            _, vector = read_photo(upload)
        except ValueError:
            skipped += 1
            continue
        code, score = nearest(vector)
        result = code if score is not None and score >= THRESHOLD else ""
        if result == expected:
            correct += 1
        elif not result:
            rejected += 1
        else:
            wrong_id += 1
    total = correct + wrong_id + rejected + skipped
    if not total:
        return back("Chưa chọn ảnh kiểm thử.")
    return back(f"Kiểm thử {expected or 'người lạ'} trên {total} ảnh: đúng {correct}, "
                f"nhận nhầm {wrong_id}, từ chối nhầm {rejected}, ảnh lỗi hoặc không có "
                f"đúng một mặt {skipped}. Tỷ lệ đúng toàn bộ: {100 * correct / total:.1f}%.")


@app.get("/live")
@staff()
def live():
    query = request.args.get("q", "").strip()
    with database() as db:
        employees = db.execute("""
            SELECT e.code,e.name,count(f.id) AS samples FROM employees e
            LEFT JOIN faces f ON e.code=f.code
            WHERE instr(lower(e.code),lower(?)) OR instr(lower(e.name),lower(?))
            GROUP BY e.code ORDER BY e.code
        """, (query, query)).fetchall()
        events = db.execute("""
            SELECT id,code,name,room,stamp,score,state FROM attendance
            ORDER BY id DESC LIMIT 100
        """).fetchall()
        positions = db.execute("""
            SELECT a.code,e.name,a.room,a.stamp FROM attendance a
            JOIN employees e ON e.code=a.code
            WHERE a.id=(SELECT max(b.id) FROM attendance b
                        WHERE b.code=a.code AND b.state='Đã ghi nhận')
            ORDER BY a.stamp DESC
        """).fetchall()
        stats = db.execute("""
            SELECT room,count(*) AS visits,count(DISTINCT code) AS people
            FROM attendance WHERE state='Đã ghi nhận'
            AND date(stamp,'unixepoch','localtime')=date('now','localtime')
            GROUP BY room ORDER BY room
        """).fetchall()

    def format_rows(rows):
        result = [dict(r) for r in rows]
        for r in result:
            if "stamp" in r:
                r["stamp"] = local_time(r["stamp"])
        return result

    return jsonify(employees=format_rows(employees), events=format_rows(events),
                   positions=format_rows(positions), stats=format_rows(stats),
                   cameras=[camera_status[i] for i in range(2)])


@app.get("/")
@staff()
def home():
    user = current_user()
    with database() as db:
        current_mode = db.execute("SELECT v FROM settings WHERE k='mode'").fetchone()[0]
        users = db.execute("SELECT username,role FROM users ORDER BY username").fetchall() \
            if user["role"] == "Admin" else []
    return page(DASHBOARD, cameras=CAMERAS, user=user, users=users, mode=current_mode)


DASHBOARD = """
<header><h1>Điểm danh nhân viên</h1><div>{{user.username}} · {{user.role}}
<form class=inline method=post action=/logout>@TOKEN<button>Đăng xuất</button></form></div></header>
<nav aria-label="Điều hướng"><a href="#monitor">Giám sát</a><a href="#staff">Nhân viên</a><a href="#history">Lịch sử</a><a href="#metrics">Thống kê</a><a href="#evaluation">Đánh giá</a></nav>
<section id="monitor"><h2>Giám sát hai phòng</h2>
<form class=inline method=post action=/cameras/start>@TOKEN<button>Bật hai camera</button></form>
<form class=inline method=post action=/mode>@TOKEN
<select name=mode><option value=auto {{'selected' if mode=='auto'}}>Tự động</option>
<option value=review {{'selected' if mode=='review'}}>Có người kiểm soát</option></select>
<button>Lưu chế độ</button></form>
<div class=cams>{% for cam in cameras %}<article><b>{{cam.room}}</b>
<span id="status{{loop.index0}}"></span><img id="cam{{loop.index0}}" alt="Hình camera {{loop.index}}">
<div class="feed">Chưa có hình từ camera</div></article>{% endfor %}</div></section>

<section id="staff"><h2>Hồ sơ nhân viên</h2>
<form method=post action=/employee>@TOKEN
<input name=code placeholder="Mã nhân viên" required>
<input name=name placeholder="Họ tên nhân viên">
<button name=action value=add>Thêm</button><button name=action value=edit>Cập nhật</button>
<button name=action value=delete onclick="return confirm('Xóa nhân viên và ảnh đăng ký?')">Xóa</button>
</form>
<h3>Đăng ký ảnh khuôn mặt</h3>
<form method=post action=/faces enctype=multipart/form-data>@TOKEN
<input name=code placeholder="Mã nhân viên đã tạo" required>
<input type=file name=photos accept="image/*" multiple required><button>Lưu ảnh và vector</button>
</form><h3>Danh sách nhân viên</h3>
<input id=q placeholder="Tìm theo mã hoặc họ tên"><div id=employees></div></section>

<section><h2>Vị trí ghi nhận gần nhất</h2><div id=positions></div></section>
<section id="metrics"><h2>Thống kê hôm nay theo phòng</h2><div id=stats></div></section>
<section id="history"><h2>Lịch sử điểm danh</h2><a href=/export.csv>Xuất toàn bộ lịch sử CSV</a>
<p>Hiển thị 100 lượt gần nhất.</p><div id=events></div></section>

<section id="evaluation"><h2>Đánh giá nhận diện</h2><p>Chọn ảnh kiểm thử chưa dùng đăng ký.
Mỗi đợt chọn ảnh của cùng một nhân viên hoặc một nhóm người lạ.</p>
<form method=post action=/evaluate enctype=multipart/form-data>@TOKEN
<input name=expected placeholder="Mã thật, để trống nếu người lạ">
<input type=file name=photos multiple accept="image/*" required><button>Đánh giá</button>
</form></section>

{% if user.role=='Admin' %}<section><h2>Tài khoản và phân quyền</h2>
<ul>{% for u in users %}<li>{{u.username}} · {{u.role}}</li>{% endfor %}</ul>
<form method=post action=/accounts>@TOKEN<input name=username placeholder="Tên tài khoản" required>
<input type=password name=password placeholder="Mật khẩu mới">
<select name=role><option>Quản lý</option><option>Admin</option></select>
<button>Lưu tài khoản</button></form>
<p>Nhập tên hiện có để đổi quyền. Để trống mật khẩu nếu giữ mật khẩu hiện tại.</p>
</section>{% endif %}<p class=msg id=error></p>

<script>
const token={{session.csrf|tojson}};
const el=id=>document.getElementById(id);
function table(id,headers,rows){
  const t=document.createElement('table'),head=t.createTHead().insertRow();
  headers.forEach(h=>{const c=document.createElement('th');c.textContent=h;head.append(c)});
  const body=t.createTBody();
  for(const values of rows){
    const row=body.insertRow();
    for(const value of values){
      const cell=row.insertCell();
      if(value instanceof Node)cell.append(value);else cell.textContent=value;
    }
  }
  if(!rows.length){const c=body.insertRow().insertCell();c.colSpan=headers.length;
    c.textContent='Chưa có dữ liệu';}
  el(id).replaceChildren(t);
}
function actions(r){
  const box=document.createElement('div'),link=document.createElement('a');
  link.href='/photo/'+r.id;link.target='_blank';link.textContent='Xem ảnh';box.append(link);
  if(r.state==='Chờ duyệt'){
    const f=document.createElement('form');f.method='post';f.action='/review/'+r.id;
    const h=document.createElement('input');h.type='hidden';h.name='csrf';h.value=token;f.append(h);
    for(const [v,s] of [['yes','Duyệt'],['no','Từ chối']]){
      const b=document.createElement('button');b.name='decision';b.value=v;b.textContent=s;f.append(b);
    }box.append(f);
  }return box;
}
let seq=0;
async function refresh(){
  const n=++seq;
  try{
    const res=await fetch('/live?q='+encodeURIComponent(el('q').value),{cache:'no-store'});
    if(res.redirected){location.href=res.url;return}
    if(!res.ok)throw Error();
    const d=await res.json();if(n!==seq)return;
    table('employees',['Mã','Họ tên','Ảnh đăng ký'],d.employees.map(r=>[r.code,r.name,r.samples]));
    table('positions',['Mã','Họ tên','Phòng','Lần cuối'],d.positions.map(r=>[r.code,r.name,r.room,r.stamp]));
    table('stats',['Phòng','Số lượt','Số nhân viên'],d.stats.map(r=>[r.room,r.visits,r.people]));
    table('events',['Mã','Họ tên','Phòng','Thời gian','Tương đồng','Trạng thái','Minh chứng'],
      d.events.map(r=>[r.code,r.name,r.room,r.stamp,r.score.toFixed(3),r.state,actions(r)]));
    d.cameras.forEach((v,i)=>{el('status'+i).textContent=' · '+v;
      if(v==='Trực tuyến'||v==='Đang xử lý')el('cam'+i).src='/frame/'+i+'?t='+Date.now();
      else el('cam'+i).removeAttribute('src');});
    el('error').textContent='';
  }catch{el('error').textContent='Mất kết nối máy chủ. Đang thử lại.';}
}
el('q').addEventListener('input',refresh);refresh();setInterval(refresh,5000);
</script>
"""

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5059, threaded=True, debug=False)