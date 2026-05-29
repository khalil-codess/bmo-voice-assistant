from fastapi import APIRouter
from pydantic import BaseModel, field_validator

from services.tools import send_email

router = APIRouter(prefix="/email", tags=["email"])


class SendEmailRequest(BaseModel):
    to: str
    subject: str
    body: str

    @field_validator("to")
    @classmethod
    def validate_to(cls, value: str) -> str:
        if "@" not in value or "." not in value.rsplit("@", 1)[-1]:
            raise ValueError("to must be a valid email address")
        return value


@router.post("/send")
async def send_email_http(request: SendEmailRequest):
    result = await send_email(
        to_email=str(request.to),
        subject=request.subject,
        body=request.body,
    )
    return {"response": result}
