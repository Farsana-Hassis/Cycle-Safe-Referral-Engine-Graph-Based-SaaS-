# Cycle-Safe Referral Engine — Claude Code Spec

## Project overview

Build a backend-heavy referral system that guarantees zero cyclic referrals using a
Directed Acyclic Graph (DAG) model, with a minimal React dashboard. Users are nodes,
referrals are directed edges (child → parent). Every new user can have exactly one
parent — the person whose referral code they used to sign up. The system must detect
and reject cycles in real time (<100ms), propagate rewards asynchronously, and expose
a dashboard for monitoring.

---

## Tech stack

| Layer | Choice | Reason |
|---|---|---|
| Backend | Python 3.11 + FastAPI | Async-first, auto Swagger at /docs |
| Task queue | Celery + Redis broker | Async reward distribution |
| Cache | Redis | O(1) ancestor set lookups |
| Database | PostgreSQL 15 | Recursive CTEs, advisory locks, ltree |
| Frontend | React 18 + Vite | Minimal dashboard |
| Graph UI | react-flow | Node/edge visualization |
| ORM | SQLAlchemy 2.0 async | Async DB sessions |
| Migrations | Alembic | Schema versioning |
| Seed | Python script | Realistic test data |

---

## Directory structure

```
referral-engine/
├── backend/
│   ├── app/
│   │   ├── main.py               # FastAPI app, routers registered here
│   │   ├── config.py             # Settings via pydantic-settings
│   │   ├── database.py           # Async SQLAlchemy engine + session
│   │   ├── redis_client.py       # Redis connection singleton
│   │   ├── models/
│   │   │   ├── user.py           # User ORM model
│   │   │   ├── referral.py       # Referral ORM model
│   │   │   ├── reward.py         # Reward ORM model
│   │   │   └── fraud_flag.py     # FraudFlag ORM model
│   │   ├── schemas/
│   │   │   ├── referral.py       # Pydantic request/response schemas
│   │   │   ├── user.py
│   │   │   └── dashboard.py
│   │   ├── routers/
│   │   │   ├── referral.py       # POST /referral/claim
│   │   │   ├── user.py           # GET /user/{id}/graph, /rewards
│   │   │   ├── fraud.py          # GET /fraud/flags
│   │   │   └── dashboard.py      # GET /dashboard/metrics
│   │   ├── services/
│   │   │   ├── cycle_detection.py  # Redis check + PostgreSQL CTE fallback
│   │   │   ├── fraud.py            # Self-referral, velocity, duplicate checks
│   │   │   └── rewards.py          # Ancestor walk + reward calculation
│   │   ├── tasks/
│   │   │   └── reward_tasks.py   # Celery task: distribute_rewards
│   │   └── celery_app.py         # Celery app instance
│   ├── alembic/
│   │   └── versions/             # Migration files
│   ├── seed.py                   # Seed script
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── src/
    │   ├── App.jsx
    │   ├── pages/
    │   │   ├── Dashboard.jsx     # Metrics panel
    │   │   ├── GraphView.jsx     # react-flow tree
    │   │   ├── FraudMonitor.jsx  # Rejected referrals table
    │   │   └── ActivityFeed.jsx  # Recent events, polls every 5s
    │   ├── components/
    │   │   └── MetricCard.jsx
    │   └── api/
    │       └── client.js         # Axios base client
    ├── package.json
    └── vite.config.js
```

---

## Database schema

### Design rule
Every table uses a `BIGSERIAL` auto-increment integer as the true primary key and
foreign key target. A `UUID` column sits alongside it as a public-facing identifier
(exposed in APIs, never used in joins). This keeps joins fast (integer comparison)
while keeping IDs opaque to end users (UUID in responses).

### users
```sql
CREATE TABLE users (
    id              BIGSERIAL PRIMARY KEY,
    uuid            UUID UNIQUE NOT NULL DEFAULT gen_random_uuid(),  -- public-facing id
    email           TEXT UNIQUE NOT NULL,
    name            TEXT NOT NULL,
    referral_code   TEXT UNIQUE NOT NULL,   -- 8-char uppercase random string
    referred_by     BIGINT REFERENCES users(id),  -- NULL = root node
    reward_balance  NUMERIC(12,2) DEFAULT 0,
    status          TEXT DEFAULT 'active',  -- active | flagged | suspended
    created_at      TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX idx_users_referred_by   ON users(referred_by);
CREATE INDEX idx_users_referral_code ON users(referral_code);
CREATE INDEX idx_users_uuid          ON users(uuid);
```

