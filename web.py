"""Giao diện Flask nhiều trang cho dự án Tapo Face Web."""
import re
import sqlite3
import unicodedata

from flask import abort, flash, jsonify, redirect, render_template_string, request, url_for
import app as project

app = project.app
PAGES = {"giam-sat": "Giám sát", "nhan-vien": "Nhân viên", "lich-su": "Lịch sử",
         "vi-tri": "Vị trí", "thong-ke": "Thống kê", "danh-gia": "Đánh giá",
         "tai-khoan": "Tài khoản"}

with project.database() as db:
    db.execute("BEGIN IMMEDIATE")
    columns = {row["name"] for row in db.execute("PRAGMA table_info(employees)")}
    for column in ("position", "department", "phone"):
        if column not in columns:
            db.execute(f"ALTER TABLE employees ADD COLUMN {column} TEXT NOT NULL DEFAULT ''")

HEADER = """
<style>nav{display:flex;flex-wrap:wrap;gap:8px;margin:18px 0}nav a{padding:7px 13px;border-radius:18px;background:#e1edff;color:#124b91;text-decoration:none}nav a[aria-current=page],button{background:#185ab5;color:white}header{background:#143a68;color:white;padding:18px 24px;border-radius:14px}.fields{display:grid;gap:12px;max-width:680px}.fields label{display:grid;gap:4px}.scroll{overflow:auto}#shots img{width:140px;border-radius:8px}#shots{display:flex;flex-wrap:wrap;gap:8px}figure{margin:6px}section{overflow:auto}</style>
<header><h1>Điểm danh nhân viên</h1>{{user.username}} · {{user.role}}
<form class=inline method=post action=/logout>@TOKEN<button>Đăng xuất</button></form></header>
<nav>{% for slug,title in pages.items() %}{% if slug!='tai-khoan' or user.role=='Admin' %}
<a href="/{{slug}}" {% if slug==active %}aria-current=page{% endif %}>{{title}}</a>
{% endif %}{% endfor %}</nav>"""

DEPARTMENTS = ("Marketing", "Sales", "HR", "Kế toán", "Develop")
POSITIONS = ("Nhân sự", "Nhân viên", "Trợ lý", "Giám đốc", "Phó giám đốc", "Trưởng phòng", "Phó phòng", "Thực tập sinh")

