import os
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM")

app = FastAPI()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

@app.get("/")
async def root():
    return {"status": "API is online", "instructions": "Visit /docs for documentation"}
class User(BaseModel):
    username: str
    password: str


db = {}


@app.post("/register")
async def register(user: User):
    db[user.username] = pwd_context.hash(user.password)
    return {"msg": "User created"}


@app.post("/login")
async def login(user: User):
    hashed_pw = db.get(user.username)
    if not (hashed_pw and pwd_context.verify(user.password, hashed_pw)):
        raise HTTPException(status_code=401)

    token = jwt.encode({"sub": user.username}, SECRET_KEY, algorithm=ALGORITHM)
    return {"access_token": token, "token_type": "bearer"}


@app.websocket("/chat")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    token = websocket.query_params.get("token")

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user = payload.get("sub")
    except JWTError:
        await websocket.close(code=1008)
        return

    try:
        while True:
            data = await websocket.receive_text()
            await websocket.send_text(f"User {user}: {data}")
    except WebSocketDisconnect:
        pass