### referrals
```sql
CREATE TABLE referrals (
    id          BIGSERIAL PRIMARY KEY,
    uuid        UUID UNIQUE NOT NULL DEFAULT gen_random_uuid(),  -- public-facing id
    child_id    BIGINT NOT NULL REFERENCES users(id),
    parent_id   BIGINT NOT NULL REFERENCES users(id),
    status      TEXT DEFAULT 'valid',   -- valid | rejected
    created_at  TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX idx_referrals_parent ON referrals(parent_id);
CREATE INDEX idx_referrals_child  ON referrals(child_id);
```

### rewards
```sql
CREATE TABLE rewards (
    id          BIGSERIAL PRIMARY KEY,
    uuid        UUID UNIQUE NOT NULL DEFAULT gen_random_uuid(),  -- public-facing id
    user_id     BIGINT NOT NULL REFERENCES users(id),
    referral_id BIGINT NOT NULL REFERENCES referrals(id),
    amount      NUMERIC(10,2) NOT NULL,
    depth_level INT NOT NULL,           -- 1 = direct referrer, 2 = grandparent, etc.
    created_at  TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX idx_rewards_user     ON rewards(user_id);
CREATE INDEX idx_rewards_referral ON rewards(referral_id);
```

### fraud_flags
```sql
CREATE TABLE fraud_flags (
    id                    BIGSERIAL PRIMARY KEY,
    uuid                  UUID UNIQUE NOT NULL DEFAULT gen_random_uuid(),
    user_id               BIGINT REFERENCES users(id),
    attempted_referrer_id BIGINT REFERENCES users(id),
    reason                TEXT NOT NULL,  -- cycle | self_referral | velocity | duplicate
    detail                TEXT,           -- human-readable detail
    created_at            TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX idx_fraud_flags_user ON fraud_flags(user_id);
```

### activity_log
```sql
CREATE TABLE activity_log (
    id         BIGSERIAL PRIMARY KEY,
    event      TEXT NOT NULL,   -- referral_completed | reward_distributed | fraud_detected
    actor_id   BIGINT REFERENCES users(id),
    detail     TEXT,
    created_at TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX idx_activity_log_created ON activity_log(created_at DESC);
```

---

## Reward configuration

Stored in config.py or environment variables:

```
REWARD_DEPTH=3              # How many levels up to pay
REWARD_LEVEL_1=50.00        # Direct referrer reward (fixed amount in ₹)
REWARD_LEVEL_2=20.00        # Grandparent reward
REWARD_LEVEL_3=10.00        # Great-grandparent reward
VELOCITY_LIMIT=10           # Max referrals a user can generate per minute
```

---

## Core logic specifications

### Referral code generation

```python
import secrets, string

def generate_referral_code() -> str:
    chars = string.ascii_uppercase + string.digits
    return ''.join(secrets.choice(chars) for _ in range(8))
```

Must be unique — retry on collision.

---

### Fraud checks (run first, before any DB lock)

Run these in order. Reject immediately on first failure.

1. **Duplicate email** — if the email already exists in users table → reject, reason: `duplicate`
2. **Self-referral** — if referral_code belongs to the same email → reject, reason: `self_referral`
3. **Velocity limit** — check Redis key `velocity:{referrer.id}` using integer id (TTL 60s). If count >= VELOCITY_LIMIT → reject, reason: `velocity`. Otherwise INCR and set TTL if key is new.

---

### Cycle detection (the critical path)

All cycle detection uses integer `id` values internally — never UUIDs.
UUIDs are only used at the API boundary (request/response).

```
FUNCTION is_cycle(referrer_int_id: int, new_user_int_id: int) -> bool:

  1. Acquire pg_advisory_xact_lock(referrer_int_id) inside a DB transaction
     — integer id passed directly, advisory lock is integer-native

  2. Check Redis:
     key = f"ancestors:{referrer_int_id}"
     IF key exists:
       return SISMEMBER(key, new_user_int_id)   ← O(1), microseconds
     ELSE:
       go to step 3

  3. PostgreSQL recursive CTE fallback (all integer joins, fast):
     WITH RECURSIVE ancestors AS (
       SELECT referred_by FROM users WHERE id = :referrer_int_id
       UNION ALL
       SELECT u.referred_by FROM users u
       JOIN ancestors a ON u.id = a.referred_by
       WHERE a.referred_by IS NOT NULL
     )
     SELECT array_agg(referred_by) FROM ancestors;

     Cache result in Redis:
     SADD f"ancestors:{referrer_int_id}" <all ancestor int ids>
     EXPIRE f"ancestors:{referrer_int_id}" 86400   ← 24hr TTL

  4. Return True if new_user_int_id appears in ancestor set, else False
```

