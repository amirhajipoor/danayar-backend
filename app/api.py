from fastapi import FastAPI

app = FastAPI()

@app.get("/hello", status_code=200)
def hello():
    return {"message": "hello world"}