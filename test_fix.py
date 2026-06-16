import requests
import re

base = "http://localhost:8000"

# k) Fix access request with doc_id field
student_resp = requests.post(
    f"{base}/api/auth/login",
    data="username=student&password=123",
    headers={"Content-Type": "application/x-www-form-urlencoded"}
)
student_token = student_resp.json()["access_token"]
student_h = {"Authorization": f"Bearer {student_token}"}

doc_id = "2916215a-a2a5-4572-b72d-3e9d728ea1fc"
resp = requests.post(
    f"{base}/api/access/request",
    json={"doc_id": doc_id, "reason": "Need access for research"},
    headers=student_h
)
print(f"k) Access request Status: {resp.status_code}")
print(f"k) Access request Body: {resp.text}")

# l) List access requests
admin_resp = requests.post(
    f"{base}/api/auth/login",
    data="username=admin&password=123",
    headers={"Content-Type": "application/x-www-form-urlencoded"}
)
admin_token = admin_resp.json()["access_token"]
admin_h = {"Authorization": f"Bearer {admin_token}"}
resp = requests.get(f"{base}/api/access/requests", headers=admin_h)
print(f"l) Access requests Status: {resp.status_code}")
print(f"l) Access requests Body: {resp.text}")

# n) Check sidebar in JS bundle
fe_resp = requests.get("http://localhost:80")
html = fe_resp.text
js_match = re.search(r"(/assets/index-[A-Za-z0-9]+\.js)", html)
if js_match:
    js_url = f"http://localhost:80{js_match.group(1)}"
    js_resp = requests.get(js_url)
    js_content = js_resp.text
    has_access_requests = "\u0417\u0430\u043f\u0440\u043e\u0441\u044b \u0434\u043e\u0441\u0442\u0443\u043f\u0430" in js_content
    print(f"n) JS bundle found: {js_url}")
    print(f"n) JS bundle size: {len(js_content)} bytes")
    print(f"n) Access requests menu found: {has_access_requests}")
    if has_access_requests:
        idx = js_content.index("\u0417\u0430\u043f\u0440\u043e\u0441\u044b \u0434\u043e\u0441\u0442\u0443\u043f\u0430")
        print(f"n) Context: ...{js_content[max(0,idx-80):idx+80]}...")
else:
    print(f"n) No JS bundle found in HTML. HTML: {html[:500]}")
