"""TipuTak? API. Start it with: uvicorn api:app"""

from fastapi import FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel, Field

from tiputak.analyzer import MAX_CHARACTERS, analyze
from tiputak.ocr import MAX_IMAGE_BYTES, read_screenshot

app = FastAPI(title="TipuTak?", description="Checks suspicious messages. Messages are not stored.")


class Message(BaseModel):
    text: str = Field(min_length=1, max_length=MAX_CHARACTERS)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/check")
def check(message: Message) -> dict:
    try:
        return analyze(message.text)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


@app.post("/read-screenshot")
def screenshot(image: UploadFile = File()) -> dict:
    """Return the text only, so the user can correct it before checking it."""
    try:
        return {"text": read_screenshot(image.file.read(MAX_IMAGE_BYTES + 1))}
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