If cycle detected:
- Insert fraud_flag row (reason: `cycle`)
- Set new user as root (referred_by = NULL)
- Return 422 with error detail

---

### POST /referral/claim — full sequence

```
Request body:
  name: str
  email: str
  referral_code: str          ← the referrer's 8-char code

Response (success):
  uuid: str                   ← new user's public UUID (never expose int id)
  referral_code: str          ← new user's own code
  message: str

Sequence:
  1. Resolve referrer from referral_code
       SELECT id, uuid, email FROM users WHERE referral_code = :code
       If not found → 404
       Internal variable: referrer_int_id = referrer.id

  2. Run fraud checks (duplicate, self-referral, velocity)
       All checks use referrer.id (int) and new email
       If any fail → 422 + fraud_flag inserted (user_id, attempted_referrer_id = int FKs)

  3. Run cycle detection with DB lock
       Pass referrer_int_id to is_cycle()
       If cycle → 422 + fraud_flag inserted + create user as root (referred_by = NULL)

  4. Create user record
       referred_by = referrer.id   ← integer FK
       uuid = gen_random_uuid()    ← generated by DB default

  5. Insert referral row
       child_id = new_user.id      ← integer FK
       parent_id = referrer.id     ← integer FK

  6. Update Redis ancestor set using integer ids:
       SADD f"ancestors:{new_user.id}" referrer.id + all of referrer's ancestors
       (copy referrer's ancestor set and add referrer.id itself)
       All values in the Redis SET are integers stored as strings

  7. Enqueue Celery task:
       distribute_rewards.delay(new_user.id, referral.id)
       Pass integer ids — Celery tasks never receive UUIDs

  8. Return 200:
       { uuid: new_user.uuid, referral_code: new_user.referral_code, message: "..." }
       Never return the integer id in any API response
```

Total synchronous time target: **< 100ms**

---

### Celery task: distribute_rewards

All internal operations use integer ids. Never pass UUIDs into Celery tasks.

```
TASK distribute_rewards(new_user_int_id: int, referral_int_id: int):

  Walk up ancestor chain using integer referred_by FK, pay each level:

  current_id = SELECT referred_by FROM users WHERE id = new_user_int_id
  depth = 1

  WHILE current_id is not None AND depth <= REWARD_DEPTH:
    amount = REWARD_LEVELS[depth]
    INSERT INTO rewards (user_id=current_id, referral_id=referral_int_id,
                         amount, depth_level=depth)
    UPDATE users SET reward_balance += amount WHERE id = current_id
    INSERT INTO activity_log (event='reward_distributed', actor_id=current_id, detail=...)

    current_id = SELECT referred_by FROM users WHERE id = current_id
    depth += 1

  INSERT INTO activity_log (event='referral_completed', actor_id=new_user_int_id, ...)
```

---

## API endpoints

### ID convention in URLs
All API endpoints use the **UUID** in URL paths — never the integer id.
The integer id is internal only and must never appear in any response body or URL.

### POST /referral/claim
- Body: `{ name, email, referral_code }`
- Returns: `{ uuid, referral_code, message }`
- Errors: 404 (code not found), 422 (fraud/cycle)

### GET /user/{uuid}/graph
- Resolve uuid → integer id internally, then run recursive CTE
- Returns the referral tree rooted at this user
- Shape: `{ uuid, name, referral_code, children: [...recursive] }`
- Use recursive CTE (integer joins) to fetch up to 5 levels deep
- All node objects in response expose uuid, not id

### GET /user/{uuid}/rewards
- Returns: `{ total_balance, rewards: [{ amount, depth_level, created_at }] }`

### GET /fraud/flags
- Query params: `reason`, `from_date`, `to_date`, `limit`, `offset`
- Returns: list of fraud_flag rows with user uuid and referrer uuid (not int ids)

### GET /dashboard/metrics
- Returns:
```json
{
  "total_users": 0,
  "total_referrals": 0,
  "valid_referrals": 0,
  "rejected_referrals": 0,
  "fraud_attempts": 0,
  "total_rewards_distributed": 0.00
}
```

---

## Redis key reference

All Redis keys use **integer ids** — not UUIDs. Integer ids are smaller strings,
faster to hash, and the advisory lock already uses the integer, keeping everything consistent.

| Key pattern | Type | Value | TTL |
|---|---|---|---|
| `ancestors:{user.id}` | SET | integer ids of all ancestors | 24h |
| `velocity:{user.id}` | STRING | referral count in current window | 60s |

Example: `ancestors:42` → SET containing `{1, 7, 15}` (all integer ancestor ids of user 42)

---

## Seed script requirements

