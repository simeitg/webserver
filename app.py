import re
import cv2
import os
import sys
import ipaddress
from flask import Flask, render_template, Response, request, abort

# Configurações de performance do FFMPEG
os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;tcp|timeout;5000000"

app = Flask(__name__)

# --- CONFIGURAÇÃO DE SEGURANÇA ---
# Captura os IPs ou Blocos passados na execução (ex: python3 app.py 192.168.1.0/24)
ALLOWED_NETWORKS = []
if len(sys.argv) > 1:
    for arg in sys.argv[1:]:
        try:
            ALLOWED_NETWORKS.append(ipaddress.ip_network(arg, strict=False))
        except ValueError:
            print(f"⚠️ Erro: '{arg}' não é um IP ou Bloco CIDR válido.")

# --- DADOS DAS CÂMERAS ---
RAW_DATA = """
URL: rtsp://168.121.95.163:554/ | ISP: BRASIL TECNOLOGIA E PARTICIPACOES S/A | RES: 1920p-h264
URL: rtsp://107.221.209.70:554/ | ISP: AT&T Enterprises, LLC | RES: 1280p-h264
URL: rtsp://177.128.32.50:554/ | ISP: Viasatdigital Telecom Ltda | RES: 1280p-h264
URL: rtsp://168.196.105.46:554/ | ISP: Infolink Telecom | RES: 1920p-h264
URL: rtsp://12.71.199.49:554/ | ISP: AT&T Enterprises, LLC | RES: 2592p-h264
URL: rtsp://170.81.118.23:554/ | ISP: fernanda cittadella alves -me | RES: 1280p-h264
URL: rtsp://12.71.199.30:554/ | ISP: AT&T Enterprises, LLC | RES: 2560p-h264
URL: rtsp://108.175.201.126:554/ | ISP: Hargray Communications Group, Inc. | RES: 720p-h264
URL: rtsp://170.249.22.68:554/ | ISP: Peninsula Fiber Network, LLC | RES: 1920p-h264
URL: rtsp://168.196.105.41:554/ | ISP: Infolink Telecom | RES: 1280p-h264
URL: rtsp://136.28.70.8:554/ | ISP: Webpass Inc. | RES: 1280p-h264
URL: rtsp://191.189.38.10:554/ | ISP: Claro NXT Telecomunicacoes Ltda | RES: 1280p-h264
URL: rtsp://189.124.4.134:554/ | ISP: Tv Cabo de Presidente Venceslau S/S Ltda. EPP | RES: 1920p-h264
URL: rtsp://189.5.148.173:554/ | ISP: Claro NXT Telecomunicacoes Ltda | RES: 1280p-h264
URL: rtsp://191.9.115.4:554/ | ISP: Vivo | RES: 1920p-h264
URL: rtsp://178.74.241.240:554/live.sdp | ISP: Everest more spec | RES: 1280p-h264
URL: rtsp://188.239.103.31:554/ | ISP: Telecommunication company "Link Telecom" LTD | RES: 1920p-h264
URL: rtsp://177.44.208.11:554/h264 | ISP: Clean Net Telecom Ltda | RES: 1920p-h264
URL: rtsp://201.182.98.13:554/live.sdp | ISP: SRX TECNOLOGIA DA INFORMACAO LTDA | RES: 704p-h264
URL: rtsp://213.109.236.15:554/ | ISP: Teleradiocompany Discovery Ltd | RES: 1920p-h264
URL: rtsp://174.106.46.127:554/h264 | ISP: Charter Communications | RES: 2048p-h264
URL: rtsp://206.42.36.29:554/ | ISP: Brisanet Prestacao De Servicos De Internet Ltda | RES: 704p-h264
URL: rtsp://24.115.103.4:554/ | ISP: PenTeleData Inc. | RES: 1280p-h264
URL: rtsp://208.85.177.242:554/ | ISP: Vero Broadband | RES: 1920p-h264
URL: rtsp://24.151.200.45:554/ | ISP: Charter Communications | RES: 2560p-h264
URL: rtsp://24.152.8.134:554/ | ISP: LN TELECOM | RES: 640p-h264
URL: rtsp://24.229.214.4:554/ | ISP: PenTeleData Inc. | RES: 1280p-h264
URL: rtsp://216.211.240.111:554/ | ISP: Norwood Light Broadband | RES: 1280p-h264
URL: rtsp://216.68.134.46:554/ | ISP: Fuse Internet Access | RES: 1280p-h264
URL: rtsp://195.162.64.23:554/live.sdp | ISP: FOP Masaltsev Denis Leonidovich | RES: 1280p-h264
URL: rtsp://187.120.3.106:554/h264 | ISP: Megatelecom Telecomunicacoes Ltda | RES: 1920p-h264
URL: rtsp://24.238.61.5:554/ | ISP: PenTeleData Inc. | RES: 1280p-h264
URL: rtsp://130.255.138.199:554/h264 | ISP: Lancom Ltd. | RES: 1280p-h264
URL: rtsp://176.118.55.189:554/live.sdp | ISP: Limited Liability Company Radio Network | RES: 1920p-h264
URL: rtsp://174.79.249.230:554/h264 | ISP: Cox Communications Inc. | RES: 1920p-h264
URL: rtsp://186.219.220.51:554/live.sdp | ISP: Digital Provedor De Acesso A Internet Ltda | RES: 704p-h264
URL: rtsp://201.77.114.238:554/live.sdp | ISP: Desktop Sigmanet Comunicação Multimídia SA | RES: 2048p-h264
URL: rtsp://209.206.82.3:554/live.sdp | ISP: ELEVATE | RES: 2048p-h264
URL: rtsp://37.139.110.21:554/ | ISP: Lancom Ltd. | RES: 1280p-h264
URL: rtsp://201.182.98.4:554/live.sdp | ISP: SRX TECNOLOGIA DA INFORMACAO LTDA | RES: 704p-h264
URL: rtsp://177.94.202.101:554/h264 | ISP: Vivo | RES: 2048p-h264
URL: rtsp://174.44.240.90:554/h264 | ISP: Cablevision Systems Corp. | RES: 1280p-h264
URL: rtsp://216.200.16.251:554/ | ISP: Amarillo Wireless | RES: 1280p-h264
URL: rtsp://189.103.1.104:554/Streaming/Channels/101 | ISP: Claro NXT Telecomunicacoes Ltda | RES: 1280p-h264
URL: rtsp://208.58.47.163:554/live.sdp | ISP: RCN | RES: 1280p-h264
URL: rtsp://188.231.244.151:554/h264 | ISP: FREENET | RES: 1280p-h264
URL: rtsp://45.59.38.242:554/ | ISP: Cincinnati Bell Telephone Company LLC | RES: 1280p-h264
URL: rtsp://222.79.195.129:554/live.sdp | ISP: Chinanet | RES: 1920p-h264
URL: rtsp://38.194.127.88:554/ | ISP: Omni Fiber | RES: 1280p-h264
URL: rtsp://163.182.119.251:554/h264 | ISP: Cincinnati Bell Telephone Company LLC | RES: 1280p-h264
URL: rtsp://212.56.113.210:554/h264 | ISP: Plusnet Technologies Ltd | RES: 1920p-h264
URL: rtsp://195.177.252.220:554/live.sdp | ISP: Voneus Ltd | RES: 1920p-h264
URL: rtsp://118.72.18.201:554/h264 | ISP: CNC Group CHINA169 Shanxi Province Network | RES: 1280p-h264
URL: rtsp://222.215.237.101:554/live.sdp | ISP: Chinanet | RES: 2560p-h264
URL: rtsp://27.205.230.137:554/ | ISP: China Unicom Shandong Province Network | RES: 1280p-h264
URL: rtsp://216.68.134.47:554/ | ISP: Fuse Internet Access | RES: 1280p-h264
URL: rtsp://23.124.52.163:554/live.sdp | ISP: AT&T Enterprises, LLC | RES: 720p-h264
URL: rtsp://45.233.153.25:554/ | ISP: Ibexnet Telecom Ltda-me | RES: 1280p-h264
URL: rtsp://130.255.142.183:554/h264 | ISP: Lancom Ltd. | RES: 1280p-h264
URL: rtsp://31.202.162.239:554/ | ISP: Maxnet Ltd | RES: 2048p-h264
URL: rtsp://174.57.97.170:554/h264 | ISP: Comcast Cable Communications, LLC | RES: 1280p-h264
URL: rtsp://111.38.174.152:554/h264 | ISP: China Mobile communications corporation | RES: 1920p-h264
URL: rtsp://201.182.98.14:554/h264 | ISP: SRX TECNOLOGIA DA INFORMACAO LTDA | RES: 704p-h264
URL: rtsp://47.41.149.4:554/ | ISP: Charter Communications | RES: 1920p-h264
URL: rtsp://192.195.100.152:554/live.sdp | ISP: Southern University | RES: 1920p-h264
URL: rtsp://159.112.56.27:554/Streaming/Channels/101 | ISP: TDS TELECOM | RES: 1280p-h264
URL: rtsp://184.167.83.9:554/Streaming/Channels/101 | ISP: Charter Communications | RES: 1280p-h264
URL: rtsp://45.70.93.42:554/ | ISP: DVNET SOLUÇÕES E INFORMATICA LTDA | RES: 1920p-h264
URL: rtsp://111.47.89.110:554/Streaming/Channels/101 | ISP: China Mobile communications corporation | RES: 1280p-h264
URL: rtsp://24.229.221.107:554/live.sdp | ISP: PenTeleData Inc. | RES: 1280p-h264
URL: rtsp://66.205.103.22:554/ | ISP: Cebridge Connections | RES: 1280p-h264
URL: rtsp://216.196.238.66:554/h264 | ISP: Fuse Internet Access | RES: 1280p-h264
URL: rtsp://47.160.198.28:554/ | ISP: Frontier Communications of America, Inc. | RES: 2048p-h264
URL: rtsp://38.3.134.192:554/live.sdp | ISP: Smarsul Conect Frey Ltda | RES: 1920p-h264
URL: rtsp://216.68.134.44:554/h264 | ISP: Fuse Internet Access | RES: 1280p-h264
URL: rtsp://50.242.202.166:554/ | ISP: Comcast Cable Communications, LLC | RES: 1920p-h264
URL: rtsp://189.7.137.49:554/Streaming/Channels/101 | ISP: Claro NXT Telecomunicacoes Ltda | RES: 352p-h264
URL: rtsp://47.46.204.234:554/ | ISP: Charter Communications | RES: 1920p-h264
URL: rtsp://162.172.133.184:554/Streaming/Channels/101 | ISP: T-Mobile USA, Inc. | RES: 3840p-h264
URL: rtsp://59.56.231.70:554/ | ISP: Chinanet | RES: 1280p-h264
URL: rtsp://47.215.74.54:554/ | ISP: Suddenlink Communications | RES: 1920p-h264
URL: rtsp://176.105.214.138:554/Streaming/Channels/101 | ISP: RPC HomeNet Ltd. | RES: 1920p-h264
URL: rtsp://24.233.210.217:554/cam/realmonitor?channel=1&subtype=0 | ISP: Atlantic Broadband Finance | RES: 640p-h264
URL: rtsp://139.94.158.249:554/Streaming/Channels/101 | ISP: Ezee Fiber | RES: 2688p-h264
URL: rtsp://50.51.89.250:554/ | ISP: Frontier Communications Solutions | RES: 1920p-h264
URL: rtsp://120.224.128.214:554/Streaming/Channels/101 | ISP: China Mobile communications corporation | RES: 1920p-h264
URL: rtsp://178.210.130.82:554/Streaming/Channels/101 | ISP: TELCOM | RES: 1920p-h264
URL: rtsp://65.182.136.195:554/ | ISP: Classic South Communications, L.L.C. | RES: 2048p-h264
URL: rtsp://195.69.221.162:554/h264 | ISP: Impuls | RES: 640p-h264
URL: rtsp://47.190.98.26:554/ | ISP: Frontier Communications Corporation | RES: 1920p-h264
URL: rtsp://50.108.106.210:554/ | ISP: Frontier Communications Solutions | RES: 1920p-h264
URL: rtsp://207.5.48.174:554/live.sdp | ISP: Hargray Communications Group, Inc. | RES: 1280p-h264
URL: rtsp://192.195.100.151:554/live.sdp | ISP: Southern University | RES: 1920p-h264
URL: rtsp://47.161.187.54:554/Streaming/Channels/101 | ISP: Frontier Communications of America, Inc. | RES: 1920p-h264
URL: rtsp://201.37.180.168:554/h264 | ISP: Claro NXT Telecomunicacoes Ltda | RES: 1920p-h264
URL: rtsp://65.184.234.211:554/ | ISP: Charter Communications | RES: 2048p-h264
URL: rtsp://46.201.221.127:554/ | ISP: JSC "Ukrtelecom" | RES: 1280p-h264
URL: rtsp://194.31.46.154:554/h264 | ISP: TEREMKI@LAN | RES: 1920p-h264
URL: rtsp://67.209.215.81:554/live.sdp | ISP: Plateau Telecommunications Incorporated | RES: 2560p-h264
URL: rtsp://67.240.8.83:554/h264 | ISP: Charter Communications | RES: 1920p-h264
URL: rtsp://96.4.192.34:554/ | ISP: Zayo Bandwidth | RES: 1920p-h264
URL: rtsp://73.107.148.155:554/live.sdp | ISP: Comcast Cable Communications, LLC | RES: 1280p-h264
URL: rtsp://79.79.24.44:554/cam/realmonitor?channel=1&subtype=0 | ISP: TalkTalk | RES: 320p-h264
URL: rtsp://88.97.24.131:554/ | ISP: Zen Internet Ltd | RES: 1920p-h264
URL: rtsp://69.2.183.154:554/h264 | ISP: Easton Utilities Commission | RES: 1280p-h264
URL: rtsp://67.216.158.254:554/h264 | ISP: Hargray Communications Group, Inc. | RES: 720p-h264
URL: rtsp://67.248.166.4:554/h264 | ISP: Charter Communications | RES: 1920p-h264
URL: rtsp://91.203.26.116:554/ | ISP: Bravoport | RES: 1920p-h264
URL: rtsp://96.4.193.18:554/ | ISP: Zayo Bandwidth | RES: 1920p-h264
URL: rtsp://95.67.22.38:554/ | ISP: Cosmonova | RES: 640p-h264
URL: rtsp://67.86.154.34:554/h264 | ISP: Cablevision Systems Corp. | RES: 2560p-h264
URL: rtsp://70.15.234.97:554/live.sdp | ISP: PenTeleData Inc | RES: 1280p-h264
URL: rtsp://70.62.124.242:554/live.sdp | ISP: Spectrum | RES: 1920p-h264
URL: rtsp://73.136.81.1:554/live.sdp | ISP: Comcast Cable Communications | RES: 1280p-h264
URL: rtsp://72.28.63.23:554/live.sdp | ISP: PenTeleData Inc. | RES: 1280p-h264
URL: rtsp://96.231.159.192:554/ | ISP: Verizon Business | RES: 1280p-h264
URL: rtsp://50.239.254.195:554/Streaming/Channels/101 | ISP: Comcast Cable Communications, LLC | RES: 1280p-h264
URL: rtsp://64.67.49.240:554/h264 | ISP: PenTeleData Inc. | RES: 1920p-h264
URL: rtsp://98.46.200.50:554/ | ISP: Comcast Cable Communications, LLC | RES: 2048p-h264
URL: rtsp://46.35.238.220:554/Streaming/Channels/101 | ISP: Lancom Ltd. | RES: 1280p-h264
URL: rtsp://71.62.22.253:554/live.sdp | ISP: Comcast Cable Communications | RES: 1920p-h264
URL: rtsp://69.245.222.45:554/h264 | ISP: Comcast Cable Communications, LLC | RES: 1280p-h264
URL: rtsp://72.28.32.56:554/live.sdp | ISP: PenTeleData Inc. | RES: 1280p-h264
URL: rtsp://66.241.184.232:554/live.sdp | ISP: HUNTEL.NET | RES: 1920p-h264
URL: rtsp://68.8.75.59:554/live.sdp | ISP: Cox Communications Inc. | RES: 1920p-h264
URL: rtsp://50.248.18.90:554/h264 | ISP: Comcast Cable Communications, LLC | RES: 1920p-h264
URL: rtsp://98.100.43.34:554/ | ISP: Spectrum | RES: 1280p-h264
URL: rtsp://74.90.183.250:554/live.sdp | ISP: Cablevision Systems Corp. | RES: 1920p-h264
URL: rtsp://98.210.150.219:554/ | ISP: Comcast Cable Communications, LLC | RES: 720p-h264
URL: rtsp://71.190.100.166:554/live.sdp | ISP: Verizon Communications | RES: 1920p-h264
URL: rtsp://66.225.44.134:554/h264 | ISP: Syndeo Networks, Inc | RES: 1920p-h264
URL: rtsp://68.170.92.118:554/h264 | ISP: Grande Communications Networks, LLC | RES: 2688p-h264
URL: rtsp://98.58.98.61:554/ | ISP: Comcast Cable Communications, LLC | RES: 1280p-h264
URL: rtsp://218.93.2.2:554/Streaming/Channels/101 | ISP: Chinanet | RES: 1280p-h264
URL: rtsp://73.178.15.135:554/live.sdp | ISP: Comcast Cable Communications | RES: 1280p-h264
URL: rtsp://71.79.77.115:554/live.sdp | ISP: Spectrum | RES: 2688p-h264
URL: rtsp://98.230.200.164:554/ | ISP: Comcast Cable Communications, LLC | RES: 1920p-h264
URL: rtsp://71.105.25.13:554/live.sdp | ISP: Verizon Business | RES: 2688p-h264
URL: rtsp://74.90.99.251:554/live.sdp | ISP: Cablevision Systems Corp. | RES: 1920p-h264
URL: rtsp://76.152.201.253:554/live.sdp | ISP: Comcast Cable Communications, LLC | RES: 1920p-h264
URL: rtsp://67.197.56.52:554/h264 | ISP: Comporium | RES: 1920p-h264
URL: rtsp://98.184.41.253:554/ | ISP: Cox Communications Inc. | RES: 1280p-h264
URL: rtsp://64.222.227.247:554/h264 | ISP: Consolidated Communications, Inc. | RES: 1920p-h264
URL: rtsp://71.60.4.245:554/live.sdp | ISP: Comcast Cable Communications | RES: 2048p-h264
URL: rtsp://47.221.183.23:554/h264 | ISP: Suddenlink Communications | RES: 1920p-h264
URL: rtsp://73.205.25.22:554/live.sdp | ISP: Comcast Cable Communications | RES: 1280p-h264
URL: rtsp://216.105.180.193:554/cam/realmonitor?channel=1&subtype=0 | ISP: Plant TiftNet, Inc | RES: 2688p-h264
URL: rtsp://72.14.114.49:554/live.sdp | ISP: Midcontinent Communications | RES: 2560p-h264
URL: rtsp://213.123.222.247:554/cam/realmonitor?channel=1&subtype=0 | ISP: BT Public Internet Service | RES: 704p-h264
URL: rtsp://72.28.63.22:554/live.sdp | ISP: PenTeleData Inc. | RES: 1280p-h264
URL: rtsp://76.50.193.210:554/live.sdp | ISP: Charter Communications | RES: 1280p-h264
URL: rtsp://69.178.200.107:554/h264 | ISP: Dakota Central Telecommunications Cooperative | RES: 1920p-h264
URL: rtsp://82.2.227.204:554/live.sdp | ISP: Virgin Media | RES: 1280p-h264
URL: rtsp://69.178.200.211:554/h264 | ISP: Dakota Central Telecommunications Cooperative | RES: 1920p-h264
URL: rtsp://99.62.249.137:554/ | ISP: AT&T Enterprises, LLC | RES: 2560p-h264
URL: rtsp://47.206.199.37:554/Streaming/Channels/101 | ISP: Frontier Communications Corporation | RES: 1920p-h264
URL: rtsp://76.94.198.84:554/live.sdp | ISP: Charter Communications | RES: 800p-h264
URL: rtsp://96.255.205.217:554/ | ISP: Verizon Business | RES: 2688p-h264
URL: rtsp://73.137.176.226:554/live.sdp | ISP: Comcast Cable Communications | RES: 1920p-h264
URL: rtsp://67.184.85.41:554/h264 | ISP: Comcast Cable Communications, LLC | RES: 1920p-h264
URL: rtsp://67.233.151.239:554/live.sdp | ISP: CenturyLink Communications, LLC | RES: 2688p-h264
URL: rtsp://50.75.167.228:554/h264 | ISP: Spectrum | RES: 2048p-h264
URL: rtsp://68.101.199.67:554/live.sdp | ISP: Cox Communications Inc. | RES: 1920p-h264
URL: rtsp://73.122.213.96:554/live.sdp | ISP: Comcast Cable Communications, LLC | RES: 1280p-h264
URL: rtsp://63.229.231.49:554/h264 | ISP: CenturyLink | RES: 1280p-h264
URL: rtsp://81.30.161.211:554/live.sdp | ISP: Vinteleport DIal-Up | RES: 1280p-h264
URL: rtsp://76.88.33.165:554/live.sdp | ISP: Charter Communications | RES: 1280p-h264
URL: rtsp://71.223.27.69:554/live.sdp | ISP: CenturyLink Communications, LLC | RES: 1920p-h264
URL: rtsp://24.96.76.35:554/cam/realmonitor?channel=1&subtype=0 | ISP: WideOpenWest Finance LLC | RES: 1920p-h264
URL: rtsp://50.239.254.202:554/h264 | ISP: Comcast Cable Communications, LLC | RES: 1280p-h264
URL: rtsp://77.98.8.148:554/live.sdp | ISP: Virgin Media Limited | RES: 2688p-h264
URL: rtsp://98.152.237.130:554/ | ISP: Charter Communications Inc | RES: 640p-h264
URL: rtsp://75.146.72.65:554/live.sdp | ISP: Comcast Cable Communications, LLC | RES: 1920p-h264
URL: rtsp://86.136.117.209:554/live.sdp | ISP: BT Public Internet Service | RES: 2688p-h264
URL: rtsp://223.107.65.62:554/Streaming/Channels/101 | ISP: China Mobile communications corporation | RES: 1920p-h264
URL: rtsp://64.67.181.114:554/h264 | ISP: PenTeleData Inc. | RES: 1920p-h264
URL: rtsp://184.166.11.73:554/cam/realmonitor?channel=1&subtype=0 | ISP: Charter Communications | RES: 1280p-h264
URL: rtsp://91.143.66.85:554/cam/realmonitor?channel=1&subtype=0 | ISP: Excell Business Systems Ltd | RES: 640p-h264
URL: rtsp://78.30.197.122:554/live.sdp | ISP: Lancom Ltd. | RES: 1280p-h264
URL: rtsp://98.22.239.50:554/ | ISP: Windstream Communications LLC | RES: 1280p-h264
URL: rtsp://24.229.20.10:554/Streaming/Channels/101 | ISP: PenTeleData Inc. | RES: 640p-h264
URL: rtsp://64.67.133.125:554/h264 | ISP: PenTeleData Inc. | RES: 1280p-h264
URL: rtsp://81.143.204.247:554/live.sdp | ISP: BT Public Internet Service | RES: 2688p-h264
URL: rtsp://80.78.52.51:554/live.sdp | ISP: "NBI INTERNET" LLC | RES: 2048p-h264
URL: rtsp://86.165.89.94:554/live.sdp | ISP: BT Public Internet Service | RES: 1920p-h264
URL: rtsp://81.110.10.220:554/live.sdp | ISP: Virgin Media Limited | RES: 1280p-h264
URL: rtsp://99.33.196.36:554/ | ISP: AT&T Enterprises, LLC | RES: 1920p-h264
URL: rtsp://78.30.209.40:554/live.sdp | ISP: Lancom Ltd. | RES: 1280p-h264
URL: rtsp://24.229.173.5:554/Streaming/Channels/101 | ISP: PenTeleData Inc. | RES: 720p-h264
URL: rtsp://82.144.254.152:554/live.sdp | ISP: LinkConnect | RES: 1920p-h264
URL: rtsp://24.229.110.38:554/Streaming/Channels/101 | ISP: PenTeleData Inc. | RES: 720p-h264
URL: rtsp://185.6.185.126:554/cam/realmonitor?channel=1&subtype=0 | ISP: TOV TRK "Briz" | RES: 1280p-h264
URL: rtsp://75.97.243.150:554/live.sdp | ISP: PenTeleData Inc. | RES: 1280p-h264
URL: rtsp://46.63.0.110:554/Streaming/Channels/101 | ISP: X-city Customers and Private | RES: 1280p-h264
URL: rtsp://76.146.117.58:554/live.sdp | ISP: Comcast Cable Communications, LLC | RES: 1920p-h264
URL: rtsp://24.229.77.4:554/Streaming/Channels/101 | ISP: PenTeleData Inc. | RES: 720p-h264
URL: rtsp://76.89.144.189:554/live.sdp | ISP: Charter Communications | RES: 2048p-h264
URL: rtsp://46.64.8.44:554/Streaming/Channels/101 | ISP: Sky UK Limited | RES: 1920p-h264
URL: rtsp://86.166.99.35:554/live.sdp | ISP: BT Public Internet Service | RES: 1600p-h264
URL: rtsp://80.245.113.197:554/live.sdp | ISP: CRELCOM | RES: 1920p-h264
URL: rtsp://64.109.206.181:554/h264 | ISP: AT&T Enterprises, LLC | RES: 1920p-h264
URL: rtsp://216.36.22.63:554/Streaming/Channels/101 | ISP: Atlantic Broadband Finance | RES: 1280p-h264
URL: rtsp://218.201.175.30:554/cam/realmonitor?channel=1&subtype=0 | ISP: China Mobile communications corporation | RES: 1920p-h264
URL: rtsp://82.3.79.33:554/live.sdp | ISP: Virgin Media Limited | RES: 1280p-h264
URL: rtsp://91.221.252.26:554/live.sdp | ISP: CITY.NET LLC | RES: 1280p-h264
URL: rtsp://91.102.60.11:554/cam/realmonitor?channel=1&subtype=0 | ISP: Comms365 Limited | RES: 320p-h264
URL: rtsp://24.153.33.134:554/cam/realmonitor?channel=1&subtype=0 | ISP: Atlantic Broadband Finance | RES: 720p-h264
URL: rtsp://66.152.157.9:554/Streaming/Channels/101 | ISP: PenTeleData Inc. | RES: 720p-h264
URL: rtsp://70.187.146.103:554/cam/realmonitor?channel=1&subtype=0 | ISP: Cox Communications Inc. | RES: 1920p-h264
URL: rtsp://70.15.246.9:554/Streaming/Channels/101 | ISP: PenTeleData Inc. | RES: 1280p-h264
URL: rtsp://58.247.26.231:554/Streaming/Channels/101 | ISP: CNC Group CHINA169 Shanghai Province Network | RES: 1280p-h264
URL: rtsp://82.18.250.0:554/Streaming/Channels/101 | ISP: Virgin Media Limited | RES: 1920p-h264
""" # Cole sua lista completa aqui

