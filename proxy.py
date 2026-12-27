import winreg, subprocess, socket, ssl
# local
from config import set_param, get_param, logger

# =========================================================
#  ГЛОБАЛЬНЫЕ НАСТРОЙКИ
# =========================================================

TEST_HOST = "example.com"
TEST_PORT_HTTPS = 443
TEST_PORT_HTTP = 80
TCP_TIMEOUT = 10
DETECT_TIMEOUT = 5
RECV_BUF = 4096

# =========================================================
#  SYSTEM PROXY DETECTION
# =========================================================

def get_winhttp_proxy():
	try:
		out = subprocess.check_output(
			["netsh", "winhttp", "show", "proxy"],
			encoding="utf-8",
			stderr=subprocess.DEVNULL
		)
	except Exception:
		return None

	for line in out.splitlines():
		if "Proxy Server(s)" in line:
			proxy = line.split(":", 1)[1].strip()
			if proxy.lower() != "direct" and proxy:
				return proxy
	return None

def get_wininet_proxy():
	try:
		key = winreg.OpenKey(
			winreg.HKEY_CURRENT_USER,
			r"Software\Microsoft\Windows\CurrentVersion\Internet Settings"
		)
		proxy_enable, _ = winreg.QueryValueEx(key, "ProxyEnable")
		if proxy_enable != 1:
			return None

		proxy_server, _ = winreg.QueryValueEx(key, "ProxyServer")
		return proxy_server.strip() if proxy_server else None

	except Exception:
		return None

# =========================================================
#  ВСПОМОГАТЕЛЬНОЕ: ПАРСИНГ И НОРМАЛИЗАЦИЯ
# =========================================================

def strip_scheme(proxy: str) -> str:
	proxy = proxy.strip()
	for prefix in ("socks5h://", "socks5://", "socks4a://", "socks4://", "http://", "https://"):
		if proxy.lower().startswith(prefix):
			return proxy[len(prefix):]
	return proxy

def split_host_port(proxy: str):
	proxy = strip_scheme(proxy)
	if ":" not in proxy:
		return None, None
	host, port = proxy.rsplit(":", 1)
	try:
		port = int(port)
	except Exception:
		return None, None
	return host.strip(), port

def normalize_proxy_string(proxy: str, ptype: str) -> str:
	proxy = proxy.strip()
	core = strip_scheme(proxy)

	if not core:
		return ""

	if ptype == "SOCKS5":
		return "socks5h://" + core
	if ptype == "SOCKS4":
		return "socks4://" + core
	if ptype in ("HTTP", "CONNECT", "HTTPS"):
		# для клиента достаточно http://, https:// можно оставить как есть
		if proxy.lower().startswith("https://"):
			return "https://" + core
		return "http://" + core

	return proxy

# =========================================================
#  SOCKS5 TEST
# =========================================================

def test_socks5(host: str, port: int) -> bool:
	try:
		s = socket.create_connection((host, port), timeout=TCP_TIMEOUT)

		# greeting
		s.sendall(b"\x05\x01\x00")
		resp = s.recv(2)
		if resp != b"\x05\x00":
			s.close()
			return False

		# CONNECT to TEST_HOST:443
		host_bytes = TEST_HOST.encode("idna")
		req = (
			b"\x05\x01\x00\x03" +
			bytes([len(host_bytes)]) +
			host_bytes +
			TEST_PORT_HTTPS.to_bytes(2, "big")
		)
		s.sendall(req)
		resp = s.recv(10)
		if len(resp) < 2 or resp[1] != 0x00:
			s.close()
			return False

		# TLS
		ctx = ssl.create_default_context()
		tls = ctx.wrap_socket(s, server_hostname=TEST_HOST)
		tls.sendall(f"GET / HTTP/1.1\r\nHost: {TEST_HOST}\r\n\r\n".encode())
		data = tls.recv(RECV_BUF)
		tls.close()
		return b"http" in data.lower()
	except Exception as e:
		logger.error(f"SOCKS5 test error: {e}")
		return False

# =========================================================
#  SOCKS4 TEST
# =========================================================

def test_socks4(host: str, port: int) -> bool:
	try:
		s = socket.create_connection((host, port), timeout=TCP_TIMEOUT)

		# SOCKS4: CONNECT to TEST_HOST:443 (SOCKS4a)
		# VN=4, CD=1, DSTPORT, DSTIP=0.0.0.1, USERID="", DOMAIN, 0x00
		dst_port = TEST_PORT_HTTPS.to_bytes(2, "big")
		dst_ip = b"\x00\x00\x00\x01"
		domain = TEST_HOST.encode("idna")
		req = b"\x04\x01" + dst_port + dst_ip + b"\x00" + domain + b"\x00"
		s.sendall(req)
		resp = s.recv(8)
		if len(resp) < 2 or resp[1] != 0x5A:
			s.close()
			return False
		# TLS
		ctx = ssl.create_default_context()
		tls = ctx.wrap_socket(s, server_hostname=TEST_HOST)
		tls.sendall(f"GET / HTTP/1.1\r\nHost: {TEST_HOST}\r\n\r\n".encode())
		data = tls.recv(RECV_BUF)
		tls.close()
		return b"http" in data.lower()
	except Exception as e:
		logger.error(f"SOCKS4 test error: {e}")
		return False

