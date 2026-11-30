"""End-to-end smoke test for SENTINEL AI live backend server."""
import json
import urllib.request
import urllib.error
import mimetypes
import uuid
from pathlib import Path

BASE_URL = "http://127.0.0.1:8000"

def request(endpoint, method="GET", data=None, token=None, files=None):
    url = f"{BASE_URL}{endpoint}"
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    
    if files:
        boundary = f"----WebKitFormBoundary{uuid.uuid4().hex}"
        headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"
        body = bytearray()
        for field, (fname, fbytes, mtype) in files.items():
            body.extend(f"--{boundary}\r\n".encode())
            body.extend(f'Content-Disposition: form-data; name="{field}"; filename="{fname}"\r\n'.encode())
            body.extend(f"Content-Type: {mtype}\r\n\r\n".encode())
            body.extend(fbytes)
            body.extend(b"\r\n")
        body.extend(f"--{boundary}--\r\n".encode())
        req = urllib.request.Request(url, data=bytes(body), headers=headers, method=method)
    elif data is not None:
        headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=json.dumps(data).encode("utf-8"), headers=headers, method=method)
    else:
        req = urllib.request.Request(url, headers=headers, method=method)
    
    res = urllib.request.urlopen(req)
    content_type = res.headers.get("Content-Type", "")
    if "application/json" in content_type:
        return res.getcode(), json.loads(res.read().decode())
    return res.getcode(), res.read()

def run_smoke_test():
    print("=== [1] Root Health & Docs ===")
    status, body = request("/")
    assert status == 200 and body["status"] == "OPERATIONAL"
    print(f"✓ Root operational: {body['name']} v{body['version']}")

    print("\n=== [2] Authentication & Token Issue ===")
    status, body = request("/api/auth/login", method="POST", data={
        "country_code": "+91",
        "mobile_number": "9999999999",
        "password": "Sentinel@2026"
    })
    assert status == 200
    token = body["access_token"]
    user_name = body["user"]["full_name"]
    print(f"✓ Logged in as: {user_name} | Token received ({len(token)} chars)")

    print("\n=== [3] Authenticated Profile Check ===")
    status, body = request("/api/auth/me", token=token)
    assert status == 200 and body["mobile_number"] == "+919999999999"
    print(f"✓ User profile verified: {body['full_name']} | Role: {body['role']}")

    print("\n=== [4] Camera Registry ===")
    status, body = request("/api/cameras", token=token)
    assert status == 200 and isinstance(body, list)
    print(f"✓ Cameras active in DB: {len(body)} camera(s) registered")
    for cam in body:
        print(f"  - [{cam['id']}] {cam['name']} (Type: {cam['camera_type']}, Source: {cam['source']}, Res: {cam['resolution_width']}x{cam['resolution_height']})")

    print("\n=== [5] Detection Settings ===")
    status, body = request("/api/settings/detection", token=token)
    assert status == 200
    print(f"✓ Detection settings: Object conf={body['object_confidence']}, Weapon conf={body['weapon_confidence']}, Face threshold={body['face_similarity_threshold']}")

    print("\n=== [6] System Health & AI Models ===")
    status, body = request("/api/system/health", token=token)
    assert status == 200
    print(f"✓ System Health: CPU={body['cpu_percent']}%, RAM={body['ram_percent']}% ({body['ram_used_gb']}GB/{body['ram_total_gb']}GB)")
    print("  Models Status:")
    for mod_name, mod_info in body["ai_engine"]["models"].items():
        print(f"  - {mod_name}: loaded={mod_info['loaded']}, model={mod_info['model']}, device={mod_info['device']}")

    print("\n=== [7] Analytics Dashboard Metrics ===")
    status, body = request("/api/analytics/dashboard?period=today", token=token)
    assert status == 200
    print(f"✓ Dashboard KPIs: Total Incidents={body['total_incidents_today']}, Weapons={body['weapon_alerts']}, Intrusions={body['intrusion_alerts']}")

    print("\n=== [8] Real AI Image Inference Pipeline ===")
    sample_img = Path(__file__).resolve().parents[2] / "storage" / "samples" / "bus.jpg"
    if sample_img.exists():
        img_bytes = sample_img.read_bytes()
        status, body = request("/api/events/ai/analyze-image", method="POST", token=token, files={
            "file": ("bus.jpg", img_bytes, "image/jpeg")
        })
        assert status == 200
        print(f"✓ Real AI Inference on bus.jpg ({body['width']}x{body['height']}):")
        print(f"  - Objects detected: {len(body['objects'])}")
        for obj in body["objects"][:4]:
            print(f"    • {obj['label']} ({obj['confidence']*100:.1f}%)")
        print(f"  - Weapons detected: {len(body['weapons'])}")
        print(f"  - Faces detected: {len(body['faces'])}")
    else:
        print(f"⚠ {sample_img} not found, skipping image inference")

    print("\n=== [9] Emergency Contacts & SMS Logs ===")
    status, body = request("/api/settings/contacts", token=token)
    assert status == 200
    print(f"✓ Emergency contacts configured: {len(body)} contact(s)")
    for c in body:
        print(f"  - {c['name']} ({c['mobile_number']}) | Role: {c['role']}")

    print("\n=== [10] Security Events & PDF/CSV Export ===")
    status, body = request("/api/events/export/csv", token=token)
    assert status == 200
    print(f"✓ CSV Export valid ({len(body)} bytes)")
    status, body = request("/api/events/export/pdf", token=token)
    assert status == 200 and body[:4] == b"%PDF"
    print(f"✓ PDF Export valid ({len(body)} bytes, header: %PDF)")

    print("\n=======================================================")
    print(">>> ALL 10 E2E SMOKE TESTS COMPLETED SUCCESSFULLY! <<<")
    print("=======================================================")

if __name__ == "__main__":
    run_smoke_test()