FIELDS = """
<label>Họ tên<input name=name maxlength=150 value="{{person.name if person else ''}}" required></label>
<label>Chức vụ<select name="position" required>
<option value="">Chọn chức vụ</option>
{% if person and person.position and person.position not in positions %}<option value="" selected disabled>{{person.position}} (chọn lại)</option>{% endif %}
{% for choice in positions %}<option value="{{choice}}" {% if person and person.position==choice %}selected{% endif %}>{{choice}}</option>{% endfor %}
</select></label>
<label>Bộ phận<select name="department" required>
<option value="">Chọn bộ phận</option>
{% if person and person.department and person.department not in departments %}<option value="" selected disabled>{{person.department}} (chọn lại)</option>{% endif %}
{% for choice in departments %}<option value="{{choice}}" {% if person and person.department==choice %}selected{% endif %}>{{choice}}</option>{% endfor %}
</select></label>
<label>Số điện thoại<input type=tel name=phone maxlength=20 placeholder="0912345678" value="{{person.phone if person else ''}}" required></label>
"""
EMPLOYEES = """
<section><h2>Thêm nhân viên và đăng ký khuôn mặt</h2>
<form id=create class=fields method=post action=/employee enctype=multipart/form-data>@TOKEN
<input type=hidden name=action value=add><label>Mã nhân viên<input name=code maxlength=50 required></label>
""" + FIELDS + """
<label>Tải ảnh khuôn mặt<input type=file id=files name=photos multiple accept="image/jpeg,image/png"></label>
<label>Chụp từ camera<select id=camera>{% for c in cameras %}<option value="{{loop.index0}}">{{c.room}}</option>{% endfor %}</select></label>
<div><button id=capture type=button>Chụp ảnh</button></div><div id=shots></div>
<div><button id=save>Lưu nhân viên và khuôn mặt</button></div>
<p id=message role=status></p></form></section>
<section><details><summary>Bổ sung ảnh cho nhân viên đã có</summary>
<form method=post action=/faces enctype=multipart/form-data>@TOKEN
<input name=code placeholder="Mã nhân viên" required><input type=file name=photos multiple required accept="image/jpeg,image/png"><button>Lưu ảnh bổ sung</button></form></details></section>
<section><h2>Danh sách nhân viên</h2>
<form method=get><input name=q value="{{query}}" placeholder="Mã, tên, chức vụ, bộ phận, điện thoại"><button>Tìm kiếm</button><a href=/nhan-vien>Xóa bộ lọc</a></form>
{% if rows %}<table><thead><tr>{% for title in ['Mã','Họ tên','Chức vụ','Bộ phận','Điện thoại','Ảnh đăng ký','Thao tác'] %}<th>{{title}}</th>{% endfor %}</tr></thead>
<tbody>{% for person in rows %}<tr>{% for key in ['code','name','position','department','phone','samples'] %}<td>{{person[key] if person[key]!='' else '—'}}</td>{% endfor %}
<td><details><summary>Chỉnh sửa</summary><form class=fields method=post action=/employee>@TOKEN
<input type=hidden name=action value=edit><input type=hidden name=code value="{{person.code}}">
""" + FIELDS + """
<button>Lưu thay đổi</button></form><form method=post action=/employee onsubmit="return confirm('Xóa nhân viên và ảnh đăng ký?')">@TOKEN
<input type=hidden name=action value=delete><input type=hidden name=code value="{{person.code}}"><button>Xóa nhân viên</button></form></details>
</td></tr>{% endfor %}</tbody></table>{% else %}<p>Chưa có nhân viên phù hợp.</p>{% endif %}</section>
<script>
const form=document.querySelector('#create'), capture=document.querySelector('#capture'), save=document.querySelector('#save');
const shots=new Map(), message=document.querySelector('#message');
capture.onclick=async()=>{
  capture.disabled=save.disabled=true;
  try{
    const r=await fetch('/frame/'+document.querySelector('#camera').value+'?t='+Date.now(),{cache:'no-store'});
    if(r.redirected){location.assign(r.url);return}
    if(!r.ok)throw Error('Chưa có hình. Hãy bật camera tại trang Giám sát.');
    const blob=await r.blob(), url=URL.createObjectURL(blob);
    shots.set(url,blob);
    const card=document.createElement('figure'), image=document.createElement('img'), remove=document.createElement('button');
    image.src=url;image.alt='Ảnh đăng ký vừa chụp';remove.type='button';remove.textContent='Bỏ ảnh';
    remove.onclick=()=>{shots.delete(url);URL.revokeObjectURL(url);card.remove()};
    card.append(image,remove);document.querySelector('#shots').append(card);
    message.textContent='Đã chụp ảnh. Bạn có thể chụp thêm hoặc bấm Lưu.';
  }catch(e){message.textContent=e.message}finally{capture.disabled=save.disabled=false}
};
form.onsubmit=async e=>{
  e.preventDefault();
  if(!shots.size&&!document.querySelector('#files').files.length){message.textContent='Hãy tải hoặc chụp ít nhất một ảnh.';return}
  const data=new FormData(form);let n=0;
  for(const blob of shots.values())data.append('photos',blob,'camera-'+(++n)+'.jpg');
  capture.disabled=save.disabled=true;message.textContent='Đang kiểm tra ảnh và tạo vector…';
  try{
    const r=await fetch(form.getAttribute('action'),{method:'POST',body:data});
    if(r.redirected){location.assign(r.url);return}
    if(r.status===413)throw Error('Tổng dung lượng ảnh quá lớn.');
    if(!r.headers.get('content-type')?.includes('application/json'))throw Error('Không lưu được hồ sơ. Hãy kiểm tra terminal.');
    const result=await r.json();if(!r.ok)throw Error(result.message);location.assign(result.next);
  }catch(e){message.textContent=e.message}finally{capture.disabled=save.disabled=false}
};
</script>"""


