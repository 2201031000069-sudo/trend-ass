# Security

## Authentication & Authorization

### JWT-Based Auth Flow

The system uses JSON Web Tokens (JWT) for stateless authentication with two token types:

| Token | Lifetime | Purpose |
|-------|----------|---------|
| **Access Token** | 30 minutes (configurable) | API authentication |
| **Refresh Token** | 7 days (configurable) | Obtain new access tokens |

### Endpoints

| Endpoint | Auth Required | Description |
|----------|---------------|-------------|
| `POST /api/v1/auth/signup` | No | Register new user |
| `POST /api/v1/auth/login` | No | Authenticate, get tokens |
| `POST /api/v1/auth/refresh` | No* | Refresh expired access token |
| `POST /api/v1/auth/logout` | Yes | Invalidate refresh token |
| `GET /api/v1/auth/me` | Yes | Get current user profile |
| `PATCH /api/v1/auth/me` | Yes | Update current user profile |

*\*Refresh requires a valid refresh token (not expired, not revoked)*

### Implementation

**Files:**
- `backend/app/core/security.py` — Token creation, decoding, password hashing
- `backend/app/models/user.py` — User ORM model
- `backend/app/models/session.py` — Session ORM model for refresh tokens

**Password Hashing:**
```python
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
```

**Token Creation:**
```python
def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire, "type": "access"})
    return jwt.encode(to_encode, SECRET_KEY, algorithm="HS256")
```

**Token Payload:**
```json
{
  "sub": "user-uuid",
  "email": "user@example.com",
  "username": "trader42",
  "exp": 1717843200,
  "type": "access"
}
```

### Authorization Flow

```
Request → OAuth2PasswordBearer (extracts Bearer token)
  → decode_token() (validates JWT signature + expiry)
    → get_current_user() (checks token type is "access")
      → get_current_active_user() (returns user dict)
        → Route handler receives user info
```

---

## Token Management

### Refresh Token Rotation

Each refresh token can be used only once. When a token is refreshed:

1. The old refresh token is marked as `is_active = False` in the `sessions` table
2. A new refresh token is issued and stored as a new session record
3. If a compromised refresh token is used, the original is invalidated

### Token Validation

```python
def decode_token(token: str) -> dict[str, Any]:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        raise HTTPException(status_code=401, detail="Could not validate credentials")
```

### Logout

On explicit logout, the refresh token is marked inactive:

```python
db_session.is_active = False
```

---

## Rate Limiting

### Nginx Rate Limiting

The production Nginx configuration enforces:

```nginx
limit_req_zone $binary_remote_addr zone=api_limit:10m rate=30r/s;
```

- **API endpoints:** 30 requests/second with burst of 50
- **WebSocket:** 30 requests/second with burst of 20
- **Zone size:** 10MB (tracks ~160,000 unique IPs)

### Application Rate Limiting

The backend has application-level rate limiting via `backend/app/core/rate_limit.py`:

**Configuration** (`.env`):
```ini
RATE_LIMIT_WINDOW_SECONDS=60
RATE_LIMIT_MAX_REQUESTS=100
```

- **Window:** 60 seconds
- **Max requests:** 100 per window per client
- **Storage:** Redis (keys prefixed with `rate_limit:`)

---

## Input Validation

### API Layer

- **Pydantic schemas** validate all request bodies (type checks, constraints, optional fields)
- **Query parameters** validated with FastAPI's built-in validation (e.g., `Query(min_length=1, max_length=100)` for search)
- **File uploads** restricted to specific extensions (`.txt`, `.md`, `.pdf`, `.csv`, `.json`, `.html`)

### Database Layer

- **SQLAlchemy ORM** with parameterized queries prevents SQL injection
- **No raw SQL** in application code (all queries via ORM or `text()` with bind parameters)

### WebSocket Layer

- **Authentication required** before any message processing
- **Empty message rejection** with error response
- **JSON parsing** with error handling

---

## Secrets Management

### Environment Variables

All secrets are configured via environment variables in `.env`:

| Secret | Purpose | Default Warning |
|--------|---------|----------------|
| `SECRET_KEY` | JWT signing key | `change-me-in-production` — **MUST be changed** |
| `OPENAI_API_KEY` | OpenAI API access | Empty — **MUST be set** |
| `UPSTOX_API_KEY` | Upstox API access | Empty |
| `UPSTOX_API_SECRET` | Upstox API secret | Empty |
| `DATABASE_URL` | Database connection | Contains password |

### Production Guidelines

1. **Generate a strong SECRET_KEY:**
   ```bash
   openssl rand -hex 32
   ```

2. **Never commit `.env` to version control** (`.env` is in `.gitignore`)

3. **Use Docker secrets** or a secrets manager (e.g., HashiCorp Vault, AWS Secrets Manager) in production

4. **Rotate secrets periodically** — especially `SECRET_KEY` and API keys

---

## Data Protection

### Password Storage

- **Algorithm:** bcrypt (via `passlib`)
- **Salt:** Auto-generated per password
- **Storage:** `hashed_password` column in `users` table
- **Never stored:** Plaintext passwords

### Database

- **PostgreSQL** with standard security practices
- **Parameterized queries** prevent SQL injection
- **Connection pooling** with `asyncpg` (server-side)
- **Port binding:** Production database port bound to `127.0.0.1` only (not exposed externally)

### API Responses

- **No sensitive data** in error messages (generic "Invalid credentials" instead of "User not found")
- **No password exposure** in any response
- **Token expiry** enforced for both access and refresh tokens

---

## CORS Configuration

**Configuration** (`.env`):
```ini
CORS_ORIGINS=["http://localhost:3000", "http://localhost:5173"]
```

**Implementation** (`backend/app/middleware/cors.py`):

```python
def setup_cors(app: FastAPI) -> None:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )
```

**Production:** Set `CORS_ORIGINS` to your frontend domain only (e.g., `["https://tradingcopilot.example.com"]`).

### Security Headers (Nginx)

```nginx
add_header X-Frame-Options "SAMEORIGIN" always;
add_header X-Content-Type-Options "nosniff" always;
add_header X-XSS-Protection "1; mode=block" always;
add_header Referrer-Policy "strict-origin-when-cross-origin" always;
```

### WebSocket CORS

WebSocket connections are authenticated via a JWT token sent as the first message after connection (not via URL parameters or headers), avoiding CORS preflight issues.

---

## Additional Security Considerations

### Production Checklist

- [ ] `SECRET_KEY` replaced with a strong random value
- [ ] `DEBUG=false` in `.env`
- [ ] `CORS_ORIGINS` restricted to frontend domain
- [ ] Database passwords changed from defaults
- [ ] SSL/TLS enabled (Nginx with Let's Encrypt)
- [ ] `/metrics` endpoint blocked from public access
- [ ] Rate limiting configured appropriately
- [ ] Database port bound to localhost only
- [ ] Regular backups configured
- [ ] Monitoring alerts set up for error spikes

### Monitoring Security

- **Prometheus** metrics endpoint (`/metrics`) is blocked in Nginx for external access
- **Grafana** requires authentication (default: admin/admin — change in production)
- **Exporter ports** (9187, 9121) should not be exposed publicly

### Dependency Security

Dependencies are pinned to specific versions in `requirements.txt`. Regularly update and audit:

```bash
pip audit                     # Check for known vulnerabilities
pip list --outdated           # Check for newer versions
```
