from fastapi import FastAPI
import uvicorn

app = FastAPI()

# No auth, no validation
@app.get("/users")
def get_users():
    users = [{"id": 1, "name": "Alice"}, {"id": 2, "name": "Bob"}]
    return users

@app.post("/users")
def create_user(data: dict):  # No Pydantic model
    # No validation
    name = data["name"]  # Can throw KeyError
    return {"id": 3, "name": name}

@app.delete("/users/{user_id}")
def delete_user(user_id):  # No type annotation
    # No auth check
    return {"deleted": user_id}

@app.get("/admin/settings")
def admin_settings():
    # No auth, exposed admin route
    return {"secret_key": "abc123", "db_url": "postgres://..."}

@app.post("/login")
def login(username: str, password: str):  # Password in query param!
    if username == "admin" and password == "password":
        return {"token": "hardcoded_token_123"}
    return {"error": "invalid"}

# No exception handlers defined
# No response models defined
# No rate limiting