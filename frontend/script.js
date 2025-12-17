class PixelPerfection {
	constructor() {
		this.currentFilename = null;
		this.token = localStorage.getItem('pp_token') || null;
		this.historyStack = [];
		this.redoStack = [];
		this.initializeNavbar();
		this.initializeEventListeners();
		this.updateAuthLinks();
	}

	initializeNavbar() {
		const app = document.querySelector('.app');
		const themeToggle = document.getElementById('themeToggle');
		themeToggle?.addEventListener('click', () => {
			const next = app.getAttribute('data-theme') === 'light' ? 'dark' : 'light';
			app.setAttribute('data-theme', next);
		});
		const profileBtn = document.getElementById('profileBtn');
		const dropdown = document.getElementById('profileDropdown');
		profileBtn?.addEventListener('click', (e) => {
			e.preventDefault();
			dropdown.style.display = dropdown.style.display === 'block' ? 'none' : 'block';
		});
		document.addEventListener('click', (e) => {
			if (!dropdown) return;
			if (!dropdown.contains(e.target) && !profileBtn.contains(e.target)) {
				dropdown.style.display = 'none';
			}
		});
		const logoutBtn = document.getElementById('logoutBtn');
		logoutBtn?.addEventListener('click', () => {
			localStorage.removeItem('pp_token');
			window.location.reload();
		});
	}

	updateAuthLinks() {
		const profileName = document.getElementById('profileName');
		if (this.token) {
			fetch('/auth/profile', { headers: { 'Authorization': `Bearer ${this.token}` } })
				.then(r => r.ok ? r.json() : null)
				.then(u => { if (u?.email && profileName) profileName.textContent = u.email; })
				.catch(() => {});
		}
	}

	initializeEventListeners() {
		// Keyboard shortcuts
		document.addEventListener('keydown', (e) => {
			if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z') { e.preventDefault(); this.undo(); }
			if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'y') { e.preventDefault(); this.redo(); }
			if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 's') { e.preventDefault(); this.saveImage(); }
		});

		// File input
		const fileInput = document.getElementById('fileInput');
		const uploadArea = document.getElementById('uploadArea');
		uploadArea.addEventListener('click', () => fileInput.click());
		fileInput.addEventListener('change', this.handleFileUpload.bind(this));

		// Drag and drop
		uploadArea.addEventListener('dragover', this.handleDragOver.bind(this));
		uploadArea.addEventListener('dragleave', this.handleDragLeave.bind(this));
		uploadArea.addEventListener('drop', this.handleDrop.bind(this));

		// Transformation type change
		document.getElementById('transformationType').addEventListener('change', this.showTransformationParams.bind(this));

		// Range inputs
		this.setupRangeInputs();

		// Aspect preset
		const aspectPreset = document.getElementById('aspectPreset');
		aspectPreset?.addEventListener('change', () => {
			const val = aspectPreset.value;
			if (!val) return;
			const [w, h] = val.split('x').map(n => parseInt(n));
			document.getElementById('resizeWidth').value = w;
			document.getElementById('resizeHeight').value = h;
		});

		// Apply transformation
		document.getElementById('applyTransformation').addEventListener('click', this.applyTransformation.bind(this));

		// Before/After slider
		const beforeAfter = document.getElementById('beforeAfter');
		beforeAfter?.addEventListener('input', () => {
			const processed = document.getElementById('processedImage');
			if (processed) processed.style.opacity = (beforeAfter.value / 100).toString();
		});

		// Undo/Redo/Save buttons
		document.getElementById('undoBtn')?.addEventListener('click', () => this.undo());
		document.getElementById('redoBtn')?.addEventListener('click', () => this.redo());
		document.getElementById('saveBtn')?.addEventListener('click', () => this.saveImage());

		// FAB AI Enhance
		const aiFab = document.getElementById('aiEnhanceFab');
		aiFab?.addEventListener('click', () => {
			try {
				const toolSelect = document.getElementById('transformationType');
				if (toolSelect) {
					toolSelect.value = 'color_correction';
					this.showTransformationParams();
				}
				const setVal = (id, val, outId, suffix='') => {
					const el = document.getElementById(id);
					if (el) { el.value = String(val); const o = document.getElementById(outId); if (o) o.textContent = String(val)+suffix; }
				};
				setVal('brightness', 1.08, 'brightnessValue');
				setVal('contrast', 1.15, 'contrastValue');
				setVal('saturation', 1.12, 'saturationValue');
				setVal('hue', 0.0, 'hueValue');
				setVal('exposure', 0.06, 'exposureValue');
				this.applyTransformation();
			} catch {}
		});

		// View mode controls
		document.querySelectorAll('.pill[data-canvas]').forEach(btn=>{
			btn.addEventListener('click', ()=>{
				document.querySelectorAll('.pill[data-canvas]').forEach(b=>b.classList.remove('active'));
				btn.classList.add('active');
				const mode = btn.getAttribute('data-canvas');
				this.applyViewMode(mode);
			});
		});

		// Sidebar tool highlight
		document.querySelectorAll('.sidebar .tool').forEach(toolBtn=>{
			toolBtn.addEventListener('click', ()=>{
				document.querySelectorAll('.sidebar .tool').forEach(b=>b.classList.remove('active'));
				toolBtn.classList.add('active');
				const tool = toolBtn.getAttribute('data-tool');
				const select = document.getElementById('transformationType');
				if (select && tool) { select.value = tool; this.showTransformationParams(); }
			});
		});

		// Tooltips for icon buttons (using data-tip)
		document.querySelectorAll('.icon-btn').forEach(btn=>{ if(!btn.getAttribute('title')) return; btn.classList.add('tooltip'); btn.setAttribute('data-tip', btn.getAttribute('title')); });

		// Toast container
		if (!document.querySelector('.toast-container')) {
			const c = document.createElement('div'); c.className = 'toast-container'; document.body.appendChild(c);
		}
	}

	setupRangeInputs() {
		const ranges = [
			{ input: 'brightness', output: 'brightnessValue' },
			{ input: 'contrast', output: 'contrastValue' },
			{ input: 'saturation', output: 'saturationValue' },
			{ input: 'rotateAngle', output: 'rotateValue', suffix: '°' },
			{ input: 'blurRadius', output: 'blurValue' },
			{ input: 'hue', output: 'hueValue' },
			{ input: 'exposure', output: 'exposureValue' }
		];
		ranges.forEach(range => {
			const input = document.getElementById(range.input);
			const output = document.getElementById(range.output);
			if (input && output) {
				input.addEventListener('input', () => {
					const value = input.value;
					output.textContent = value + (range.suffix || '');
					// live preview for color adjustments
					const processed = document.getElementById('processedImage');
					if (processed && ['brightness','contrast','saturation','hue','exposure','blurRadius'].includes(range.input)) {
						const b = parseFloat(document.getElementById('brightness')?.value || '1');
						const c = parseFloat(document.getElementById('contrast')?.value || '1');
						const s = parseFloat(document.getElementById('saturation')?.value || '1');
						const h = parseFloat(document.getElementById('hue')?.value || '0');
						const e = parseFloat(document.getElementById('exposure')?.value || '0');
						const blur = parseFloat(document.getElementById('blurRadius')?.value || '0');
						processed.style.filter = `brightness(${b}) contrast(${c}) saturate(${s}) hue-rotate(${h*180}deg) drop-shadow(0 0 0 rgba(0,0,0,0))`;
						processed.style.transform = `translateZ(0)`;
					}
				});
			}
		});
	}

	handleDragOver(e) { e.preventDefault(); document.getElementById('uploadArea').classList.add('dragover'); }
	handleDragLeave(e) { e.preventDefault(); document.getElementById('uploadArea').classList.remove('dragover'); }
	handleDrop(e) {
		e.preventDefault();
		document.getElementById('uploadArea').classList.remove('dragover');
		const files = e.dataTransfer.files;
		if (files.length > 0) this.uploadFile(files[0]);
	}
	handleFileUpload(e) { const file = e.target.files[0]; if (file) this.uploadFile(file); }

	async uploadFile(file) {
		const formData = new FormData();
		formData.append('file', file);
		try {
			this.showStatus('Uploading image...', 'info');
			this.showLoading(true);
			const progressWrap = document.getElementById('uploadProgress');
			const bar = document.getElementById('uploadBar');
			const pct = document.getElementById('uploadPct');
			if (progressWrap) progressWrap.style.display = 'flex';
			if (bar) bar.style.width = '0%';
			if (pct) pct.textContent = '0%';
			const xhr = new XMLHttpRequest();
			xhr.open('POST', '/upload');
			xhr.upload.onprogress = (e) => {
				if (e.lengthComputable) {
					const percent = Math.round((e.loaded / e.total) * 100);
					if (bar) bar.style.width = percent + '%';
					if (pct) pct.textContent = percent + '%';
				}
			};
			const result = await new Promise((resolve, reject) => {
				xhr.onload = () => {
					try {
						const json = JSON.parse(xhr.responseText || '{}');
						if (xhr.status >= 200 && xhr.status < 300) resolve(json);
						else reject(new Error(json.detail || 'Upload failed'));
					} catch (err) { reject(err); }
				};
				xhr.onerror = () => reject(new Error('Network error'));
				xhr.send(formData);
			});
			this.currentFilename = result.filename;
			this.pushHistory(this.currentFilename);
			this.showImagePreview(result.filename);
			this.showStatus(`Image uploaded successfully! File size: ${this.formatFileSize(result.file_size)}`, 'success');
			this.showTransformationSection();
		} catch (error) {
			this.showStatus(`Upload error: ${error.message}`, 'error');
		} finally { this.showLoading(false); }
	}

	pushHistory(filename) { if (!filename) return; this.historyStack.push(filename); this.redoStack = []; }
	undo() {
		if (this.historyStack.length <= 1) return;
		const last = this.historyStack.pop();
		this.redoStack.push(last);
		const prev = this.historyStack[this.historyStack.length - 1];
		this.showImagePreview(prev);
	}
	redo() {
		if (!this.redoStack.length) return;
		const next = this.redoStack.pop();
		this.historyStack.push(next);
		this.showImagePreview(next);
	}

	saveImage() {
		const img = document.getElementById('processedImage').getAttribute('src') || document.getElementById('originalImage').getAttribute('src');
		if (!img) return;
		const a = document.createElement('a');
		a.href = img;
		a.download = 'pixel_perfection.jpg';
		a.click();
	}

	showImagePreview(filename) {
		const previewSection = document.getElementById('previewSection');
		const originalImage = document.getElementById('originalImage');
		originalImage.src = `/images/${filename}`;
		previewSection.style.display = 'block';
		document.getElementById('processedImageContainer').style.display = 'none';
		this.updateFileChip(filename);
	}

	showTransformationSection() { document.getElementById('transformationSection').style.display = 'block'; this.showTransformationParams(); }

	showTransformationParams() {
		const transformationType = document.getElementById('transformationType').value;
		const allParams = document.querySelectorAll('.params-group');
		allParams.forEach(group => group.style.display = 'none');
		const relevant = document.getElementById(this.getParamGroupId(transformationType));
		if (relevant) relevant.style.display = 'block';
	}

	getParamGroupId(transformationType) {
		const mapping = {
			'resize': 'resizeParams',
			'crop': 'cropParams',
			'color_correction': 'colorParams',
			'rotate': 'rotateParams',
			'flip': 'flipParams',
			'blur': 'blurParams',
			'style_transfer': 'styleParams'
		};
		return mapping[transformationType] || '';
	}

	async applyTransformation() {
		if (!this.currentFilename) { this.showStatus('No image uploaded', 'error'); return; }
		const transformationType = document.getElementById('transformationType').value;
		const params = this.getTransformationParams(transformationType);
		try {
			this.showStatus('Processing image...', 'info');
			this.showLoading(true);
			const formData = new FormData();
			formData.append('filename', this.currentFilename);
			formData.append('transformation', transformationType);
			formData.append('params', JSON.stringify(params));
			const headers = {}; if (this.token) headers['Authorization'] = `Bearer ${this.token}`;
			const response = await fetch('/edit', { method: 'POST', headers, body: formData });
			const result = await response.json();
			if (response.ok) {
				this.pushHistory(result.processed_filename);
				this.showProcessedImage(result.processed_filename);
				this.showStatus(`Done in ${result.processing_time.toFixed(2)}s`, 'success');
			} else { throw new Error(result.detail || 'Processing failed'); }
		} catch (error) {
			this.showStatus(`Processing error: ${error.message}`, 'error');
		} finally { this.showLoading(false); }
	}

	getTransformationParams(transformationType) {
		switch (transformationType) {
			case 'resize':
				return { width: parseInt(document.getElementById('resizeWidth').value), height: parseInt(document.getElementById('resizeHeight').value) };
			case 'crop':
				return { x: parseInt(document.getElementById('cropX').value), y: parseInt(document.getElementById('cropY').value), width: parseInt(document.getElementById('cropWidth').value), height: parseInt(document.getElementById('cropHeight').value) };
			case 'color_correction':
				return { brightness: parseFloat(document.getElementById('brightness').value), contrast: parseFloat(document.getElementById('contrast').value), saturation: parseFloat(document.getElementById('saturation').value), hue: parseFloat(document.getElementById('hue')?.value || 0), exposure: parseFloat(document.getElementById('exposure')?.value || 0) };
			case 'rotate':
				return { angle: parseFloat(document.getElementById('rotateAngle').value) };
			case 'flip':
				return { horizontal: !!document.getElementById('flipH').checked, vertical: !!document.getElementById('flipV').checked };
			case 'blur':
				return { radius: parseFloat(document.getElementById('blurRadius').value) };
			case 'style_transfer':
				return { style: document.getElementById('styleType').value };
			default:
				return {};
		}
	}

	showProcessedImage(filename) {
		const processedContainer = document.getElementById('processedImageContainer');
		const processedImage = document.getElementById('processedImage');
		processedImage.src = `/images/${filename}`;
		processedImage.style.opacity = '1';
		processedContainer.style.display = 'block';
		this.updateFileChip(filename);
	}

	showStatus(message, type) {
		// existing status bar
		const statusMessage = document.getElementById('statusMessage');
		if (statusMessage) {
			statusMessage.textContent = message;
			statusMessage.className = `status-message ${type}`;
			statusMessage.style.display = 'block';
			if (type === 'success') { setTimeout(() => { statusMessage.style.display = 'none'; }, 4000); }
		}
		// toast
		this.showToast(message, type);
	}

	showToast(message, type='info') {
		const container = document.querySelector('.toast-container'); if (!container) return;
		const el = document.createElement('div'); el.className = `toast ${type}`; el.innerHTML = `<i class='fa-solid ${type==='success'?'fa-check-circle': type==='error'?'fa-triangle-exclamation':'fa-circle-info'}'></i><span>${message}</span>`;
		container.appendChild(el);
		setTimeout(()=>{ el.style.opacity='0'; el.style.transform='translateY(6px)'; setTimeout(()=>el.remove(), 200); }, 3200);
	}

	showLoading(show) {
		const loadingSpinner = document.getElementById('loadingSpinner');
		const applyButton = document.getElementById('applyTransformation');
		loadingSpinner.style.display = show ? 'block' : 'none';
		applyButton.disabled = show;
	}

	formatFileSize(bytes) { if (bytes === 0) return '0 Bytes'; const k = 1024; const sizes = ['Bytes','KB','MB','GB']; const i = Math.floor(Math.log(bytes)/Math.log(k)); return parseFloat((bytes/Math.pow(k,i)).toFixed(2))+' '+sizes[i]; }

	updateFileChip(filename) {
		const chip = document.getElementById('fileChip');
		const meta = document.getElementById('fileMeta');
		const img = new Image();
		img.onload = () => { if (meta) meta.textContent = `${filename} · ${img.naturalWidth}×${img.naturalHeight}`; chip.style.display = 'inline-flex'; };
		img.src = `/images/${filename}`;
	}

	applyViewMode(mode) {
		const original = document.getElementById('originalImage');
		const processed = document.getElementById('processedImage');
		const fit = (img) => { if (!img) return; img.style.width = '100%'; img.style.height = 'auto'; img.style.objectFit = 'contain'; };
		const actual = (img) => { if (!img) return; img.style.width = 'auto'; img.style.height = 'auto'; img.style.maxWidth = '100%'; img.style.maxHeight = '62vh'; img.style.objectFit = 'none'; };
		const fill = (img) => { if (!img) return; img.style.width = '100%'; img.style.height = '62vh'; img.style.objectFit = 'cover'; };
		switch(mode){
			case 'actual': actual(original); actual(processed); break;
			case 'fill': fill(original); fill(processed); break;
			default: fit(original); fit(processed); break;
		}
	}
}

document.addEventListener('DOMContentLoaded', () => { new PixelPerfection(); });
