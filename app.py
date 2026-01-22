import re
import cv2
import os
import sys
import json
import argparse
import ipaddress
from flask import Flask, render_template, Response, request, abort

# Configurações de performance do FFMPEG
os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;tcp|timeout;5000000"

app = Flask(__name__)

# --- CONFIGURAÇÃO DE ARGUMENTOS (Flags -n e -j) ---
parser = argparse.ArgumentParser(description="Webserver de Câmeras RTSP")
parser.add_argument("-n", "--networks", type=str, 
                    help="Redes permitidas separadas por vírgula (ex: 10.8.0.0/24,170.238.163.0/24)")
parser.add_argument("-j", "--json", type=str, required=True, 
                    help="Caminho para o ficheiro JSON das câmaras")
args = parser.parse_args()

# --- CONFIGURAÇÃO DE SEGURANÇA ---
ALLOWED_NETWORKS = []
if args.networks:
    networks_list = args.networks.split(',')
    for net in networks_list:
        try:
            ALLOWED_NETWORKS.append(ipaddress.ip_network(net.strip(), strict=False))
        except ValueError:
            print(f"⚠️ Erro: '{net}' não é um IP ou Bloco CIDR válido.")

# --- PROCESSAMENTO DO JSON ---
def load_cameras(json_path):
    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
            # Se o JSON for um único objeto, transformamos em lista
            raw_list = data if isinstance(data, list) else [data]
            
            cameras = []
            for item in raw_list:
                # Extração de campos baseada no seu JSON de exemplo
                url = item.get("url")
                if not url:
                    continue
                
                # Extrai o IP da URL para exibição
                ip_match = re.search(r"rtsp://([\d\.]+)", url)
                ip_display = ip_match.group(1) if ip_match else "N/D"
                
                cameras.append({
                    "url": url,
                    "ip": ip_display,
                    "isp": item.get("asn", "Desconhecido"), # Usa o ASN como ISP
                    "res": item.get("service", "rtsp")      # Usa o serviço como info de resolução/tipo
                })
            
            if not cameras:
                print("❌ Nenhuma URL válida encontrada no JSON.")
                sys.exit(1)
                
            return cameras
    except Exception as e:
        print(f"❌ Erro ao ler o ficheiro JSON: {e}")
        sys.exit(1)

LISTA_CAMERAS = load_cameras(args.json)

# --- MIDDLEWARE DE SEGURANÇA ---
@app.before_request
def limit_remote_addr():
    if not ALLOWED_NETWORKS:
        return 

    client_ip = ipaddress.ip_address(request.remote_addr)
    authorized = any(client_ip in net for net in ALLOWED_NETWORKS)
    
    if not authorized:
        print(f"🚫 Acesso negado para: {client_ip}")
        abort(403)

# --- GERADOR DE STREAM ---
def gen_frames(cam_id):
    if cam_id >= len(LISTA_CAMERAS): return
    
    cap = cv2.VideoCapture(LISTA_CAMERAS[cam_id]['url'])
    while True:
        success, frame = cap.read()
        if not success:
            break
        
        # Redimensiona para fluidez no browser
        frame = cv2.resize(frame, (480, 270)) 
        ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 60])
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
    cap.release()

# --- ROTAS ---
@app.route('/')
def index():
    page = request.args.get('page', 0, type=int)
    per_page = 6
    total_pages = (len(LISTA_CAMERAS) + per_page - 1) // per_page
    start = page * per_page
    return render_template('index.html', 
                           cameras=LISTA_CAMERAS[start:start+per_page], 
                           page=page, 
                           total_pages=total_pages, 
                           start_index=start)

@app.route('/video_feed/<int:cam_id>')
def video_feed(cam_id):
    return Response(gen_frames(cam_id), mimetype='multipart/x-mixed-replace; boundary=frame')

if __name__ == '__main__':
    if ALLOWED_NETWORKS:
        print(f"🔒 Filtro de IP Ativo: {[str(n) for n in ALLOWED_NETWORKS]}")
    else:
        print("🔓 Aviso: Acesso aberto (sem filtro -n)")

    print(f"✅ {len(LISTA_CAMERAS)} câmaras carregadas.")
    app.run(host='0.0.0.0', port=5000, threaded=True)
