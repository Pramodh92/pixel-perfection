from fastapi import FastAPI, File, UploadFile, HTTPException, Form, Depends, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse, StreamingResponse, RedirectResponse
import os
import uuid
import json
from typing import Optional, List
import aiofiles

from .models import EditRequest, UploadResponse, EditResponse, UserRegisterRequest, UserLoginRequest, TokenResponse, UserProfile
from .image_processor import ImageProcessor
from .database import TransformationLogger

from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime, timedelta
from jose import JWTError, jwt
from passlib.context import CryptContext
import boto3
import traceback
from PIL import Image
from io import BytesIO
from authlib.integrations.starlette_client import OAuth

app = FastAPI(title="Pixel Perfection API", version="1.0.0")

# OAuth configuration (optional)
oauth = OAuth()
GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET")
FACEBOOK_CLIENT_ID = os.environ.get("FACEBOOK_CLIENT_ID")
FACEBOOK_CLIENT_SECRET = os.environ.get("FACEBOOK_CLIENT_SECRET")
BASE_URL = os.environ.get("PUBLIC_BASE_URL", "http://127.0.0.1:8080")

if GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET:
	oauth.register(
		name='google',
		client_id=GOOGLE_CLIENT_ID,
		client_secret=GOOGLE_CLIENT_SECRET,
		server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
		client_kwargs={'scope': 'openid email profile'}
	)
if FACEBOOK_CLIENT_ID and FACEBOOK_CLIENT_SECRET:
	oauth.register(
		name='facebook',
		client_id=FACEBOOK_CLIENT_ID,
		client_secret=FACEBOOK_CLIENT_SECRET,
		access_token_url='https://graph.facebook.com/oauth/access_token',
		authorize_url='https://www.facebook.com/dialog/oauth',
		api_base_url='https://graph.facebook.com/',
		client_kwargs={'scope': 'email'}
	)

# CORS (open by default; tighten as needed)
app.add_middleware(
	CORSMiddleware,
	allow_origins=["*"],
	allow_credentials=True,
	allow_methods=["*"],
	allow_headers=["*"],
)

# Initialize components
image_processor = ImageProcessor()
logger = TransformationLogger()

# Auth config
JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "dev-secret-change-me")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = int(os.environ.get("JWT_EXPIRE_MINUTES", "60"))
password_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
	top_encode = data.copy()
	if expires_delta:
		expire = datetime.utcnow() + expires_delta
	else:
		expire = datetime.utcnow() + timedelta(minutes=JWT_EXPIRE_MINUTES)
	top_encode.update({"exp": expire})
	return jwt.encode(top_encode, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)

def verify_token(token: str) -> Optional[str]:
	try:
		payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
		user_id: str = payload.get("sub")
		return user_id
	except JWTError:
		return None

def get_current_user_id(authorization: Optional[str] = None) -> Optional[str]:
	"""Extract user_id from Authorization: Bearer <token> header if provided"""
	if not authorization:
		return None
	parts = authorization.split()
	if len(parts) == 2 and parts[0].lower() == "bearer":
		return verify_token(parts[1])
	return None

# Base paths
_BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
_FRONTEND_DIR = os.path.abspath(os.path.join(_BACKEND_DIR, "..", "frontend"))
_PROJECT_ROOT = os.path.abspath(os.path.join(_BACKEND_DIR, ".."))

# Create directories
os.makedirs(os.path.join(_PROJECT_ROOT, "uploads"), exist_ok=True)
os.makedirs(os.path.join(_PROJECT_ROOT, "processed"), exist_ok=True)
os.makedirs(os.path.join(_PROJECT_ROOT, "logs"), exist_ok=True)

# Mount static files
app.mount("/static", StaticFiles(directory=_FRONTEND_DIR), name="static")

@app.get("/", response_class=HTMLResponse)
async def read_root():
	"""Serve the main HTML page"""
	index_path = os.path.join(_FRONTEND_DIR, "index.html")
	try:
		# Use FileResponse for efficient file serving
		return FileResponse(index_path, media_type="text/html; charset=utf-8")
	except FileNotFoundError:
		return HTMLResponse(content="<h1>Frontend not found</h1>", status_code=404)

# ---------- Auth Endpoints ----------
@app.post("/auth/register", response_model=TokenResponse)
async def register(request: UserRegisterRequest):
	if logger.get_user_by_email(request.email):
		raise HTTPException(status_code=400, detail="Email already registered")
	password_hash = password_context.hash(request.password)
	user_id = logger.create_user(email=request.email, password_hash=password_hash, name=request.name)
	token = create_access_token({"sub": user_id})
	return TokenResponse(access_token=token)