def fold(value):
    letters = unicodedata.normalize("NFD", value.casefold().replace("đ", "d"))
    return "".join(c for c in letters if not unicodedata.combining(c))


def back(message):
    flash(message)
    targets = {"employee": "nhan-vien", "enroll": "nhan-vien", "review": "lich-su",
               "evaluate": "danh-gia", "accounts": "tai-khoan"}
    query = request.form.get("q") if request.endpoint == "review" else None
    return redirect(url_for("feature", slug=targets.get(request.endpoint, "giam-sat"), q=query or None))


project.back = back
original_employee = app.view_functions["employee"]


@project.staff()
def employee():
    action = request.form.get("action")
    if action == "delete":
        return original_employee()
    if action not in ("add", "edit"):
        abort(400)

    def error(message):
        if action == "add":
            return jsonify(message=message), 400
        return back(message)

    code, name, position, department, phone = (
        request.form.get(key, "").strip() for key in ("code", "name", "position", "department", "phone")
    )
    phone = re.sub(r"[\s.-]", "", phone)
    if not all((code, name, position, department)):
        return error("Hãy nhập mã, họ tên, chức vụ và bộ phận.")
    if len(code)>50 or len(name)>150 or max(len(position),len(department))>100:
        return error("Mã, họ tên, chức vụ hoặc bộ phận quá dài.")
    if department not in DEPARTMENTS or position not in POSITIONS:
        return error("Hãy chọn bộ phận và chức vụ trong danh sách.")
    if not re.fullmatch(r"0[0-9]{9}", phone):
        return error("Số điện thoại cần 10 chữ số, bắt đầu bằng 0.")
    with project.database() as db:
        if action == "edit":
            changed = db.execute("UPDATE employees SET name=?,position=?,department=?,phone=? WHERE code=?",
                                 (name, position, department, phone, code)).rowcount
            return back("Đã cập nhật hồ sơ." if changed else "Không tìm thấy nhân viên.")
        if db.execute("SELECT 1 FROM employees WHERE code=?", (code,)).fetchone():
            return error("Mã nhân viên đã tồn tại.")
    samples = []
    for upload in request.files.getlist("photos"):
        if not upload.filename:
            continue
        try:
            image, vector = project.read_photo(upload)
            samples.append((code, vector.tobytes(), project.jpeg(image)))
        except ValueError as exc:
            return error(f"{upload.filename}: {exc}")
        except Exception:
            app.logger.exception("Lỗi xử lý ảnh đăng ký")
            return jsonify(message="Không xử lý được ảnh. Kiểm tra terminal."), 500
    if not samples:
        return error("Hãy chọn hoặc chụp ít nhất một ảnh.")
    try:
        with project.vision_lock:
            with project.database() as db:
                db.execute("INSERT INTO employees(code,name,position,department,phone) VALUES(?,?,?,?,?)",
                           (code,name,position,department,phone))
                db.executemany("INSERT INTO faces(code,vector,photo) VALUES(?,?,?)", samples)
            project.face_index = None
    except sqlite3.IntegrityError:
        return error("Không lưu được hồ sơ. Hãy kiểm tra mã nhân viên.")
    flash(f"Đã thêm {name} và đăng ký {len(samples)} ảnh.")
    return jsonify(next=url_for("feature", slug="nhan-vien"))


app.view_functions["employee"] = employee

