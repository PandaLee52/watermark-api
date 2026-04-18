#!/usr/bin/env python3
"""视频去水印服务 - 单文件版本"""
from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import os, uuid, json, subprocess, tempfile
from pathlib import Path

try:
    import cv2
    HAS_CV2 = True
except:
    HAS_CV2 = False

app = Flask(__name__)
CORS(app)

UPLOAD_DIR = Path(tempfile.gettempdir()) / 'wm_uploads'
OUTPUT_DIR = Path(tempfile.gettempdir()) / 'wm_outputs'
UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)
tasks = {}

@app.route('/')
def index():
    return jsonify({'service': 'watermark-remover', 'version': '2.0.0'})

@app.route('/health')
def health():
    return jsonify({'status': 'healthy', 'opencv': HAS_CV2})

@app.route('/upload', methods=['POST'])
def upload():
    if 'video' not in request.files:
        return jsonify({'error': 'No video'}), 400
    f = request.files['video']
    tid = str(uuid.uuid4())
    path = UPLOAD_DIR / f'{tid}_{f.filename}'
    f.save(path)
    
    cmd = ['ffprobe', '-v', 'quiet', '-print_format', 'json', '-show_streams', str(path)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    info = {'width': 640, 'height': 480}
    if r.returncode == 0:
        d = json.loads(r.stdout)
        for s in d.get('streams', []):
            if s.get('codec_type') == 'video':
                info = {'width': int(s.get('width', 640)), 'height': int(s.get('height', 480))}
                break
    
    tasks[tid] = {'path': str(path), 'regions': []}
    return jsonify({'task_id': tid, 'video_info': info})

@app.route('/detect', methods=['POST'])
def detect():
    d = request.json or {}
    tid = d.get('task_id')
    if not tid or tid not in tasks:
        return jsonify({'error': 'Not found'}), 404
    
    path = tasks[tid]['path']
    regions = []
    
    if HAS_CV2:
        cap = cv2.VideoCapture(path)
        w = int(cap.get(3))
        h = int(cap.get(4))
        cap.release()
        regions = [{'x': int(w*0.1), 'y': int(h*0.85), 'width': int(w*0.8), 'height': int(h*0.1)}]
    
    tasks[tid]['regions'] = regions
    return jsonify({'regions': regions, 'count': len(regions)})

@app.route('/remove', methods=['POST'])
def remove():
    d = request.json or {}
    tid = d.get('task_id')
    regions = d.get('regions', [])
    if not tid or tid not in tasks:
        return jsonify({'error': 'Not found'}, status=404)
    
    if not regions:
        regions = tasks[tid].get('regions', [])
    if not regions:
        return jsonify({'error': 'No regions'}), 400
    
    path = tasks[tid]['path']
    out = OUTPUT_DIR / f'{tid}_out.mp4'
    
    flt = ','.join([f"delogo=x={r['x']}:y={r['y']}:w={r['width']}:h={r['height']}" for r in regions])
    cmd = ['ffmpeg', '-i', path, '-vf', flt, '-c:a', 'copy', '-y', str(out)]
    r = subprocess.run(cmd, capture_output=True)
    
    if r.returncode == 0 and out.exists():
        tasks[tid]['output'] = str(out)
        return jsonify({'status': 'done', 'download_url': f'/download/{tid}'})
    return jsonify({'error': 'FFmpeg failed'}), 500

@app.route('/download/<tid>')
def download(tid):
    if tid not in tasks or 'output' not in tasks[tid]:
        return jsonify({'error': 'Not found'}), 404
    return send_file(tasks[tid]['output'], mimetype='video/mp4')

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