@app.post("/auth/login", response_model=TokenResponse)
async def login(request: UserLoginRequest):
	user = logger.get_user_by_email(request.email)
	if not user or not password_context.verify(request.password, user["password_hash"]):
		raise HTTPException(status_code=401, detail="Invalid credentials")
	token = create_access_token({"sub": user["id"]})
	return TokenResponse(access_token=token)

@app.get("/auth/profile", response_model=UserProfile)
async def profile(authorization: Optional[str] = None):
	user_id = get_current_user_id(authorization)
	if not user_id:
		raise HTTPException(status_code=401, detail="Not authenticated")
	user = logger.get_user_by_id(user_id)
	if not user:
		raise HTTPException(status_code=404, detail="User not found")
	return UserProfile(**user)

@app.get('/auth/google/start')
async def auth_google_start(request: Request):
	if 'google' not in oauth: raise HTTPException(status_code=400, detail='Google OAuth not configured')
	redirect_uri = f"{BASE_URL}/auth/google/callback"
	return await oauth.google.authorize_redirect(request, redirect_uri)

@app.get('/auth/google/callback')
async def auth_google_callback(request: Request):
	if 'google' not in oauth: raise HTTPException(status_code=400, detail='Google OAuth not configured')
	token = await oauth.google.authorize_access_token(request)
	userinfo = token.get('userinfo') or {}
	email = userinfo.get('email')
	name = userinfo.get('name')
	if not email: raise HTTPException(status_code=400, detail='No email returned from Google')
	user = logger.get_user_by_email(email)
	if not user:
		# create user with random password hash placeholder
		user_id = logger.create_user(email=email, password_hash=password_context.hash(uuid.uuid4().hex), name=name)
	else:
		user_id = user['id']
	jwt_token = create_access_token({ 'sub': user_id })
	# set token in fragment for client to store
	return HTMLResponse(f"<script>localStorage.setItem('pp_token','{jwt_token}');window.location='/'</script>")

@app.get('/auth/facebook/start')
async def auth_facebook_start(request: Request):
	if 'facebook' not in oauth: raise HTTPException(status_code=400, detail='Facebook OAuth not configured')
	redirect_uri = f"{BASE_URL}/auth/facebook/callback"
	return await oauth.facebook.authorize_redirect(request, redirect_uri)

@app.get('/auth/facebook/callback')
async def auth_facebook_callback(request: Request):
	if 'facebook' not in oauth: raise HTTPException(status_code=400, detail='Facebook OAuth not configured')
	token = await oauth.facebook.authorize_access_token(request)
	resp = await oauth.facebook.get('me?fields=id,name,email', token=token)
	data = resp.json()
	email = data.get('email') or f"fb_{data.get('id')}@facebook.local"
	name = data.get('name')
	user = logger.get_user_by_email(email)
	if not user:
		user_id = logger.create_user(email=email, password_hash=password_context.hash(uuid.uuid4().hex), name=name)
	else:
		user_id = user['id']
	jwt_token = create_access_token({ 'sub': user_id })
	return HTMLResponse(f"<script>localStorage.setItem('pp_token','{jwt_token}');window.location='/'</script>")

# ---------- S3 Pre-signed Uploads ----------
@app.post("/cloud/presign")
async def presign_upload(filename: str = Form(...), content_type: str = Form(...)):
	"""Return pre-signed POST fields for direct S3 upload"""
	bucket = os.environ.get("S3_BUCKET")
	region = os.environ.get("AWS_REGION", "us-east-1")
	if not bucket:
		raise HTTPException(status_code=400, detail="S3_BUCKET not configured")
	s3 = boto3.client("s3", region_name=region)
	key = f"uploads/{uuid.uuid4()}_{filename}"
	fields = {"Content-Type": content_type}
	conditions = [["starts-with", "$Content-Type", ""]]
	post = s3.generate_presigned_post(bucket, key, Fields=fields, Conditions=conditions, ExpiresIn=3600)
	return {"url": post["url"], "fields": post["fields"], "key": key, "bucket": bucket, "region": region}

@app.post("/cloud/presign-download")
async def presign_download(key: str = Form(...)):
	bucket = os.environ.get("S3_BUCKET")
	region = os.environ.get("AWS_REGION", "us-east-1")
	if not bucket:
		raise HTTPException(status_code=400, detail="S3_BUCKET not configured")
	s3 = boto3.client("s3", region_name=region)
	url = s3.generate_presigned_url("get_object", Params={"Bucket": bucket, "Key": key}, ExpiresIn=3600)
	return {"url": url}