# =========================================================
#  CONNECT PROXY TEST
# =========================================================

def test_connect(host: str, port: int) -> bool:
	try:
		s = socket.create_connection((host, port), timeout=TCP_TIMEOUT)

		req = (
			f"CONNECT {TEST_HOST}:{TEST_PORT_HTTPS} HTTP/1.1\r\n"
			f"Host: {TEST_HOST}\r\n\r\n"
		).encode()
		s.sendall(req)
		resp = s.recv(200).lower()
		if b"200" not in resp:
			s.close()
			return False
		ctx = ssl.create_default_context()
		tls = ctx.wrap_socket(s, server_hostname=TEST_HOST)
		tls.sendall(f"GET / HTTP/1.1\r\nHost: {TEST_HOST}\r\n\r\n".encode())
		data = tls.recv(RECV_BUF)
		tls.close()
		return b"http" in data.lower()
	except Exception as e:
		logger.error(f"CONNECT proxy test error: {e}")
		return False

# =========================================================
#  HTTP PROXY TEST (без CONNECT)
# =========================================================

def test_http(host: str, port: int) -> bool:
	try:
		s = socket.create_connection((host, port), timeout=TCP_TIMEOUT)
		req = (
			f"GET http://{TEST_HOST}/ HTTP/1.1\r\n"
			f"Host: {TEST_HOST}\r\n\r\n"
		).encode()
		s.sendall(req)
		data = s.recv(RECV_BUF)
		s.close()
		return b"http" in data.lower()
	except Exception as e:
		logger.error(f"HTTP proxy test error: {e}")
		return False

# =========================================================
#  HTTPS PROXY TEST (редко, но бывает)
# =========================================================

def test_https(host: str, port: int) -> bool:
	try:
		s = socket.create_connection((host, port), timeout=TCP_TIMEOUT)
		ctx = ssl.create_default_context()
		tls = ctx.wrap_socket(s, server_hostname=host)
		req = (
			f"GET https://{TEST_HOST}/ HTTP/1.1\r\n"
			f"Host: {TEST_HOST}\r\n\r\n"
		).encode()
		tls.sendall(req)
		data = tls.recv(RECV_BUF)
		tls.close()
		return b"http" in data.lower()
	except Exception as e:
		logger.error(f"HTTPS proxy test error: {e}")
		return False

# =========================================================
#  PROXY TYPE DETECTION
# =========================================================

def detect_proxy_type(host: str, port: int) -> str:
	"""Возвращает: SOCKS5 / SOCKS4 / CONNECT / HTTP / HTTPS / UNKNOWN"""
	# SOCKS5
	try:
		s = socket.create_connection((host, port), timeout=DETECT_TIMEOUT)
		s.sendall(b"\x05\x01\x00")
		resp = s.recv(2)
		s.close()
		if resp == b"\x05\x00":
			return "SOCKS5"
	except Exception:
		pass
	# SOCKS4
	try:
		s = socket.create_connection((host, port), timeout=DETECT_TIMEOUT)
		dst_port = TEST_PORT_HTTPS.to_bytes(2, "big")
		dst_ip = b"\x00\x00\x00\x01"
		domain = TEST_HOST.encode("idna")
		req = b"\x04\x01" + dst_port + dst_ip + b"\x00" + domain + b"\x00"
		s.sendall(req)
		resp = s.recv(8)
		s.close()
		if len(resp) >= 2 and resp[1] == 0x5A:
			return "SOCKS4"
	except Exception:
		pass
	# CONNECT
	try:
		s = socket.create_connection((host, port), timeout=DETECT_TIMEOUT)
		req = (
			f"CONNECT {TEST_HOST}:{TEST_PORT_HTTPS} HTTP/1.1\r\n"
			f"Host: {TEST_HOST}\r\n\r\n"
		).encode()
		s.sendall(req)
		resp = s.recv(200).lower()
		s.close()
		if b"200" in resp and b"connect" in resp:
			return "CONNECT"
	except Exception:
		pass
	# HTTP
	try:
		s = socket.create_connection((host, port), timeout=DETECT_TIMEOUT)
		req = (
			f"GET http://{TEST_HOST}/ HTTP/1.1\r\n"
			f"Host: {TEST_HOST}\r\n\r\n"
		).encode()
		s.sendall(req)
		resp = s.recv(200).lower()
		s.close()
		if b"http" in resp:
			return "HTTP"
	except Exception:
		pass
	# HTTPS
	try:
		s = socket.create_connection((host, port), timeout=DETECT_TIMEOUT)
		ctx = ssl.create_default_context()
		tls = ctx.wrap_socket(s, server_hostname=host)
		tls.sendall(f"GET / HTTP/1.1\r\nHost: {host}\r\n\r\n".encode())
		resp = tls.recv(200).lower()
		tls.close()
		if b"http" in resp:
			return "HTTPS"
	except Exception:
		pass
	return "UNKNOWN"

