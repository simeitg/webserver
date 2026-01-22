import re
import cv2
import os
import sys
import argparse
import ipaddress
import requests
import numpy as np
from flask import Flask, render_template, Response, request, abort

app = Flask(__name__)

# Cache para geolocalização para evitar consultas lentas
ip_cache = {}

# --- ARGUMENTOS ---
parser = argparse.ArgumentParser(description="Webserver RTSP Individual - Performance")
parser.add_argument("-n", "--networks", type=str, help="Redes permitidas (ex: 10.8.0.0/24)")
parser.add_argument("-f", "--file", type=str, required=True, help="Caminho para o arquivo .txt")
args = parser.parse_args()

# --- SEGURANÇA ---
ALLOWED_NETWORKS = []
if args.networks:
    for net in args.networks.split(','):
        try:
            ALLOWED_NETWORKS.append(ipaddress.ip_network(net.strip(), strict=False))
        except ValueError:
            print(f"⚠️ Erro no CIDR: {net}")

def get_geo_info(ip):
    if ip in ip_cache: return ip_cache[ip]
    if ip == "N/D": return {"country": "N/D", "isp": "N/D"}
    try:
        # Consulta ultra-rápida (timeout de 0.8s)
        r = requests.get(f"http://ip-api.com/json/{ip}?fields=status,country,isp", timeout=0.8)
        data = r.json()
        if data.get("status") == "success":
            info = {"country": data.get("country"), "isp": data.get("isp")}
            ip_cache[ip] = info
            return info
    except:
        pass
    return {"country": "Desconhecido", "isp": "N/D"}

def load_cameras(file_path):
    cameras = []
    pattern = r"URL:\s*(rtsp://[^\s|]+).*?RES:\s*([^\n|]+)"
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            matches = re.findall(pattern, content, re.MULTILINE)
            for m in matches:
                url = m[0].strip()
                ip_m = re.search(r"rtsp://([\d\.]+)", url)
                cameras.append({
                    "url": url, 
                    "ip": ip_m.group(1) if ip_m else "N/D", 
                    "res": m[1].strip()
                })
        return cameras
    except Exception as e:
        print(f"❌ Erro ao ler arquivo: {e}"); sys.exit(1)

LISTA_CAMERAS = load_cameras(args.file)

@app.before_request
def limit_remote_addr():
    if not ALLOWED_NETWORKS: return 
    client_ip = ipaddress.ip_address(request.remote_addr)
    if not any(client_ip in net for net in ALLOWED_NETWORKS):
        abort(403)

# --- GERADOR DE STREAM ---
def gen_frames(cam_id):
    if cam_id >= len(LISTA_CAMERAS): return
    
    # Abre a câmera com o backend FFMPEG
    cap = cv2.VideoCapture(LISTA_CAMERAS[cam_id]['url'])
    # Buffer de 1 frame para evitar atrasos acumulados
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    
    while True:
        success, frame = cap.read()
        if not success:
            # Se a câmera falhar, gera um frame de erro visual
            err_frame = np.zeros((270, 480, 3), dtype=np.uint8)
            cv2.putText(err_frame, "OFFLINE", (150, 140), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0,0,255), 3)
            _, buffer = cv2.imencode('.jpg', err_frame)
            yield (b'--frame\r\n' b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            break
        
        # Redimensiona para fluidez e reduz qualidade para 40% (equilíbrio ideal para 4 vCPUs)
        frame = cv2.resize(frame, (480, 270))
        _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 40])
        yield (b'--frame\r\n' b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
    
    cap.release()

# --- ROTAS ---
@app.route('/')
def index():
    page = request.args.get('page', 0, type=int)
    per_page = 6
    total_pages = (len(LISTA_CAMERAS) + per_page - 1) // per_page
    
    if page < 0: page = 0
    if page >= total_pages: page = total_pages - 1
    
    start_index = page * per_page
    cameras_paged = LISTA_CAMERAS[start_index : start_index + per_page]
    
    for cam in cameras_paged:
        info = get_geo_info(cam['ip'])
        cam['country'] = info['country']
        cam['isp'] = info['isp']

    return render_template('index.html', cameras=cameras_paged, page=page, 
                           total_pages=total_pages, start_index=start_index)

@app.route('/video_feed/<int:cam_id>')
def video_feed(cam_id):
    return Response(gen_frames(cam_id), mimetype='multipart/x-mixed-replace; boundary=frame')

if __name__ == '__main__':
    print(f"✅ {len(LISTA_CAMERAS)} câmeras prontas.")
    # Rodando nativamente no Flask com multithread habilitado
    app.run(host='0.0.0.0', port=5000, threaded=True, debug=False)
