# Public App Download Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Expose `vf_admin/download_path/app` as a public static directory so APK assets can be downloaded directly from `/dev-api/app/...` without login.

**Architecture:** Extend the existing static file mounting layer in `sub_applications/staticfiles.py` by keeping the current `/profile` mount and adding a public `/app` mount that resolves to `vf_admin/download_path/app`, where the APK already lives. Cover the new behavior with a focused test that proves the APK asset is served from `/app/...`.

**Tech Stack:** FastAPI, Starlette `StaticFiles`, Python `unittest`, FastAPI `TestClient`

---

### Task 1: Public Static Mount

**Files:**
- Create: `management-system/ruoyi-fastapi-backend/tests/test_public_app_staticfiles.py`
- Modify: `management-system/ruoyi-fastapi-backend/sub_applications/staticfiles.py`
- Test: `management-system/ruoyi-fastapi-backend/tests/test_public_app_staticfiles.py`

- [ ] **Step 1: Write the failing test**

```python
def test_mount_staticfiles_serves_public_app_apk(self):
    app = FastAPI()
    mount_staticfiles(app)
    client = TestClient(app)

    response = client.get('/app/android/__UNI__502F1B1__20260426095437.apk')

    self.assertEqual(response.status_code, 200)
    self.assertGreater(int(response.headers.get('content-length', '0')), 0)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests.test_public_app_staticfiles.PublicAppStaticFilesTestCase.test_mount_staticfiles_serves_public_app_apk`
Expected: FAIL because `/app/...` is not mounted yet and returns `404`.

- [ ] **Step 3: Write minimal implementation**

```python
BACKEND_ROOT = Path(__file__).resolve().parents[1]
PUBLIC_APP_PREFIX = '/app'
PUBLIC_APP_DIRECTORY = (BACKEND_ROOT / UploadConfig.DOWNLOAD_PATH / 'app').resolve()

app.mount(PUBLIC_APP_PREFIX, StaticFiles(directory=str(PUBLIC_APP_DIRECTORY)), name='public-app')
```

Keep the existing `/profile` mount unchanged.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m unittest tests.test_public_app_staticfiles.PublicAppStaticFilesTestCase.test_mount_staticfiles_serves_public_app_apk`
Expected: PASS.

- [ ] **Step 5: Run focused regression verification**

Run: `python -m unittest tests.test_public_app_staticfiles -v`
Expected: PASS with the public APK route still serving correctly.