# =========================================================
#  UNIVERSAL PROXY TESTER
# =========================================================

def test_proxy(proxy_string: str):
	host, port = split_host_port(proxy_string)
	if not host or not port:
		return False, "UNKNOWN"
	ptype = detect_proxy_type(host, port)
	logger.info(f"Proxy detect: {proxy_string} → {ptype}")
	if ptype == "SOCKS5":
		ok = test_socks5(host, port)
	elif ptype == "SOCKS4":
		ok = test_socks4(host, port)
	elif ptype == "CONNECT":
		ok = test_connect(host, port)
	elif ptype == "HTTP":
		ok = test_http(host, port)
	elif ptype == "HTTPS":
		ok = test_https(host, port)
	else:
		ok = False
	if not ok:
		logger.error("Proxy test error: test failed")
	return ok, ptype

# =========================================================
#  SAVE WORKING PROXY
# =========================================================

def save_working_proxy(ptype: str, proxy_norm: str):
	if not proxy_norm:
		return
	try:
		if ptype in ("SOCKS5", "SOCKS4", "CONNECT"):
			set_param("session", "http_proxy", proxy_norm)
			set_param("session", "https_proxy", proxy_norm)
		elif ptype == "HTTP":
			set_param("session", "http_proxy", proxy_norm)
		elif ptype == "HTTPS":
			set_param("session", "https_proxy", proxy_norm)
	except Exception as e:
		raise Exception("Ошибка сохранения прокси в сессионные параметры.") from e

# =========================================================
#  MAIN ENTRY POINT
# =========================================================

def resolve_proxy():
	try:
		sys_proxy = get_param("user", "sys_proxy")
	except Exception as e:
		raise Exception("Ошибка загрузки параметра системного прокси из пользовательских настроек.") from e

	# ---------------------------------------------------------
	# SYSTEM PROXY
	# ---------------------------------------------------------
	if sys_proxy:
		logger.debug("Ищем системный прокси.")

		# WinHTTP
		proxy = get_winhttp_proxy()
		if proxy:
			ok, ptype = test_proxy(proxy)
			proxy_norm = normalize_proxy_string(proxy, ptype if ok else "UNKNOWN")
			save_working_proxy(ptype if ok else "UNKNOWN", proxy_norm if ok else "")
			return (
				f"Системный прокси WinHTTP ({ptype}) обнаружен: {proxy_norm}. "
				f"Тест {'успешен' if ok else 'не пройден'}."
			)
		# WinINET
		proxy = get_wininet_proxy()
		if proxy:
			ok, ptype = test_proxy(proxy)
			proxy_norm = normalize_proxy_string(proxy, ptype if ok else "UNKNOWN")
			save_working_proxy(ptype if ok else "UNKNOWN", proxy_norm if ok else "")
			return (
				f"Системный прокси WinINET ({ptype}) обнаружен: {proxy_norm}. "
				f"Тест {'успешен' if ok else 'не пройден'}."
			)
		
		logger.info("Системный прокси не обнаружен.")

	# ---------------------------------------------------------
	# CONFIG PROXY
	# ---------------------------------------------------------
	logger.debug("Проверяем прокси из пользовательских настроек.")
	try:
		http_proxy = get_param("user", "http_proxy")
		https_proxy = get_param("user", "https_proxy")
	except Exception as e:
		raise Exception("Ошибка загрузки адресов прокси из пользовательских настроек.") from e

	if not (http_proxy or https_proxy):
		logger.info("Прокси в настройках не указаны. Работаем без прокси.")

	# HTTP
	if http_proxy:
		ok, ptype = test_proxy(http_proxy)
		if ok:
			proxy_norm = normalize_proxy_string(http_proxy, ptype)
			save_working_proxy(ptype, proxy_norm)
			logger.info(f"HTTP-прокси ({ptype}) {proxy_norm}: тест успешен.")
		else:
			logger.info(f"HTTP-прокси {http_proxy}: тест не пройден.")

	# HTTPS
	if https_proxy:
		ok, ptype = test_proxy(https_proxy)
		if ok:
			proxy_norm = normalize_proxy_string(https_proxy, ptype)
			save_working_proxy(ptype, proxy_norm)
			logger.info(f"HTTPS-прокси ({ptype}) {proxy_norm}: тест успешен.")
		else:
			logger.info(f"HTTPS-прокси {https_proxy}: тест не пройден.")