RESULT = """
{% if rows %}<table><thead><tr>{% for label in labels %}<th>{{label}}</th>{% endfor %}</tr></thead><tbody>
{% for row in rows %}<tr>{% for key in keys %}<td>{{ local_time(row[key]) if key=='stamp' else ('%.3f'|format(row[key]) if key=='score' else row[key]) }}</td>{% endfor %}
{% if active=='lich-su' %}<td><a href="/photo/{{row.id}}" target=_blank rel=noopener>Xem ảnh</a>
{% if row.state=='Chờ duyệt' %}<form method=post action="/review/{{row.id}}"><input type=hidden name=csrf value="{{session.csrf}}"><input type=hidden name=q value="{{query}}">
<button name=decision value=yes>Duyệt</button><button name=decision value=no>Từ chối</button></form>{% endif %}</td>{% endif %}</tr>{% endfor %}
</tbody></table>{% else %}<p>Chưa có kết quả phù hợp.</p>{% endif %}"""

REPORT = """
<section><h2>{{heading}}</h2>{% if active!='thong-ke' %}<form method=get>
<input type=search name=q value="{{query}}" placeholder="Mã, họ tên hoặc phòng"><button>Tìm kiếm</button><a href="/{{active}}">Xóa bộ lọc</a></form>{% endif %}
{% if active=='lich-su' %}<p>100 lượt phù hợp gần nhất · <a href=/export.csv>Xuất toàn bộ lịch sử CSV</a></p>{% endif %}
<div class=scroll id=result>{{fragment|safe}}</div><small id=notice role=status></small></section>
<script>
async function refresh(){try{
 const r=await fetch(location.href,{headers:{'X-Results':'table'},cache:'no-store'});
 if(r.redirected){location.assign(r.url);return}if(!r.ok)throw Error();
 document.querySelector('#result').innerHTML=await r.text();document.querySelector('#notice').textContent='';
}catch{document.querySelector('#notice').textContent='Mất kết nối. Đang thử lại.'}setTimeout(refresh,5000)}
setTimeout(refresh,5000);
</script>"""

REPORTS = {
    "lich-su": ("Lịch sử điểm danh", ["Mã","Họ tên","Phòng","Thời gian","Tương đồng","Trạng thái","Minh chứng"],
                ["code","name","room","stamp","score","state"],
                """SELECT id,code,name,room,stamp,score,state FROM attendance
                   WHERE instr(fold(code||' '||name||' '||room),?) ORDER BY stamp DESC,id DESC LIMIT 100"""),
    "vi-tri": ("Vị trí ghi nhận gần nhất", ["Mã","Họ tên","Phòng","Lần cuối"], ["code","name","room","stamp"],
               """SELECT e.code,e.name,a.room,a.stamp FROM employees e JOIN attendance a ON a.id=(
                   SELECT id FROM attendance WHERE code=e.code AND state='Đã ghi nhận' ORDER BY stamp DESC,id DESC LIMIT 1)
                   WHERE instr(fold(e.code||' '||e.name||' '||a.room),?) ORDER BY a.stamp DESC,a.id DESC"""),
    "thong-ke": ("Thống kê hôm nay theo phòng", ["Phòng","Số lượt","Số nhân viên"], ["room","visits","people"],
                 """SELECT room,count(*) visits,count(DISTINCT code) people FROM attendance WHERE state='Đã ghi nhận'
                    AND date(stamp,'unixepoch','localtime')=date('now','localtime') GROUP BY room ORDER BY room""")
}

MONITOR_SCRIPT = """
<script>
async function refreshCameras(){
 try{
  const r=await fetch('/camera-status',{cache:'no-store'});if(r.redirected){location.assign(r.url);return}if(!r.ok)throw Error();
  const cameras=await r.json();cameras.forEach((c,i)=>{
   document.getElementById('status'+i).textContent=' · '+c.status;
   const img=document.getElementById('cam'+i);
   if(c.ready)img.src='/frame/'+i+'?t='+Date.now();else img.removeAttribute('src');
  });
 }catch{document.getElementById('status0').textContent='Mất kết nối máy chủ'}
 setTimeout(refreshCameras,2000)
}
refreshCameras();
</script>"""


