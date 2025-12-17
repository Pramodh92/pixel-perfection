
from pydantic import BaseModel, EmailStr
from typing import Optional, List
from enum import Enum

class TransformationType(str, Enum):
    RESIZE = "resize"
    CROP = "crop"
    COLOR_CORRECTION = "color_correction"
    BACKGROUND_REMOVAL = "background_removal"
    STYLE_TRANSFER = "style_transfer"
    BLUR = "blur"
    SHARPEN = "sharpen"
    ROTATE = "rotate"
    # New
    FLIP = "flip"

class ResizeParams(BaseModel):
    width: int
    height: int

class CropParams(BaseModel):
    x: int
    y: int
    width: int
    height: int

class ColorCorrectionParams(BaseModel):
    brightness: Optional[float] = 1.0
    contrast: Optional[float] = 1.0
    saturation: Optional[float] = 1.0
    hue: Optional[float] = 0.0
    exposure: Optional[float] = 0.0

class RotateParams(BaseModel):
    angle: float

class BlurParams(BaseModel):
    radius: float = 2.0

class FlipParams(BaseModel):
    horizontal: Optional[bool] = False
    vertical: Optional[bool] = False

class EditRequest(BaseModel):
    filename: str
    transformation: TransformationType
    params: Optional[dict] = None

class UploadResponse(BaseModel):
    message: str
    filename: str
    file_size: int

class EditResponse(BaseModel):
    message: str
    original_filename: str
    processed_filename: str
    transformation: str
    processing_time: float

# ---------- Auth Models ----------
class UserRegisterRequest(BaseModel):
    email: EmailStr
    password: str
    name: Optional[str] = None

class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

class UserProfile(BaseModel):
    id: str
    email: EmailStr
    name: Optional[str] = None
    created_at: Optional[str] = None
