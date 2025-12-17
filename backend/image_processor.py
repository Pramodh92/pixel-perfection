import cv2
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
from typing import Dict, Any, Tuple
import os
import time

class ImageProcessor:
	def __init__(self):
		self.supported_formats = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.webp'}
	
	def validate_image(self, image_path: str) -> bool:
		"""Validate if the image format is supported"""
		_, ext = os.path.splitext(image_path.lower())
		return ext in self.supported_formats
	
	def resize_image(self, image_path: str, width: int, height: int) -> Image.Image:
		"""Resize image to specified dimensions"""
		img = Image.open(image_path)
		resized_img = img.resize((width, height), Image.Resampling.LANCZOS)
		return resized_img
	
	def crop_image(self, image_path: str, x: int, y: int, width: int, height: int) -> Image.Image:
		"""Crop image to specified coordinates and dimensions"""
		img = Image.open(image_path)
		cropped_img = img.crop((x, y, x + width, y + height))
		return cropped_img
	
	def apply_color_adjustments(self, img: Image.Image, brightness: float = 1.0, 
						contrast: float = 1.0, saturation: float = 1.0,
						hue: float = 0.0, exposure: float = 0.0) -> Image.Image:
		"""Apply color, brightness/contrast/saturation, hue, and exposure adjustments."""
		# Brightness
		if brightness != 1.0:
			img = ImageEnhance.Brightness(img).enhance(brightness)
		# Contrast
		if contrast != 1.0:
			img = ImageEnhance.Contrast(img).enhance(contrast)
		# Saturation
		if saturation != 1.0:
			img = ImageEnhance.Color(img).enhance(saturation)
		# Exposure (simple gamma correction)
		if exposure != 0.0:
			gamma = max(0.1, 1.0 - exposure) if exposure > 0 else min(3.0, 1.0 - exposure)
			img_np = np.clip((np.asarray(img).astype(np.float32) / 255.0) ** gamma * 255.0, 0, 255).astype(np.uint8)
			img = Image.fromarray(img_np)
		# Hue shift (convert to HSV and shift H channel)
		if hue != 0.0:
			arr = np.array(img.convert('RGB'))
			hsv = cv2.cvtColor(arr, cv2.COLOR_RGB2HSV)
			hsv = hsv.astype(np.float32)
			hsv[..., 0] = (hsv[..., 0] + (hue * 180.0)) % 180.0
			hsv = np.clip(hsv, 0, [179, 255, 255]).astype(np.uint8)
			arr2 = cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB)
			img = Image.fromarray(arr2)
		return img
	
	def color_correction(self, image_path: str, brightness: float = 1.0, 
						contrast: float = 1.0, saturation: float = 1.0,
						hue: float = 0.0, exposure: float = 0.0) -> Image.Image:
		img = Image.open(image_path)
		return self.apply_color_adjustments(img, brightness, contrast, saturation, hue, exposure)
	
	def rotate_image(self, image_path: str, angle: float) -> Image.Image:
		"""Rotate image by specified angle"""
		img = Image.open(image_path)
		rotated_img = img.rotate(angle, expand=True, fillcolor='white')
		return rotated_img
	
	def flip_image(self, image_path: str, horizontal: bool = False, vertical: bool = False) -> Image.Image:
		img = Image.open(image_path)
		if horizontal:
			img = img.transpose(Image.FLIP_LEFT_RIGHT)
		if vertical:
			img = img.transpose(Image.FLIP_TOP_BOTTOM)
		return img
	
	def blur_image(self, image_path: str, radius: float = 2.0) -> Image.Image:
		"""Apply Gaussian blur to the image"""
		img = Image.open(image_path)
		blurred_img = img.filter(ImageFilter.GaussianBlur(radius=radius))
		return blurred_img
	
	def sharpen_image(self, image_path: str) -> Image.Image:
		"""Sharpen the image"""
		img = Image.open(image_path)
		sharpened_img = img.filter(ImageFilter.SHARPEN)
		return sharpened_img
	
	def remove_background(self, image_path: str, replace_with: str = None, color: Tuple[int, int, int] = (255, 255, 255), replace_image_path: str = None, gradient: Tuple[Tuple[int,int,int], Tuple[int,int,int]] = None) -> Image.Image:
		"""Basic background removal using edge detection (simplified) and optional replacement."""
		# Load image with OpenCV
		img_cv = cv2.imread(image_path)
		img_cv = cv2.cvtColor(img_cv, cv2.COLOR_BGR2RGB)
		
		# Create a simple mask based on edge detection
		gray = cv2.cvtColor(img_cv, cv2.COLOR_RGB2GRAY)
		edges = cv2.Canny(gray, 50, 150)
		kernel = np.ones((3,3), np.uint8)
		mask = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, kernel)
		mask = cv2.morphologyEx(mask, cv2.MORPH_DILATE, kernel)
		mask_3 = np.stack([mask, mask, mask], axis=-1)
		
		# Background replacement
		bg = np.ones_like(img_cv) * 255
		if replace_with == 'color':
			bg[:] = color
		elif replace_with == 'image' and replace_image_path and os.path.exists(replace_image_path):
			bg_img = Image.open(replace_image_path).convert('RGB').resize((img_cv.shape[1], img_cv.shape[0]))
			bg = np.array(bg_img)
		elif replace_with == 'gradient' and gradient:
			(top, bottom) = gradient
			h = img_cv.shape[0]
			grad = np.zeros_like(img_cv)
			for i in range(h):
				a = i / max(1, h - 1)
				grad[i, :, 0] = int(top[0]*(1-a) + bottom[0]*a)
				grad[i, :, 1] = int(top[1]*(1-a) + bottom[1]*a)
				grad[i, :, 2] = int(top[2]*(1-a) + bottom[2]*a)
			bg = grad
		
		# Combine: where mask==0 treat as background
		result = img_cv.copy()
		result[mask == 0] = bg[mask == 0]
		return Image.fromarray(result)
	
	def style_transfer(self, image_path: str, style: str = "artistic") -> Image.Image:
		"""Basic style transfer (simplified version using filters)"""
		img = Image.open(image_path)
		if style == "artistic":
			img = img.filter(ImageFilter.SMOOTH)
			img = img.filter(ImageFilter.EDGE_ENHANCE)
		elif style == "vintage":
			img = ImageEnhance.Color(img).enhance(0.7)
			img = ImageEnhance.Contrast(img).enhance(1.2)
		elif style == "black_white":
			img = img.convert('L').convert('RGB')
		elif style == "cinematic":
			img = ImageEnhance.Color(img).enhance(1.2)
			img = ImageEnhance.Contrast(img).enhance(1.1)
			img = img.filter(ImageFilter.GaussianBlur(radius=0.3))
		elif style == "hdr":
			img = ImageEnhance.Contrast(img).enhance(1.3)
			img = ImageEnhance.Sharpness(img).enhance(1.3)
		elif style == "anime":
			img = img.filter(ImageFilter.EDGE_ENHANCE_MORE)
			img = ImageEnhance.Color(img).enhance(1.5)
		elif style == "cyberpunk":
			img = ImageEnhance.Color(img).enhance(1.5)
			img = ImageEnhance.Brightness(img).enhance(1.1)
		return img
	
	def process_image(self, image_path: str, transformation: str, params: Dict[str, Any]) -> Tuple[Image.Image, float]:
		"""Process image based on transformation type and parameters"""
		start_time = time.time()
		
		if transformation == "resize":
			result = self.resize_image(image_path, int(params['width']), int(params['height']))
		elif transformation == "crop":
			result = self.crop_image(image_path, int(params['x']), int(params['y']), 
							   int(params['width']), int(params['height']))
		elif transformation == "color_correction":
			result = self.color_correction(image_path, 
								   float(params.get('brightness', 1.0)),
								   float(params.get('contrast', 1.0)),
								   float(params.get('saturation', 1.0)),
								   float(params.get('hue', 0.0)),
								   float(params.get('exposure', 0.0)))
		elif transformation == "rotate":
			result = self.rotate_image(image_path, float(params['angle']))
		elif transformation == "blur":
			result = self.blur_image(image_path, float(params.get('radius', 2.0)))
		elif transformation == "sharpen":
			result = self.sharpen_image(image_path)
		elif transformation == "flip":
			result = self.flip_image(image_path, bool(params.get('horizontal', False)), bool(params.get('vertical', False)))
		elif transformation == "background_removal":
			replace_with = params.get('replace_with')
			color = tuple(params.get('color', [255,255,255]))
			replace_image = params.get('replace_image_path')
			gradient = params.get('gradient')
			if gradient and isinstance(gradient, list) and len(gradient) == 2:
				gradient = (tuple(gradient[0]), tuple(gradient[1]))
			else:
				gradient = None
			result = self.remove_background(image_path, replace_with, color, replace_image, gradient)
		elif transformation == "style_transfer":
			result = self.style_transfer(image_path, params.get('style', 'artistic'))
		else:
			raise ValueError(f"Unsupported transformation: {transformation}")
		
		processing_time = time.time() - start_time
		return result, processing_time