@app.get("/camera-status")
@project.staff()
def camera_states():
    with project.camera_lock:
        return jsonify([{"status": project.camera_status[i], "ready": i in project.frames}
                        for i in range(len(project.CAMERAS))])


@project.staff()
def landing():
    return redirect(url_for("feature", slug="giam-sat"))


app.view_functions["home"] = landing


@app.get("/<slug>")
@project.staff()
def feature(slug):
    if slug == "dang-ky-khuon-mat":
        return redirect(url_for("feature", slug="nhan-vien"))
    if slug not in PAGES:
        abort(404)
    user = project.current_user()
    if slug == "tai-khoan" and user["role"] != "Admin":
        abort(403)
    query = request.args.get("q","").strip()
    ctx = dict(active=slug, pages=PAGES, user=user, cameras=project.CAMERAS, query=query)
    with project.database() as db:
        db.create_function("fold",1,fold)
        if slug == "nhan-vien":
            ctx.update(positions=POSITIONS, departments=DEPARTMENTS)
            ctx["rows"] = db.execute("""SELECT e.*, (SELECT count(*) FROM faces WHERE code=e.code) samples
                FROM employees e WHERE instr(fold(code||' '||name||' '||position||' '||department||' '||phone),?)
                ORDER BY code""",(fold(query),)).fetchall()
            body = EMPLOYEES
        elif slug in REPORTS:
            heading, labels, keys, sql = REPORTS[slug]
            rows = db.execute(sql, () if slug=="thong-ke" else (fold(query),)).fetchall()
            fragment = render_template_string(RESULT,rows=rows,labels=labels,keys=keys,local_time=project.local_time,**ctx)
            if request.headers.get("X-Results") == "table":
                return fragment
            ctx.update(heading=heading,fragment=fragment)
            body = REPORT
        elif slug == "giam-sat":
            ctx["mode"] = db.execute("SELECT v FROM settings WHERE k='mode'").fetchone()[0]
            body = MONITOR + MONITOR_SCRIPT
        elif slug == "tai-khoan":
            ctx["users"] = db.execute("SELECT username,role FROM users ORDER BY username").fetchall()
            body = ACCOUNTS
        else:
            body = EVALUATION
    return project.page(HEADER+body,**ctx)

MONITOR = """
<section><h2>Giám sát hai phòng</h2>
<form class=inline method=post action=/cameras/start>@TOKEN<button>Bật hai camera</button></form>
<form class=inline method=post action=/mode>@TOKEN
<select name=mode><option value=auto {{'selected' if mode=='auto'}}>Tự động</option>
<option value=review {{'selected' if mode=='review'}}>Có người kiểm soát</option></select>
<button>Lưu chế độ</button></form>
<div class=cams>{% for cam in cameras %}<article><b>{{cam.room}}</b>
<span id="status{{loop.index0}}"></span><img id="cam{{loop.index0}}" alt="Hình camera {{loop.index}}">
</article>{% endfor %}</div></section>
<section><h2>Chấm công bằng khuôn mặt (AI Service)</h2>
<form class=fields method=post action=/cham-cong-face enctype=multipart/form-data>@TOKEN
<label>Tải ảnh chấm công<input type=file name=photo accept="image/jpeg,image/png" required></label>
<label>Vị trí / Phòng
<select name=room>
{% for cam in cameras %}<option value="{{cam.room}}">{{cam.room}}</option>{% endfor %}
<option value="Cổng chính">Cổng chính</option>
</select></label>
<div><button>Chấm công ngay</button></div>
</form></section>
"""

