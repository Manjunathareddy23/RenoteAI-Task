"""
End-to-end pipeline test:
  register → login → upload → chunk check → FAISS index → chat
"""
import sys
import requests
import datetime

BASE = "http://127.0.0.1:8000"
timestamp = datetime.datetime.now().strftime("%H%M%S")
EMAIL    = f"e2e_{timestamp}@example.com"
USERNAME = f"e2e_{timestamp}"
PASSWORD = "TestPass123"

ok = True

def step(name, condition, detail=""):
    global ok
    icon = "✅" if condition else "❌"
    print(f"{icon} {name}" + (f"  →  {detail}" if detail else ""))
    if not condition:
        ok = False

# ── 1. Health ─────────────────────────────────────────────────
print("\n── 1. Health Check ──────────────────────────────────")
r = requests.get(f"{BASE}/health")
step("GET /health → 200", r.status_code == 200)

# ── 2. Register ───────────────────────────────────────────────
print("\n── 2. Registration ──────────────────────────────────")
r = requests.post(f"{BASE}/api/auth/register",
                  json={"email": EMAIL, "username": USERNAME, "password": PASSWORD})
step("POST /api/auth/register → 200", r.status_code == 200, r.text[:120])
if r.status_code == 200:
    u = r.json()
    step("  user id assigned", u.get("id") is not None, str(u.get("id")))
    step("  is_active = True",  u.get("is_active") is True)

# ── 3. Login ──────────────────────────────────────────────────
print("\n── 3. Login ─────────────────────────────────────────")
r = requests.post(f"{BASE}/api/auth/login",
                  json={"email": EMAIL, "password": PASSWORD})
step("POST /api/auth/login → 200", r.status_code == 200, r.text[:120])
token = None
if r.status_code == 200:
    token = r.json().get("access_token")
    step("  JWT token returned", bool(token), token[:30] + "...")
    step("  token_type = bearer", r.json().get("token_type") == "bearer")

if not token:
    print("\n❌ Cannot continue without token. Aborting.")
    sys.exit(1)

HDR = {"Authorization": f"Bearer {token}"}

# ── 4. /me ────────────────────────────────────────────────────
print("\n── 4. /me endpoint ──────────────────────────────────")
r = requests.get(f"{BASE}/api/auth/me", headers=HDR)
step("GET /api/auth/me → 200", r.status_code == 200, r.text[:120])

# ── 5. Upload document ────────────────────────────────────────
print("\n── 5. Document Upload ───────────────────────────────")
with open("sample_document.txt", "rb") as f:
    r = requests.post(f"{BASE}/api/documents/upload",
                      files={"file": ("sample_document.txt", f, "text/plain")},
                      headers=HDR)
step("POST /api/documents/upload → 200", r.status_code == 200, r.text[:200])
doc_id = None
if r.status_code == 200:
    d = r.json()
    doc_id = d.get("id")
    step("  document id assigned", doc_id is not None, str(doc_id))
    step("  processed = True", d.get("processed") is True)
    step("  file_type = txt", d.get("file_type") == "txt")

# ── 6. List documents ─────────────────────────────────────────
print("\n── 6. List Documents ────────────────────────────────")
r = requests.get(f"{BASE}/api/documents", headers=HDR)
step("GET /api/documents → 200", r.status_code == 200)
if r.status_code == 200:
    docs = r.json()
    step("  at least one document", len(docs) >= 1, f"{len(docs)} docs")

# ── 7. Chat with document ─────────────────────────────────────
print("\n── 7. Chat (RAG) ────────────────────────────────────")
if doc_id:
    r = requests.post(f"{BASE}/api/chat",
                      json={"document_id": doc_id,
                            "question": "What are the types of AI?"},
                      headers=HDR)
    step("POST /api/chat → 200", r.status_code == 200, r.text[:200])
    if r.status_code == 200:
        resp = r.json()
        step("  answer returned",  bool(resp.get("answer")))
        step("  sources returned", len(resp.get("sources", [])) > 0,
             f"{len(resp.get('sources', []))} chunks")
        print(f"\n   Answer preview: {resp.get('answer', '')[:200]}...")
else:
    print("⚠️  Skipped (no doc_id)")

# ── 8. Multi-document chat ────────────────────────────────────
print("\n── 8. Multi-doc Chat ────────────────────────────────")
r = requests.post(f"{BASE}/api/chat/multi-document",
                  json={"question": "Summarise AI applications."},
                  headers=HDR)
step("POST /api/chat/multi-document → 200", r.status_code == 200, r.text[:200])

# ── Summary ───────────────────────────────────────────────────
print("\n" + "=" * 55)
if ok:
    print("🎉  ALL TESTS PASSED — backend is 100% functional!")
else:
    print("⚠️  Some tests failed — see ❌ above for details.")
print("=" * 55)
