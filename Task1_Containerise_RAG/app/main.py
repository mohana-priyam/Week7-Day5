
import os
import json
import logging
import hashlib
import secrets

from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from jose import jwt, JWTError

from sqlalchemy import create_engine, text

from qdrant_client import QdrantClient, models
from fastembed import TextEmbedding


# ==================================================
# 1. CONFIGURATION
# ==================================================

DATABASE_URL = os.getenv("DATABASE_URL")

QDRANT_URL = os.getenv(
    "QDRANT_URL",
    "http://qdrant:6333"
)

JWT_SECRET = os.getenv("JWT_SECRET")

ADMIN_USERNAME = os.getenv(
    "ADMIN_USERNAME",
    "admin"
)

ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD")

COLLECTION = "employee_handbook"

VECTOR_SIZE = 384

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is missing")

if not JWT_SECRET or len(JWT_SECRET) < 32:
    raise RuntimeError("JWT_SECRET must contain at least 32 characters")

if not ADMIN_PASSWORD:
    raise RuntimeError("ADMIN_PASSWORD is missing")


engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True
)

qdrant = QdrantClient(url=QDRANT_URL)

embedding_model = None

security = HTTPBearer()


# ==================================================
# 2. JSON LOGGING
# ==================================================

class JSONFormatter(logging.Formatter):

    def format(self, record):

        return json.dumps({
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),

            "level": record.levelname,

            "message": record.getMessage()
        })


logger = logging.getLogger("rag")

logger.setLevel(logging.INFO)

if not logger.handlers:

    handler = logging.StreamHandler()

    handler.setFormatter(JSONFormatter())

    logger.addHandler(handler)


# ==================================================
# 3. SECURE PASSWORD HASHING
# ==================================================

def hash_password(password: str) -> str:

    salt = secrets.token_bytes(16)

    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        310000
    )

    return salt.hex() + ":" + hashed.hex()


def verify_password(
    password: str,
    stored_password: str
) -> bool:

    try:

        salt_hex, hash_hex = stored_password.split(":")

        salt = bytes.fromhex(salt_hex)

        hashed = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            310000
        )

        return secrets.compare_digest(
            hashed.hex(),
            hash_hex
        )

    except (ValueError, TypeError):

        return False


# ==================================================
# 4. NEW SAMPLE DOCUMENTS
# ==================================================

DOCUMENTS = [

    {
        "id": 1,
        "title": "Attendance Policy",
        "text": (
            "Employees must report to work on time. "
            "Daily attendance must be recorded through "
            "the company attendance system. Employees "
            "should inform their manager about late arrival."
        )
    },

    {
        "id": 2,
        "title": "Leave Policy",
        "text": (
            "Employees receive 12 casual leave days "
            "and 15 earned leave days annually. Sick "
            "leave is available when employees are unwell. "
            "Leave requests require manager approval."
        )
    },

    {
        "id": 3,
        "title": "Work From Home Policy",
        "text": (
            "Employees can work from home with manager "
            "approval. Remote employees must remain "
            "available during normal working hours and "
            "attend scheduled online meetings."
        )
    },

    {
        "id": 4,
        "title": "Salary Policy",
        "text": (
            "Employee salaries are processed monthly. "
            "Salary is normally credited on the last "
            "working day of each month. Salary revisions "
            "are reviewed annually based on performance."
        )
    },

    {
        "id": 5,
        "title": "Performance Review",
        "text": (
            "Employee performance is reviewed annually. "
            "Managers evaluate employees based on "
            "productivity, work quality, teamwork and "
            "achievement of assigned objectives."
        )
    }

]


# ==================================================
# 5. POSTGRESQL DATABASE
# ==================================================

def init_database():

    with engine.begin() as connection:

        connection.execute(text("""
            CREATE TABLE IF NOT EXISTS users (

                id SERIAL PRIMARY KEY,

                username VARCHAR(100) UNIQUE NOT NULL,

                password_hash VARCHAR(256) NOT NULL,

                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

            )
        """))

        # Securely hash the initial admin password
        password_hash = hash_password(ADMIN_PASSWORD)

        connection.execute(text("""
            INSERT INTO users (
                username,
                password_hash
            )

            VALUES (
                :username,
                :password
            )

            ON CONFLICT(username) DO NOTHING

        """), {

            "username": ADMIN_USERNAME,

            "password": password_hash

        })

    logger.info("PostgreSQL initialized")


# ==================================================
# 6. QDRANT AND EMBEDDINGS
# ==================================================

def get_embedding_model():

    global embedding_model

    if embedding_model is None:

        embedding_model = TextEmbedding(
            model_name="BAAI/bge-small-en-v1.5"
        )

    return embedding_model


def embed_text(value: str):

    model = get_embedding_model()

    return list(
        model.embed([value])
    )[0].tolist()