File: `backend/seed.py`

Generate:
- 1 root user (Alice, no parent)
- 3 direct children of Alice
- 2 children of each of Alice's children (grandchildren)
- 1 great-grandchild per grandchild
- 3 fraud_flag records: one cycle attempt, one self-referral, one velocity
- Pre-populate Redis ancestor sets for all seeded users
- Print a summary table when done

Run with: `python seed.py`

---

## Environment variables

```env
# backend/.env
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/referral_db
REDIS_URL=redis://localhost:6379/0
CELERY_BROKER_URL=redis://localhost:6379/1
CELERY_RESULT_BACKEND=redis://localhost:6379/2

REWARD_DEPTH=3
REWARD_LEVEL_1=50.00
REWARD_LEVEL_2=20.00
REWARD_LEVEL_3=10.00
VELOCITY_LIMIT=10

SECRET_KEY=change-me-in-production
```

---

## Frontend requirements

### Pages

**Dashboard.jsx**
- Fetches GET /dashboard/metrics on mount and every 5 seconds
- Displays 6 metric cards: total users, total referrals, valid, rejected, fraud attempts, total rewards

**GraphView.jsx**
- Input: user UUID text field (not integer id — UUID is the public identifier)
- Fetches GET /user/{uuid}/graph on submit
- Renders tree using react-flow
- Nodes show user name + referral_code + uuid (truncated to 8 chars for display)
- Depth shown by vertical level
- At least 3 levels visible

**FraudMonitor.jsx**
- Fetches GET /fraud/flags
- Table columns: user email, reason, detail, timestamp
- Color-code rows by reason (red=cycle, amber=velocity, gray=duplicate)

**ActivityFeed.jsx**
- Polls GET /dashboard/metrics every 5s for simplicity
- Shows last 20 events from activity_log table
- Each row: event type + detail + timestamp

### API client

```js
// frontend/src/api/client.js
import axios from 'axios';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000',
});

export default api;
```

---

## Running the project

```bash
# Backend
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
python seed.py
uvicorn app.main:app --reload --port 8000

# Celery worker (separate terminal)
celery -A app.celery_app worker --loglevel=info

# Frontend
cd frontend
npm install
npm run dev
```

Swagger UI available at: http://localhost:8000/docs

---

## Key constraints to enforce

- One parent per user — enforced at DB level (`referred_by BIGINT` FK, set once at creation)
- Referral codes are used exactly once per signup — new user gets their own fresh code
- Cycle detection must run inside a DB transaction with advisory lock — no exceptions
- Reward distribution must never block the API response — always via Celery
- Redis ancestor sets must be updated immediately after a valid edge is committed, before returning 200
- All fraud rejections must insert a fraud_flag row — no silent failures
- **Integer ids are internal only** — all API responses and URL paths use the `uuid` field
- **ORM models** must expose both `id` (BIGSERIAL, internal) and `uuid` (UUID, public). Pydantic schemas must never include `id` in their output fields — only `uuid`

### SQLAlchemy model pattern (follow this exactly)

```python
from sqlalchemy import BigInteger, Column, Text, Numeric, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
import uuid as uuid_module

class User(Base):
    __tablename__ = "users"

    id             = Column(BigInteger, primary_key=True, autoincrement=True)
    uuid           = Column(UUID(as_uuid=True), unique=True, nullable=False,
                            default=uuid_module.uuid4)
    email          = Column(Text, unique=True, nullable=False)
    name           = Column(Text, nullable=False)
    referral_code  = Column(Text, unique=True, nullable=False)
    referred_by    = Column(BigInteger, ForeignKey("users.id"), nullable=True)
    reward_balance = Column(Numeric(12, 2), default=0)
    status         = Column(Text, default="active")
    created_at     = Column(TIMESTAMPTZ, server_default=func.now())
```

Same pattern for Referral, Reward, FraudFlag — `id` is BIGSERIAL PK, all FKs are BigInteger,
`uuid` is a separate UUID column with a default.

---

## Bonus features (implement after core is complete)

1. **Temporal expiry** — add `expires_at` to referrals table. A cron Celery beat task marks expired referrals and excludes them from reward walks.

2. **Simulation tool** — endpoint `POST /simulate/rewards` accepts `{ referral_code, depth, level_amounts[] }` and returns projected reward cost without writing anything to DB.

3. **WebSocket activity feed** — replace polling with a WebSocket at `ws://localhost:8000/ws/activity` that pushes events as Celery tasks complete.

4. **Secondary edges** — allow non-reward referral edges for analytics. Add `edge_type: primary | secondary` to referrals table. Cycle detection only enforces primary edges.