def parse_cameras(data):
    cameras = []
    pattern = r"URL:\s*(rtsp://[^\s|]+).*?ISP:\s*([^|]+).*?RES:\s*([^\n|]+)"
    matches = re.findall(pattern, data, re.MULTILINE)
    for m in matches:
        url = m[0].strip()
        ip_m = re.search(r"rtsp://([\d\.]+)", url)
        cameras.append({
            "url": url, "ip": ip_m.group(1) if ip_m else "N/D",
            "isp": m[1].strip(), "res": m[2].strip()
        })
    return cameras

LISTA_CAMERAS = parse_cameras(RAW_DATA)

# --- MIDDLEWARE DE PROTEÇÃO ---
@app.before_request
def limit_remote_addr():
    if not ALLOWED_NETWORKS:
        return # Se nenhum IP foi passado, permite todos (opcional)

    # Pega o IP real do visitante (considerando proxies/VPNs se necessário)
    client_ip = ipaddress.ip_address(request.remote_addr)
    
    # Verifica se o IP do cliente está em algum dos blocos permitidos
    authorized = any(client_ip in net for net in ALLOWED_NETWORKS)
    
    if not authorized:
        print(f"🚫 Acesso negado para o IP: {client_ip}")
        abort(403) # Retorna erro "Forbidden"