# ---------- Core Features ----------
@app.post("/upload", response_model=UploadResponse)
async def upload_image(file: UploadFile = File(...)):
	"""Upload an image file"""
	try:
		# Validate file type
		if not file.filename.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.webp')):
			raise HTTPException(status_code=400, detail="Unsupported file format")
		
		# Generate unique filename
		file_extension = os.path.splitext(file.filename)[1]
		unique_filename = f"{uuid.uuid4()}{file_extension}"
		file_path = os.path.join(_PROJECT_ROOT, "uploads", unique_filename)
		
		# Save file
		async with aiofiles.open(file_path, 'wb') as f:
			content = await file.read()
			await f.write(content)
		
		# Get file size
		file_size = len(content)
		
		return UploadResponse(
			message="File uploaded successfully",
			filename=unique_filename,
			file_size=file_size
		)
		
	except Exception as e:
		traceback.print_exc()
		raise HTTPException(status_code=500, detail=f"Error uploading file: {str(e)}")

def _require_keys(obj: dict, keys: List[str]):
	missing = [k for k in keys if k not in obj]
	if missing:
		raise HTTPException(status_code=400, detail=f"Missing parameters: {', '.join(missing)}")

@app.post("/edit", response_model=EditResponse)
async def edit_image(
	filename: str = Form(...),
	transformation: str = Form(...),
	params: str = Form(default="{}"),
	authorization: Optional[str] = None,
):
	"""Apply transformations to an uploaded image"""
	try:
		# Parse parameters
		try:
			transformation_params = json.loads(params)
		except json.JSONDecodeError:
			transformation_params = {}
		
		# Validate required params per transformation
		if transformation == "resize":
			_require_keys(transformation_params, ["width", "height"])
		elif transformation == "crop":
			_require_keys(transformation_params, ["x", "y", "width", "height"])
		elif transformation == "rotate":
			_require_keys(transformation_params, ["angle"])
		# Others are optional and have defaults
		
		# Check if file exists
		input_path = os.path.join(_PROJECT_ROOT, "uploads", filename)
		if not os.path.exists(input_path):
			raise HTTPException(status_code=404, detail="File not found")
		
		# Validate image
		if not image_processor.validate_image(input_path):
			raise HTTPException(status_code=400, detail="Invalid image format")
		
		# Process image
		processed_image, processing_time = image_processor.process_image(
			input_path, transformation, transformation_params
		)
		
		# Generate output filename
		name, ext = os.path.splitext(filename)
		processed_filename = f"{name}_{transformation}_{uuid.uuid4().hex[:8]}{ext}"
		output_path = os.path.join(_PROJECT_ROOT, "processed", processed_filename)
		
		# Save processed image
		processed_image.save(output_path)
		
		# Get file sizes
		original_size = os.path.getsize(input_path)
		processed_size = os.path.getsize(output_path)
		
		# Link history to user if present
		user_id = get_current_user_id(authorization)
		
		# Log transformation
		logger.log_transformation(
			original_filename=filename,
			processed_filename=processed_filename,
			transformation_type=transformation,
			parameters=transformation_params,
			processing_time=processing_time,
			file_size_original=original_size,
			file_size_processed=processed_size,
			user_id=user_id,
		)
		
		return EditResponse(
			message="Image processed successfully",
			original_filename=filename,
			processed_filename=processed_filename,
			transformation=transformation,
			processing_time=processing_time
		)
		
	except HTTPException:
		raise
	except Exception as e:
		traceback.print_exc()
		raise HTTPException(status_code=500, detail=f"Error processing image: {str(e)}")

@app.post("/batch_edit")
async def batch_edit(
	filenames: List[str] = Form(...),
	transformation: str = Form(...),
	params: str = Form(default="{}"),
	authorization: Optional[str] = None,
):
	"""Apply a transformation to multiple uploaded filenames and return results."""
	try:
		try:
			transformation_params = json.loads(params)
		except json.JSONDecodeError:
			transformation_params = {}
		results = []
		user_id = get_current_user_id(authorization)
		for filename in filenames:
			input_path = os.path.join(_PROJECT_ROOT, "uploads", filename)
			if not os.path.exists(input_path):
				continue
			if not image_processor.validate_image(input_path):
				continue
			processed_image, processing_time = image_processor.process_image(
				input_path, transformation, transformation_params
			)
			name, ext = os.path.splitext(filename)
			processed_filename = f"{name}_{transformation}_{uuid.uuid4().hex[:8]}{ext}"
			output_path = os.path.join(_PROJECT_ROOT, "processed", processed_filename)
			processed_image.save(output_path)
			logger.log_transformation(
				original_filename=filename,
				processed_filename=processed_filename,
				transformation_type=transformation,
				parameters=transformation_params,
				processing_time=processing_time,
				user_id=user_id,
			)
			results.append({
				"original": filename,
				"processed": processed_filename,
				"processing_time": processing_time
			})
		return {"results": results}
	except Exception as e:
		raise HTTPException(status_code=500, detail=f"Batch error: {str(e)}")

