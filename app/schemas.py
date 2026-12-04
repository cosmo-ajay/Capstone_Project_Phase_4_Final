from typing import Literal

from pydantic import BaseModel, Field


DeviceType = Literal["router", "switch", "server"]
DeviceStatus = Literal["online", "offline"]


class DeviceCreate(BaseModel):
    device_id: str = Field(min_length=1, max_length=20)
    device_name: str = Field(min_length=1, max_length=100)
    device_type: DeviceType
    ip_address: str = Field(min_length=7, max_length=45)
    status: DeviceStatus = "online"
    location: str = Field(default="", max_length=100)


class DeviceOut(BaseModel):
    id: int
    device_id: str
    device_name: str
    device_type: str
    ip_address: str
    status: str
    location: str


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    username: str
    role: str