# --- ROTAS ---
def gen_frames(cam_id):
    if cam_id >= len(LISTA_CAMERAS): return
    cap = cv2.VideoCapture(LISTA_CAMERAS[cam_id]['url'])
    while True:
        success, frame = cap.read()
        if not success: break
        frame = cv2.resize(frame, (480, 270)) 
        ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 60])
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
    cap.release()

@app.route('/')
def index():
    page = request.args.get('page', 0, type=int)
    per_page = 6
    total_pages = (len(LISTA_CAMERAS) + per_page - 1) // per_page
    start = page * per_page
    return render_template('index.html', cameras=LISTA_CAMERAS[start:start+6], 
                           page=page, total_pages=total_pages, start_index=start)

@app.route('/video_feed/<int:cam_id>')
def video_feed(cam_id):
    return Response(gen_frames(cam_id), mimetype='multipart/x-mixed-replace; boundary=frame')

if __name__ == '__main__':
    if ALLOWED_NETWORKS:
        print(f"🔒 Segurança Ativa. IPs permitidos: {[str(n) for n in ALLOWED_NETWORKS]}")
    else:
        print("🔓 Aviso: Nenhum IP de restrição fornecido. Acesso liberado.")
        
    app.run(host='0.0.0.0', port=5000, threaded=True)
