import uvicorn
import os
import sys

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
	print("🎨 Starting Pixel Perfection Image Editor...")
	print("📁 Creating necessary directories...")
	
	# Create directories if they don't exist
	directories = ["uploads", "processed", "logs"]
	for directory in directories:
		os.makedirs(directory, exist_ok=True)
		print(f"✅ {directory}/ directory ready")
	
	# Resolve host/port
	port = int(os.environ.get("PORT", "8000"))
	host = os.environ.get("HOST", "127.0.0.1")
	
	print("\n🚀 Starting server...")
	print(f"🌐 Access the application at: http://{host}:{port}")
	print(f"📊 API documentation at: http://{host}:{port}/docs")
	print("\n⏹️  Press Ctrl+C to stop the server")
	
	uvicorn.run("backend.main:app", host=host, port=port, reload=True)