@app.get("/images/{filename}")
async def get_image(filename: str):
	"""Retrieve a processed image"""
	# Check processed folder first
	processed_path = os.path.join(_PROJECT_ROOT, "processed", filename)
	if os.path.exists(processed_path):
		return FileResponse(processed_path)
	
	# Check uploads folder
	upload_path = os.path.join(_PROJECT_ROOT, "uploads", filename)
	if os.path.exists(upload_path):
		return FileResponse(upload_path)
	
	raise HTTPException(status_code=404, detail="Image not found")

@app.get("/history")
async def get_transformation_history(authorization: Optional[str] = None):
	"""Get transformation history (optionally user-scoped)"""
	try:
		user_id = get_current_user_id(authorization)
		history = logger.get_transformation_history(user_id=user_id)
		return {"transformations": history}
	except Exception as e:
		raise HTTPException(status_code=500, detail=f"Error retrieving history: {str(e)}")

@app.post("/download")
async def download_image(filename: str = Form(...), format: str = Form(default="jpg")):
	"""Return an existing processed image converted to the requested format."""
	try:
		fmt = format.lower()
		if fmt not in {"jpg","jpeg","png","webp"}:
			raise HTTPException(status_code=400, detail="Unsupported format")
		# Prefer processed folder
		path = os.path.join(_PROJECT_ROOT, "processed", filename)
		if not os.path.exists(path):
			# fallback to uploads
			path = os.path.join(_PROJECT_ROOT, "uploads", filename)
			if not os.path.exists(path):
				raise HTTPException(status_code=404, detail="File not found")
		img = Image.open(path).convert('RGB') if fmt in {"jpg","jpeg"} else Image.open(path)
		buf = BytesIO()
		img.save(buf, format=fmt.upper() if fmt != 'jpg' else 'JPEG')
		buf.seek(0)
		media = {
			"jpg": "image/jpeg",
			"jpeg": "image/jpeg",
			"png": "image/png",
			"webp": "image/webp",
		}[fmt]
		return StreamingResponse(buf, media_type=media)
	except HTTPException:
		raise
	except Exception as e:
		traceback.print_exc()
		raise HTTPException(status_code=500, detail=f"Download error: {str(e)}")

@app.get("/health")
async def health_check():
	"""Health check endpoint"""
	return {"status": "healthy", "message": "Pixel Perfection API is running"}

# Page routes for multi-page frontend
@app.get("/editor", response_class=HTMLResponse)
async def page_editor():
	return FileResponse(os.path.join(_FRONTEND_DIR, "editor.html"), media_type="text/html; charset=utf-8")

@app.get("/dashboard", response_class=HTMLResponse)
async def page_dashboard():
	return FileResponse(os.path.join(_FRONTEND_DIR, "dashboard.html"), media_type="text/html; charset=utf-8")

@app.get("/pricing", response_class=HTMLResponse)
async def page_pricing():
	return FileResponse(os.path.join(_FRONTEND_DIR, "pricing.html"), media_type="text/html; charset=utf-8")

@app.get("/help", response_class=HTMLResponse)
async def page_help():
	return FileResponse(os.path.join(_FRONTEND_DIR, "help.html"), media_type="text/html; charset=utf-8")

@app.get("/upload", response_class=HTMLResponse)
async def page_upload():
	return FileResponse(os.path.join(_FRONTEND_DIR, "upload.html"), media_type="text/html; charset=utf-8")

@app.get("/export", response_class=HTMLResponse)
async def page_export():
	return FileResponse(os.path.join(_FRONTEND_DIR, "export.html"), media_type="text/html; charset=utf-8")

@app.get("/about", response_class=HTMLResponse)
async def page_about():
	return FileResponse(os.path.join(_FRONTEND_DIR, "about.html"), media_type="text/html; charset=utf-8")

@app.get("/contact", response_class=HTMLResponse)
async def page_contact():
	return FileResponse(os.path.join(_FRONTEND_DIR, "contact.html"), media_type="text/html; charset=utf-8")

if __name__ == "__main__":
	import uvicorn
	uvicorn.run(app, host="0.0.0.0", port=8000)
