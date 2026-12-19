# Session Authentication and Report Permissions Implementation Plan

> Fictional worked example. Commands are unexecuted. Only on explicit implementation load system-design-execute. The GitHub correction loop requires separate scope.

**Goal:** Allow active staff accounts with the appropriate permission to browse reports through a browser session.

**Architecture:** Django owns authentication, CSRF and database sessions. The reports view checks access on every request before invoking the existing renderer.

**Tech Stack:** Python 3.12, Django 5.2, PostgreSQL 16, Django TestCase.

**Spec:** [Project assumptions and contract](#project-assumptions-and-contract) in this example.

## Global Constraints

- Use the existing User, ModelBackend and reports.Report model. Add no dependencies or migrations.
- Keep production traffic HTTPS only. Never log passwords, CSRF values or session IDs.
- Run commands beside `manage.py` in the activated environment with an isolated test database.

## Review Focus

- An external next URL must leave the user on the local reports page.
- Inactive accounts receive the same error as incorrect passwords.
- A pre-login session key must lose access after login.
- Permission removal takes effect on the next request.
- Replaying a logged-out cookie must fail.

## Project assumptions and contract

The internal portal already has auth, contenttypes, sessions, app templates and middleware for sessions, CSRF and authentication in that order. Its gateway restricts the entire portal to employees and throttles login attempts. Keep that restriction during rollout. The only reports route is `GET /reports/` named `reports:list`, served by `reports.views.report_list`. Existing staff have Django accounts. The admin manages `reports.view_report` through groups. Active superusers retain Django's standard permission override.

`config/settings.py` owns cookie policy. `config/urls.py` owns account routes. Create `reports/templates/registration/login.html` for credentials and edit `reports/templates/reports/list.html` for sign-out. Extend `reports/views.py` for authorization. Create `reports/tests/test_sessions.py` for the browser flow and update `reports/tests/test_list.py` for access and rendering.

Run `python manage.py migrate --check` and `python manage.py test reports` first. Expect both to exit zero. Execute tasks in order and deploy together.

---

## Release and rollback

- [ ] Assign the viewer group to approved staff in admin. In staging verify login, 403 for an unassigned staff account, sign-out and browser back followed by reload. Check the session cookie flags in browser storage.
- [ ] Deploy together behind the gateway. If access checks fail, block `/reports/` at the gateway before restoring the previous build. Keep reports blocked until a corrected build passes the matrix. Preserve session tables and group assignments.

## Task 1: Establish the login session

**Interfaces:** Consume Django AuthenticationForm and LoginView. Produce `GET /accounts/login/` (200) and form POST with `username`, `password`, optional `next` (302 success, 200 invalid).

- [ ] In `reports/tests/test_sessions.py` create `SessionTests(TestCase)` with active staff user `ana` and test password `sample-pass`. Write `test_login_rotates` using the following assertions.

```python
session = self.client.session
session["cart"] = 1
session.save()
old = session.session_key
response = self.client.post("/accounts/login/", {
    "username": "ana", "password": "sample-pass", "next": "https://other.invalid/"
}, secure=True)
self.assertRedirects(response, "/reports/", fetch_redirect_response=False)
self.assertNotEqual(old, self.client.session.session_key)
self.assertFalse(Session.objects.filter(pk=old).exists())
self.assertEqual(self.client.session["_auth_user_id"], str(self.user.pk))
```

- [ ] Add `test_invalid` comparing `response.context["form"].non_field_errors()` for wrong password and disabled user with valid password. Require status 200, equal nonempty errors and no `_auth_user_id`. In `test_csrf` use `Client(enforce_csrf_checks=True)`, require GET 200 and POST without token 403.
- [ ] Run `python manage.py test reports.tests.test_sessions`. Expect login 404.
- [ ] In settings select `django.contrib.sessions.backends.db`, set `SESSION_COOKIE_AGE = 28800`, `SESSION_SAVE_EVERY_REQUEST = False`, both session and CSRF cookies Secure and SameSite Lax, session HttpOnly. Set `LOGIN_URL = "login"` and `LOGIN_REDIRECT_URL = "reports:list"`.
- [ ] Register `path("accounts/login/", LoginView.as_view(), name="login")`. Render a POST form with `{% csrf_token %}`, `{{ form.as_p }}`, escaped hidden `next` and submit button. Leave redirect validation to Django.
- [ ] Repeat `python manage.py test reports.tests.test_sessions`. Expect all green.
- [ ] Run `git add config/settings.py config/urls.py reports/templates/registration/login.html reports/tests/test_sessions.py` then `git commit -m "Add CSRF-protected session login"`.

**Final command** (repository root, with the task prerequisites active): `python manage.py test reports.tests.test_sessions`. Expected: exit 0 and all named scenarios above pass.

## Task 2: Authorize report reads

**Interfaces:** Consume Task 1 login. Preserve `report_list(request: HttpRequest) -> HttpResponse` and its successful response body.

- [ ] In `reports/tests/test_list.py` add `test_access_matrix`. Start anonymous, then force-login staff without permission, grant `Permission.objects.get(content_type__app_label="reports", codename="view_report")`, then revoke it. Assert in sequence with fresh GETs.

```python
self.assertRedirects(self.client.get("/reports/"), "/accounts/login/?next=/reports/")
# After force_login
self.assertEqual(self.client.get("/reports/").status_code, 403)
# After user.user_permissions.add(permission)
self.assertEqual(self.client.get("/reports/").status_code, 200)
# After user.user_permissions.remove(permission)
self.assertEqual(self.client.get("/reports/").status_code, 403)
```

- [ ] Add `test_nonstaff_denied` with active nonstaff user holding the permission and expect 403. Authenticate existing rendering tests as permitted staff.
- [ ] Run `python manage.py test reports.tests.test_list`. Expect anonymous 200 instead of redirect.
- [ ] In `reports/views.py` decorate with outer `@login_required` and inner `@permission_required("reports.view_report", raise_exception=True)`. Raise `PermissionDenied` for nonstaff before querying reports. Apply outermost `@never_cache`.
- [ ] Repeat `python manage.py test reports.tests.test_list`. Expect all green.
- [ ] Run `git add reports/views.py reports/tests/test_list.py` then `git commit -m "Require staff and view permission for reports"`.

**Final command** (repository root, with the task prerequisites active): `python manage.py test reports.tests.test_list`. Expected: exit 0 and all named scenarios above pass.

## Task 3: End sessions safely

**Interfaces:** Consume authenticated report page. Produce `POST /accounts/logout/` named `logout` with 302 to login.

- [ ] Add `test_logout` to SessionTests with permitted staff and CSRF-enforcing client `c`. Force login, GET reports and save `old = c.cookies["sessionid"].value`.

```python
url = "/accounts/logout/"
self.assertEqual(c.get(url).status_code, 405)
self.assertEqual(c.post(url).status_code, 403)
r = c.post(url, {"csrfmiddlewaretoken": c.cookies["csrftoken"].value})
self.assertRedirects(r, "/accounts/login/")
c.cookies["sessionid"] = old
self.assertEqual(c.get("/reports/").status_code, 302)
```

- [ ] Run `python manage.py test reports.tests.test_sessions`. Expect logout 404.
- [ ] Register `LogoutView.as_view(next_page="login")` in `config/urls.py` under the stated path. Add a POST form targeting `{% url 'logout' %}` with CSRF token and Sign out button in the list template.
- [ ] Run `python manage.py test` and `python manage.py makemigrations --check --dry-run`. Expect green and no changes.
- [ ] Run `git add config/urls.py reports/templates/reports/list.html reports/tests/test_sessions.py` then `git commit -m "Invalidate sessions on POST logout"`.

**Final command** (repository root, with the task prerequisites active): `python manage.py test`. Expected: exit 0 and all named scenarios above pass.
