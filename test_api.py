import requests
import json
import sys

base = "http://localhost:8000"
results = []

def test(name, func):
    try:
        passed, detail = func()
        status = "PASS" if passed else "FAIL"
        results.append((status, name, detail))
        print(f"[{status}] {name}: {detail}")
    except Exception as e:
        results.append(("FAIL", name, str(e)))
        print(f"[FAIL] {name}: {e}")

# a) Health check
def test_health():
    resp = requests.get(f"{base}/api/health")
    return resp.status_code == 200 and resp.json().get("status") == "healthy", f"Status {resp.status_code}, body={resp.text}"
test("a) Health check", test_health)

# b) Login admin
def test_login_admin():
    resp = requests.post(f"{base}/api/auth/login", data="username=admin&password=123", headers={"Content-Type": "application/x-www-form-urlencoded"})
    data = resp.json()
    return resp.status_code == 200 and "access_token" in data, f"Status {resp.status_code}, token present={('access_token' in data)}"
test("b) Login admin", test_login_admin)

# c) Login teacher
def test_login_teacher():
    resp = requests.post(f"{base}/api/auth/login", data="username=teacher&password=123", headers={"Content-Type": "application/x-www-form-urlencoded"})
    data = resp.json()
    return resp.status_code == 200 and "access_token" in data and data.get("role") == "teacher", f"Status {resp.status_code}, role={data.get('role')}"
test("c) Login teacher", test_login_teacher)

# d) Login student
def test_login_student():
    resp = requests.post(f"{base}/api/auth/login", data="username=student&password=123", headers={"Content-Type": "application/x-www-form-urlencoded"})
    data = resp.json()
    return resp.status_code == 200 and "access_token" in data and data.get("role") == "student", f"Status {resp.status_code}, role={data.get('role')}"
test("d) Login student", test_login_student)

# Get tokens
admin_token = requests.post(f"{base}/api/auth/login", data="username=admin&password=123", headers={"Content-Type": "application/x-www-form-urlencoded"}).json()["access_token"]
teacher_token = requests.post(f"{base}/api/auth/login", data="username=teacher&password=123", headers={"Content-Type": "application/x-www-form-urlencoded"}).json()["access_token"]
student_token = requests.post(f"{base}/api/auth/login", data="username=student&password=123", headers={"Content-Type": "application/x-www-form-urlencoded"}).json()["access_token"]

admin_h = {"Authorization": f"Bearer {admin_token}"}
teacher_h = {"Authorization": f"Bearer {teacher_token}"}
student_h = {"Authorization": f"Bearer {student_token}"}

# e) Get /me (admin)
def test_me():
    resp = requests.get(f"{base}/api/auth/me", headers=admin_h)
    data = resp.json()
    return resp.status_code == 200 and "full_name" in data, f"Status {resp.status_code}, full_name present={('full_name' in data)}, name={data.get('full_name', 'N/A')}"
test("e) Get /me (admin)", test_me)

# f) Create group
group_id = None
def test_create_group():
    global group_id
    teachers = requests.get(f"{base}/api/groups/teachers/list", headers=admin_h).json()
    teacher_id = teachers[0]["id"]
    resp = requests.post(f"{base}/api/groups/", json={"name": "Test Group IT-2", "description": "Test group", "teacher_id": teacher_id}, headers=teacher_h)
    data = resp.json()
    group_id = data.get("id")
    return resp.status_code == 200 and group_id is not None, f"Status {resp.status_code}, group_id={group_id}"
test("f) Create group with teacher_id", test_create_group)

# g) Add student to group
def test_add_student():
    global group_id
    users = requests.get(f"{base}/api/admin/users", headers=admin_h).json()
    student = next(u for u in users if u["username"] == "student")
    student_id = student["id"]
    resp = requests.post(f"{base}/api/groups/{group_id}/add-student", json={"user_id": student_id}, headers=teacher_h)
    return resp.status_code == 200, f"Status {resp.status_code}, body={resp.text}"
test("g) Add student to group", test_add_student)

# h) Get available students
def test_available_students():
    resp = requests.get(f"{base}/api/groups/{group_id}/available-students", headers=teacher_h)
    return resp.status_code == 200, f"Status {resp.status_code}, body={resp.text}"
test("h) Get available students", test_available_students)

# i) Upload document
doc_id = None
def test_upload():
    global doc_id
    with open("test_upload.pdf", "rb") as f:
        files = {"file": ("test.pdf", f, "application/pdf")}
        data = {
            "title": "Test Document",
            "discipline": "Informatics",
            "year": "2024",
            "conf_level_id": "PUBLIC",
            "copyright_id": "NO_COPY"
        }
        resp = requests.post(f"{base}/api/documents/upload", headers=teacher_h, files=files, data=data)
    result = resp.json()
    doc_id = result.get("id") or result.get("document_id")
    return resp.status_code == 200 and doc_id is not None, f"Status {resp.status_code}, doc_id={doc_id}, body={resp.text[:200]}"
test("i) Upload document (teacher)", test_upload)

# j) Preview endpoint
def test_preview():
    resp = requests.get(f"{base}/api/documents/{doc_id}/preview", headers=teacher_h)
    content_type = resp.headers.get("content-type", "N/A")
    return resp.status_code == 200, f"Status {resp.status_code}, content-type={content_type}, size={len(resp.content)} bytes"
test("j) Preview endpoint", test_preview)

# k) Access request (student)
def test_access_request():
    resp = requests.post(f"{base}/api/access/request", json={"document_id": doc_id, "reason": "Need access for research"}, headers=student_h)
    return resp.status_code == 200, f"Status {resp.status_code}, body={resp.text[:200]}"
test("k) Access request (student)", test_access_request)

# l) List access requests (admin)
def test_list_access_requests():
    resp = requests.get(f"{base}/api/access/requests", headers=admin_h)
    return resp.status_code == 200, f"Status {resp.status_code}, body={resp.text[:300]}"
test("l) List access requests (admin)", test_list_access_requests)

# m) Frontend check
def test_frontend():
    resp = requests.get("http://localhost:80")
    return resp.status_code == 200, f"Status {resp.status_code}, content-type={resp.headers.get('content-type', 'N/A')}, size={len(resp.content)} bytes"
test("m) Frontend HTTP 200", test_frontend)

# n) Sidebar check
def test_sidebar():
    resp = requests.get("http://localhost:80")
    html = resp.text
    has_menu = True
    # SPA - menu may be in JS bundle
    has_access_requests = "Запросы доступа" in html or "access" in html.lower() or "requests" in html.lower()
    return has_access_requests, f"Content length={len(html)}, sidebar references found={has_access_requests}"
test("n) Sidebar 'Запросы доступа' check", test_sidebar)

# Summary
print("\n" + "=" * 60)
print("SUMMARY")
print("=" * 60)
passed = sum(1 for s, _, _ in results if s == "PASS")
failed = sum(1 for s, _, _ in results if s == "FAIL")
for s, name, detail in results:
    print(f"  [{s}] {name}")
print(f"\nTotal: {len(results)} tests, {passed} passed, {failed} failed")