def init_qdrant():

    if not qdrant.collection_exists(COLLECTION):

        qdrant.create_collection(

            collection_name=COLLECTION,

            vectors_config=models.VectorParams(

                size=VECTOR_SIZE,

                distance=models.Distance.COSINE

            )

        )

    existing = qdrant.count(
        collection_name=COLLECTION
    ).count

    if existing == 0:

        points = []

        for document in DOCUMENTS:

            vector = embed_text(
                document["text"]
            )

            points.append(

                models.PointStruct(

                    id=document["id"],

                    vector=vector,

                    payload={

                        "title": document["title"],

                        "text": document["text"]

                    }

                )

            )

        qdrant.upsert(

            collection_name=COLLECTION,

            points=points

        )

        logger.info(
            "Five sample documents indexed in Qdrant"
        )


# ==================================================
# 7. JWT AUTHENTICATION
# ==================================================

def create_token(username: str):

    expiry = datetime.now(
        timezone.utc
    ) + timedelta(hours=2)

    return jwt.encode(

        {
            "sub": username,
            "exp": expiry
        },

        JWT_SECRET,

        algorithm="HS256"

    )


def get_current_user(

    credentials: HTTPAuthorizationCredentials = Depends(
        security
    )

):

    try:

        payload = jwt.decode(

            credentials.credentials,

            JWT_SECRET,

            algorithms=["HS256"]

        )

        username = payload.get("sub")

        if not username:

            raise HTTPException(
                status_code=401,
                detail="Invalid token"
            )

        return username

    except JWTError:

        raise HTTPException(

            status_code=401,

            detail="Invalid or expired token"

        )


# ==================================================
# 8. REQUEST MODELS
# ==================================================

class LoginRequest(BaseModel):

    username: str

    password: str


class QuestionRequest(BaseModel):

    question: str


# ==================================================
# 9. APPLICATION LIFECYCLE
# ==================================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    init_database()

    init_qdrant()

    logger.info("RAG application started")

    yield

    logger.info("RAG application stopped")


app = FastAPI(

    title="Employee Handbook RAG API",

    version="1.0.0",

    lifespan=lifespan

)


# ==================================================
# 10. HEALTH CHECK
# ==================================================

@app.get("/health")
def health():

    db_status = "error"

    qdrant_status = "error"

    try:

        with engine.connect() as connection:

            connection.execute(
                text("SELECT 1")
            )

        db_status = "ok"

    except Exception as error:

        logger.error(
            f"Database health check failed: {error}"
        )

    try:

        qdrant.get_collection(COLLECTION)

        qdrant_status = "ok"

    except Exception as error:

        logger.error(
            f"Qdrant health check failed: {error}"
        )

    status = (

        "ok"

        if db_status == "ok"
        and qdrant_status == "ok"

        else "error"

    )

    return {

        "status": status,

        "db": db_status,

        "llm": (
            "ok"
            if qdrant_status == "ok"
            else "error"
        ),

        "vector_store": qdrant_status

    }


# ==================================================
# 11. LOGIN ENDPOINT
# ==================================================

@app.post("/auth/login")
def login(request: LoginRequest):

    with engine.connect() as connection:

        user = connection.execute(

            text("""
                SELECT username, password_hash

                FROM users

                WHERE username = :username

            """),

            {
                "username": request.username
            }

        ).fetchone()

    if not user or not verify_password(

        request.password,

        user.password_hash

    ):

        raise HTTPException(

            status_code=401,

            detail="Incorrect username or password"

        )

    logger.info(
        f"User {request.username} logged in"
    )

    return {

        "access_token": create_token(
            request.username
        ),

        "token_type": "bearer"

    }


# ==================================================
# 12. RAG QUESTION ANSWERING
# ==================================================

@app.post("/ask")
def ask_question(

    request: QuestionRequest,

    username: str = Depends(get_current_user)

):

    question = request.question.strip()

    if not question:

        raise HTTPException(

            status_code=400,

            detail="Question cannot be empty"

        )

    query_vector = embed_text(question)

    results = qdrant.query_points(

        collection_name=COLLECTION,

        query=query_vector,

        limit=3,

        with_payload=True

    ).points

    if not results:

        return {

            "question": question,

            "answer": "No relevant information found.",

            "sources": []

        }

    sources = []

    for result in results:

        sources.append({

            "title": result.payload["title"],

            "content": result.payload["text"],

            "score": round(result.score, 4)

        })

    answer = " ".join(

        item["content"]

        for item in sources

    )

    logger.info(
        f"Question answered for user {username}"
    )

    return {

        "question": question,

        "answer": answer,

        "sources": [

            item["title"]

            for item in sources

        ],

        "retrieved_documents": len(sources),

        "answer_mode": "extractive_rag"

    }


# ==================================================
# 13. DOCUMENT LIST
# ==================================================

@app.get("/documents")
def documents(

    username: str = Depends(get_current_user)

):

    return {

        "documents": [

            {

                "id": item["id"],

                "title": item["title"]

            }

            for item in DOCUMENTS

        ]

    }


# ==================================================
# 14. BACKGROUND REINDEX TASK
# ==================================================

@app.post("/admin/reindex")
def reindex(

    username: str = Depends(get_current_user)

):

    from app.tasks import reindex_documents

    task = reindex_documents.delay()

    return {

        "message": "Reindex job queued",

        "task_id": task.id

    }