ACCOUNTS = """
<section><h2>Tài khoản và phân quyền</h2>
<ul>{% for u in users %}<li>{{u.username}} · {{u.role}}</li>{% endfor %}</ul>
<form method=post action=/accounts>@TOKEN<input name=username placeholder="Tên tài khoản" required>
<input type=password name=password placeholder="Mật khẩu mới">
<select name=role><option>Quản lý</option><option>Admin</option></select>
<button>Lưu tài khoản</button></form>
<p>Nhập tên hiện có để đổi quyền. Để trống mật khẩu nếu giữ mật khẩu hiện tại.</p>
</section>
"""

EVALUATION = """
<section><h2>Đánh giá nhận diện</h2><p>Chọn ảnh kiểm thử chưa dùng đăng ký.
Mỗi đợt chọn ảnh của cùng một nhân viên hoặc một nhóm người lạ.</p>
<form method=post action=/evaluate enctype=multipart/form-data>@TOKEN
<input name=expected placeholder="Mã thật, để trống nếu người lạ">
<input type=file name=photos multiple accept="image/*" required><button>Đánh giá</button>
</form></section>
"""

@app.post("/cham-cong-face")
@project.staff()
def cham_cong_face():
    upload = request.files.get("photo")
    room = request.form.get("room", "Cổng chính").strip() or "Cổng chính"
    if not upload or not upload.filename:
        return back("Vui lòng chọn một ảnh khuôn mặt.")

    api_url = project.CONFIG.get("face_api_url", "http://127.0.0.1:8001/recognize")
    try:
        import requests
        img_bytes = upload.read()
        if not img_bytes:
            return back("File ảnh rỗng.")

        files = {"file": (upload.filename, img_bytes, upload.mimetype or "image/jpeg")}
        resp = requests.post(api_url, files=files, params={"threshold": project.THRESHOLD}, timeout=3.5)

        if resp.status_code != 200:
            return back(f"Dịch vụ AI trả về mã lỗi HTTP {resp.status_code}.")

        data = resp.json()
        if not data.get("success"):
            return back(f"Nhận diện không thành công: {data.get('message', 'Không xác định được danh tính')}")

        person_code = data.get("person_name")
        score = float(data.get("confidence", 0.0))

        import cv2, numpy as np, time
        nparr = np.frombuffer(img_bytes, np.uint8)
        img_cv = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if img_cv is None:
            return back("Không thể đọc định dạng ảnh để lưu minh chứng.")

        with project.database() as db:
            emp = db.execute("SELECT name FROM employees WHERE code=?", (person_code,)).fetchone()
            emp_name = emp["name"] if emp else person_code
            now = int(time.time())
            mode = db.execute("SELECT v FROM settings WHERE k='mode'").fetchone()[0]
            state = "Đã ghi nhận" if mode == "auto" else "Chờ duyệt"
            db.execute("""INSERT INTO attendance(code,name,room,stamp,score,state,photo)
                          VALUES(?,?,?,?,?,?,?)""",
                       (person_code, emp_name, room, now, score, state, project.jpeg(img_cv)))

        flash(f"✅ Điểm danh thành công: {emp_name} ({person_code}) - Độ tin cậy: {data.get('confidence_percent')}")
        return redirect(url_for("feature", slug="lich-su"))

    except requests.exceptions.ConnectionError:
        return back("⚠️ Dịch vụ AI nhận diện khuôn mặt (cổng 8001) hiện chưa bật. Vui lòng khởi động API service để sử dụng tính năng này.")
    except requests.exceptions.Timeout:
        return back("⚠️ Quá thời gian chờ (Timeout) phản hồi từ dịch vụ AI (cổng 8001). Vui lòng thử lại sau.")
    except Exception as e:
        app.logger.exception("Lỗi khi gọi API nhận diện khuôn mặt")
        return back(f"Lỗi khi xử lý chấm công khuôn mặt: {str(e)}")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5059, threaded=True, debug=False)
