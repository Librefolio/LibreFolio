# 🧪 API Testing with cURL

How to call LibreFolio's REST API from a terminal with cURL. Every command below runs in a host terminal, against a
server started with `./dev.py server` (port 6040).

## 🔐 Sign in

The API uses session authentication with an HTTP-only cookie named `session`: sign in once, then send the cookie with
every call.

### 1️⃣ Sign in and save the session cookie

```bash
# Sign in (username or email) and save the cookie to /tmp/cookies.txt
curl -v -X POST http://localhost:6040/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"YOUR_USERNAME","password":"YOUR_PASSWORD"}' \
  -c /tmp/cookies.txt
```

The answer carries a `Set-Cookie` header with the session; `-c` saves it. The body (`AuthLoginResponse`, shortened):

```json
{
  "user": {
    "id": 1,
    "username": "anna",
    "email": "anna@example.com",
    "is_active": true,
    "is_superuser": true
  },
  "message": "Login successful"
}
```

### 2️⃣ Send the cookie

`-b` sends the saved cookie:

```bash
curl -s -b /tmp/cookies.txt http://localhost:6040/api/v1/auth/me        # current user
curl -s -b /tmp/cookies.txt http://localhost:6040/api/v1/brokers        # your brokers
curl -s -b /tmp/cookies.txt http://localhost:6040/api/v1/uploads        # uploaded files
```

??? info "Sending the cookie by hand"

    If `-b` does not work, copy the `session` value from the `Set-Cookie` header of the sign-in answer and send it in
    a header:

    ```bash
    curl -s http://localhost:6040/api/v1/auth/me \
      -H "Cookie: session=YOUR_SESSION_TOKEN_HERE"
    ```

---

## 📋 Common endpoints

### 🏥 Health, readiness and version (no sign-in)

```bash
curl http://localhost:6040/api/v1/system/health
# {"status":"ok"}

# Readiness: does the database answer, is its schema at the head revision? (-i shows the status code)
curl -i http://localhost:6040/api/v1/system/ready
# 200: {"status":"ready","checks":{"database":"ok","migrations":"ok"},"database_revision":"<revision>","mode":"normal","app_version":"<version>"}
# 503: {"status":"not_ready","checks":{"database":"ok","migrations":"behind"},"database_revision":"<revision>","mode":"normal","app_version":"<version>"}

# System info: the app version only without the cookie, everything with it
curl http://localhost:6040/api/v1/system/info
# {"app_version":"v1.2.0"}
curl -b /tmp/cookies.txt http://localhost:6040/api/v1/system/info
```

The codes of `/system/ready`: [System Information and Readiness](../architecture/security/endpoints.md#system-info-and-readiness).

### 👤 Your account and settings

```bash
# Current user
curl -b /tmp/cookies.txt http://localhost:6040/api/v1/auth/me

# Read your settings (language, base currency, avatar, interface preferences)
curl -b /tmp/cookies.txt http://localhost:6040/api/v1/settings/user

# Change them: every field is optional (language, base_currency, avatar_url, ui_preferences); an omitted one stays
curl -X PUT -b /tmp/cookies.txt \
  -H "Content-Type: application/json" \
  -d '{"language":"it","base_currency":"EUR","ui_preferences":{"theme":"dark"}}' \
  http://localhost:6040/api/v1/settings/user
```

`ui_preferences` (`theme`, `chart_line_shape`) changes key by key: a key sent with a value is set, a key sent as
`null` is removed and follows the global default again. An unknown field answers `422`.

### 🏦 Brokers

```bash
# List all brokers
curl -b /tmp/cookies.txt http://localhost:6040/api/v1/brokers

# One broker: its fields plus the caller's user_role and user_share_percentage
curl -b /tmp/cookies.txt http://localhost:6040/api/v1/brokers/1
```

### 📥 BRIM (Broker Report Import)

```bash
# List BRIM files
curl -b /tmp/cookies.txt http://localhost:6040/api/v1/brokers/import/files

# Filter by status (uploaded, imported, failed)
curl -b /tmp/cookies.txt "http://localhost:6040/api/v1/brokers/import/files?status=uploaded"

# Filter by broker IDs (repeat the parameter)
curl -b /tmp/cookies.txt "http://localhost:6040/api/v1/brokers/import/files?broker_ids=1&broker_ids=2"

# Upload a report (broker_id is a required form field)
curl -b /tmp/cookies.txt \
  -F "file=@/path/to/report.csv" \
  -F "broker_id=1" \
  http://localhost:6040/api/v1/brokers/import/upload

# The import plugins available
curl -b /tmp/cookies.txt http://localhost:6040/api/v1/brokers/import/plugins
```

### 📁 Uploaded files

```bash
# List uploaded files
curl -b /tmp/cookies.txt http://localhost:6040/api/v1/uploads

# Upload a file
curl -b /tmp/cookies.txt \
  -F "file=@/path/to/image.png" \
  http://localhost:6040/api/v1/uploads

# Download a file, with its original name
curl -b /tmp/cookies.txt -O \
  "http://localhost:6040/api/v1/uploads/file/FILE_ID?download=true"
```

---

## 🧰 Useful cURL flags

| Flag | Description |
|---|---|
| `-s` | Silent mode (no progress bar) |
| `-v` | Verbose (show headers) |
| `-i` | Include response headers |
| `-X METHOD` | HTTP method (GET, POST, PUT, PATCH, DELETE) |
| `-H "Header: value"` | Add a request header |
| `-d 'data'` | Send a request body |
| `-F "file=@path"` | Send a multipart form (file upload) |
| `-b file` | Send cookies from a file |
| `-c file` | Save cookies to a file |
| `-o file` | Save the response to a file |
| `-O` | Save with the remote file name |
| `-w "\n%{http_code}"` | Print the HTTP status code |
| `--compressed` | Ask for gzip and decompress ([Response Compression](overview.md#response-compression)) |

---

## 🧪 Against the test server

The test server uses the test database, on port 6041:

```bash
# Start the server in test mode
./dev.py server --test

# Use port 6041 for every request
curl http://localhost:6041/api/v1/system/health
```

Test users: `e2e_test_user` / `E2eTestPass123!` and `e2e_test_admin` / `E2eAdminPass123!` (after
`./dev.py test db populate`).

---

## 📖 The full API documentation

Start the server with `./dev.py server --debug` and open:

- **Swagger UI**: <http://localhost:6040/api/v1/docs>
- **ReDoc**: <http://localhost:6040/api/v1/redoc>
- **OpenAPI JSON**: <http://localhost:6040/api/v1/openapi.json>

They exist only in debug mode (`LIBREFOLIO_API_DOCS`) and in test mode (port 6041); on any other instance they answer
`404`. `./dev.py api schema` exports the schema without a running server
([Interactive Documentation](index.md#interactive-documentation)).
