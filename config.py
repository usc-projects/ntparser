import sys, os, time, shutil
import re, json, zlib, base64, chardet, regex, unicodedata
import logging, portalocker, inspect
from send2trash import send2trash
from charset_normalizer import from_bytes
from logging.handlers import RotatingFileHandler
#local
from defaults import defaults, validator

#main
uio = {} # реестр интерфейсных элементов
structure = {} # динамическая структура данных: релизы, треки, обложки, документы
bstructure = {} # бекап структуры
bbcode = {} # словарь для записи имени и кода bbcode
params = {} # пользовательские настройки программы
sparams = {} # сессионные параметры (не сохраняются)
history = {} # история залитых изображений
country_flags = {} # словарь стран-флагов
progress = {} # состояние прогресс-бара: fill, text, style
messages = [] # FIFO-стек моментальных сообщений для пользователя
custom_tags = set() # сет для загрузки кастомных тегов
gui_refresh = 0.05 # частота обновления динамических элементов интерфейса
executor_workers = 10 # количество параллельных потоков асинхронных работников
request_timeout = 30 # предельное время ожидания запроса на попытку
request_retries = 10 # попыток запросов к хосту
download_retries = 9 # повторных попыток скачать файл
download_size = 20 # MB максимальный допустимый размер файла для скачивания
upload_jobs = 10 # количество одновременно заливаемых изображений
upload_timeout = (20, 40) # таймаут подключения, таймаут передачи данных
upload_retries = 4 # повторных попыток залить изображения
upload_cooldown = 3 # промежуток между попытками

#gui
version_flavour = ""
about = "Automatic release parser for New-Team.org"
epilog = "Codename: “Pochemuchka”\n\nProgramming: DarkVoyage\nFlags: Pretender\n\n2025-2027\nGNU GPL"
menu_shadow = {"left_root": (1, 0, 2, 2), "right_root": (2, 0, 1, 2), "submenu_right": (1, 1, 2, 2), "submenu_left": (2, 1, 1, 2)}
insert_args = {"insertwidth": 1, "insertontime": 300, "insertofftime": 300}
path_edge = ("\"", "'", ".", "..", "\\", "/")
common_formats = ("CD Album", "CD Single", "CD Maxi-Single", "CD EP", "CD Compilation", "Web Album", "Web Single", "Web Maxi-Single", "Web EP", "Web Compilation", "LP Album", "LP Compilation", "EP", "12” Maxi-Single", "7” Single")
common_sources = ("Qobuz", "Tidal", "Bandcamp", "Deezer", "iTunes", "Apple Music", "Amazon Music", "Beatport")

#paths
base_path = os.path.dirname(os.path.abspath(sys.argv[0]))
data_path = os.path.join(base_path, "data")
save_path = os.path.join(base_path, "save")
icon_file = os.path.join(base_path, "ntparser.ico")
version_file = os.path.join(base_path, "version")
config_file = os.path.join(data_path, "config.json")
backup_file = config_file + ".bak"
history_file = os.path.join(data_path, "history.json")
lock_file = os.path.join(data_path, "running")
log_file = os.path.join(data_path, "ntparser.log")
flags_file = os.path.join(data_path, "flags.json")
template_release = os.path.join(data_path, "template-release.txt")
template_collection = os.path.join(data_path, "template-collection.txt")
downloader_subdir = "!ntparser_downloader"

#parser
cd_pattern = r'(?i)(cd|disc|disk|vol|volume|part)[ _]?\d+'
artwk_dir = ("covers", "artwork", "artworks", "art", "scan", "scans", "images", "скан", "сканы", "обложки", "коврики", "накатка")
specs_dir = ("specs", "spectrum", "spectrums", "спеки", "спектр", "спектры")
audio_ext = (".flac", ".mp3")
image_ext = (".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tif", ".tiff", ".webp", ".avif")
texts_ext = (".log", ".cue", ".arc", ".accurip", ".tac", ".txt", ".nfo")
cover_name = ("cover", "folder", "front", "face", "thumbnail", "thumb", "обложка")
pfile_name = ("profile", "artist", "logo", "артист", "лого")
dummy_name = ("placeholder", "dummy", "default", "empty")
dummy_cover = next((os.path.join(data_path, f'{dum}{ext}') for dum in dummy_name for ext in image_ext if os.path.isfile(os.path.join(data_path, f'{dum}{ext}'))), None)

flac_modes = {1: "Mono", 2: "Stereo", 3: "2.1", 4: "Quad", 5: "5.0", 6: "5.1", 7: "6.1", 8: "7.1"}
mp3_modes = {0: "Stereo", 1: "Joint Stereo", 2: "Dual Channel", 3: "Mono"}
release_tags = ("album", "albumartist", "catalognumber", "codec", "codecext", "comment", "composer", "country", "genre", "label", "manufacturer", "matrix", "performer", "quality", "ripformat", "source", "format", "tool", "mode", "profile")
int_tags = ("date", "year", "tracknumber", "tracktotal", "totaltracks", "discnumber", "disctotal", "totaldiscs", "TRCK", "TPOS", "TDRC", "TDAT", "TYER")
equiv_tags = {"catalog": "catalognumber", "tracktotal": "totaltracks", "disctotal": "totaldiscs"}
txspairs = {"logs": {"Лог создания рипа EAC": ["EAC", "CRC", "Adapter", "Lead"], "Лог создания рипа XLD": ["X Lossless Decoder", "TOC", "CRC"], "Лог создания рипа CueRipper": ["CUERipper", "CRC"], "Лог создания рипа whipper": ["whipper", "TOC", "CRC"], "Лог создания рипа dBpoweramp": ["dBpoweramp", "TOC", "CRC"]}, "cues": {"Содержание индексной карты": ["FILE", "INDEX 01", "TRACK 01", "AUDIO"]}, "arcs": {"Лог AccurateRip/CueToolsDB": ["CUETools", "CTDB TOCID", "AccurateRip ID"]}, "tacs": {"Лог проверки качества": ["auCDtect"]}, "drls": {"Динамический диапазон": ["DR", "RMS", "--", "=="]}, "nfos": {"NFO": ["$#N#F#O#$"]}, "txts": {"Описание": []}}

collection_cfg = ("collection-df", "collection-pl", "collection-cs")
tracklist_cfg = ("tracklist-df", "tracklist-pm", "tracklist-cs")
bbcode_sign = "[align=center][font=monospace][size=8][b]design · [url=https://new-team.org/viewtopic.php?t=92569]ntparser[/url][/b][/size][/font][/align]"

#downloader
img_signatures = {"jpeg": (b"\xff\xd8\xff",), "png": (b"\x89PNG\r\n\x1a\n",), "gif": (b"GIF87a", b"GIF89a"), "bmp": (b"BM",), "webp": (b"RIFF",), "tiff": (b"II*\x00", b"MM\x00*"), "ico": (b"\x00\x00\x01\x00",)}

#uploader
artwk_cfg = ("1m", "jpeg", 80, "auto", 200, "preview")
cover_cfg = ("500l", "jpeg", 85, "auto", 200, "direct")
infmt_compatible = ("GIF")
infmt_lossless = ("PNG", "BMP", "TIFF")
remote_img = ("http", "[url=", "[img]")

resize_modes = {"l": lambda a, b: max(a, b), "s": lambda a, b: min(a, b), "m": lambda a, b: (a * b / 1_000_000) ** 0.5, "w": lambda a, _: a, "h": lambda _, b: b, "a": lambda a, b: avrg({a, b})}
resize_presets = {"500px": "500l", "600px": "600l", "700px": "700l", "800px": "800l", "source": "0z", "custom": lambda: get_param("uploader", "custom_size")}
resize_scales = {"imin": 16, "imax": 5000, "idef": 500, "istp": 1, "fmin": 0.01, "fmax": 5, "fdef": 1.00, "fstp": 0.01}
specs_cfg = ("0z", "auto", 9, "sharp", 200, "preview")

#config init
keys_json = ["###NTPARSER-STRUCTURE###", "###NTPARSER-HISTORY###"]
load_flags = lambda: country_flags.update(load_json(flags_file, None))
load_history = lambda: history.update(load_json(history_file, keys_json[1], True))
save_history = lambda: save_json(history_file, history, "", keys_json[1])
nfo_words = ("releasenotes", "groupnotes", "ascii")
oem_symgraph = "░▒▓│┤╡╢╖╕╣║╗╝╜╛┐└┴┬├─┼╞╟╚╔╩╦╠═╬╧╨╤╥╙╒╓╫╪┘┌█▄▌▐▀"
log_format = logging.Formatter('%(asctime)s %(levelname)s %(message)s', datefmt='%Y-%m-%d %H:%M:%S')
log_level = logging.INFO # уровень логов — DEBUG, INFO, WARNING, ERROR, CRITICAL



class safewrite(RotatingFileHandler):
	def __init__(self, filename, mode='a', maxBytes=0, backupCount=0, encoding=None, delay=False):
		super().__init__(filename, mode, maxBytes, backupCount, encoding=encoding, delay=delay)
	def emit(self, record):
		msg = self.format(record) + self.terminator
		stream = self.stream
		try:
			portalocker.lock(stream, portalocker.LOCK_EX)
			# Проверяем, нужно ли делать ротацию — делаем её до записи
			if self.shouldRollover(record):
				self.doRollover()
				# После ротации self.stream меняется, обновим локальный stream
				stream = self.stream
				portalocker.lock(stream, portalocker.LOCK_EX)
			# Записываем и сбрасываем буфер
			stream.write(msg)
			stream.flush()
		except Exception as e:
			logger.error(f'Safewrite: {e}.')
		finally:
			portalocker.unlock(stream)

def load_config():

	def make_backup(source, target):
		try:
			shutil.copy2(source, target)
			logger.debug("Резервный файл настроек создан.")
		except Exception as e:
			logger.error(f'Не удалось создать резервный файл настроек: {e}.')

	# Попытка загрузки основного конфига
	try:
		if os.path.isfile(config_file):
			with open(config_file, "r", encoding="utf-8") as f:
				loaded = json.load(f)
				logger.debug("Основной файл настроек прочитан.")
			if isinstance(loaded, dict):
				params.update(validator(injvs(loaded, defaults)))
				logger.info("Загружен основной файл настроек.")
				# Если бекап основного файла отсутствует — сразу создать его
				if not os.path.isfile(backup_file):
					logger.debug("Бекап отсутствует. Делаем резерв основного файла настроек.")
					make_backup(config_file, backup_file)
				return
			else:
				logger.warning("Основной файл настроек повреждён. Пробуем резервный...")
		else:
			logger.info("Основной файл настроек отсутствует. Пробуем резервный...")
	except Exception as e:
		logger.error(f'Ошибка при загрузке основного файла настроек: {e}. Пробуем резервный...')

	# Попытка загрузки резервного файла настроек
	try:
		if os.path.isfile(backup_file):
			with open(backup_file, "r", encoding="utf-8") as f:
				loaded = json.load(f)
				logger.debug("Резервный файл настроек прочитан.")
			if isinstance(loaded, dict):
				params.update(validator(injvs(loaded, defaults)))
				logger.info("Загружен бекап настроек.")
				# Восстановить основной файл настроек из бекапа
				try:
					with open(config_file, "w", encoding="utf-8") as f:
						json.dump(loaded, f, indent="\t", ensure_ascii=False)
						logger.info("Основной файл восстановлен из резервного.")
				except Exception as e:
					logger.warning(f'Не удалось восстановить основной файл настроек: {e}.')
			else:
				logger.warning("Бекап повреждён.")
		else:
			params.update(defaults.params)
			logger.info("Резервный файл настроек тоже отсутствует. Это нормально для первого запуска. Базовые настройки загружены!")
	except Exception as e:
		logger.critical(f'Ошибка при загрузке резервного файла настроек: {e}. Что-то не так с файловой системой?')

def save_config():
	try:
		loaded = None
		saving = sorts(params)
		# Прочитать текущий конфиг
		if os.path.isfile(config_file):
			with open(config_file, "r", encoding="utf-8") as f:
				loaded = json.load(f)
				logger.debug("Основной файл настроек загружен для сравнения.")
			# Если конфиг изменился - делаем резерв основного
			if loaded != saving:
				shutil.copy2(config_file, backup_file)
				logger.info("Настройки изменились. Резервируем основной файл настроек.")
				with open(config_file, "w", encoding="utf-8") as f:
					json.dump(saving, f, indent="\t", ensure_ascii=False)
					logger.info("Текущие настройки сохранены в основной файл.")
			# Если же не изменился - всё равно делаем резерв основного, в том случае если резерва нет
			elif not os.path.isfile(backup_file):
				shutil.copy2(config_file, backup_file)
				logger.info("Настройки не изменились, но резервный файл отсутствует. Резервируем.")
			else:
				logger.debug("Настройки не изменились. Ничего не делаем.")
		else:
			with open(config_file, "w", encoding="utf-8") as f:
				json.dump(saving, f, indent="\t", ensure_ascii=False)
				logger.info("Основной файл настроек отсутствует. Текущие настройки сохранены в основной файл.")
	except Exception as e:
		logger.critical(f'Ошибка при сохранении конфига: {e}. Что-то не так с файловой системой?')

def set_param(sect, param, value):
	global params, sparams
	if sect:
		dst = params if sect != "session" else sparams
		cv = dst.setdefault(sect, {})
		if param:
			cv = cv.get(param)
			if cv != value:
				dst[sect][param] = value
		else:
			if cv != value and isinstance(value, dict):
				dst[sect] = value
	elif param:
		cv = params.get(param)
		if cv != value:
			params[param] = value
	else:
		raise IndexError("Set parameter malformed call")

def get_param(sect, param):
	if sect:
		src = params if sect != "session" else sparams
		if param:
			return src.get(sect, {}).get(param)
		return src.get(sect, {})
	elif param:
		return params.get(param)
	else:
		raise IndexError("Get parameter malformed call")

def load_json(file, key = keys_json[0], make = False):
	try:
		if make and not os.path.isfile(file):
			with open(file, "w", encoding="utf-8") as f:
				if key:
					f.write(f'{key}\n')
				json.dump({}, f, indent="\t", ensure_ascii=False)
				logger.info(f'File {os.path.basename(file)} created')
		if not os.path.isfile(file):
			raise ValueError("JSON file path given doesn’t exist.")
		with open(file, "r", encoding="utf-8") as f:
			if key in keys_json and not key in f.readline():
				raise Exception(f'JSON file is not {key.strip("#")} file.')
			content = json.load(f)
			logger.info(f'File {os.path.basename(file)} loaded')
		return content
	except Exception as e:
		logger.error(e)

def save_json(spath = save_path, obj = None, name = "dump", key = keys_json[0]):
	try:
		if not obj:
			obj = structure
		if os.path.isfile(spath) and spath.endswith(".json"):
			filename = os.path.basename(spath)
			file = spath
		else:
			if not os.path.isdir(spath):
				spath = save_path
			if obj == structure:
				if len(structure) > 1: # custom group structure
					name = "сollection"
				else:
					name = next(iter(structure))
			timestamp = time.strftime("%Y%m%d%H%M%S")
			checksum = zlib.crc32(json.dumps(obj).encode("utf-8")) & 0xFFFFFFFF
			filename = f'structure_{timestamp}_{name[:100]}_{str(hex(checksum)[2:]).upper()}.json'
			file = os.path.join(spath, filename)
		os.makedirs(os.path.dirname(file), exist_ok=True)
		with open(file, "w", encoding="utf-8") as f:
			if key:
				f.write(f'{key}\n')
			json.dump(obj, f, indent="\t", ensure_ascii=False)
		return f'{filename} сохранён в {spath}.'
	except Exception as e:
		logger.error(e)

def save_bbcode(spath = None):
	try:
		code = bbcode.get("code")
		name = bbcode.get("name")
		timestamp = time.strftime("%Y%m%d%H%M%S")
		checksum = zlib.crc32(str(code).encode("utf-8")) & 0xFFFFFFFF
		filename = f'bbcode_{timestamp}_{name[:100]}_{str(hex(checksum)[2:]).upper()}.txt'
		sp = spath if os.path.isdir(spath) else save_path
		file = os.path.join(sp, filename)
		os.makedirs(os.path.dirname(file), exist_ok=True)
		with open(file, "w", encoding="utf-8") as f:
			f.write(str(code))
		return f'{filename} сохранён в {sp}.'
	except Exception as e:
		logger.error(e)

def do_history(data, mime, dl = None, pl = None):
	checksum = zlib.crc32(data) & 0xFFFFFFFF
	dataname = f'{mime.split("/")[1]}.{len(data)}.{str(hex(checksum)[2:]).upper()}'
	if not (dl and pl):
		return history.get(dataname)
	history.update(((dataname, (dl, pl)),))

def setup_logging():
	logger = logging.getLogger()
	logger.setLevel(log_level)
	if not os.path.isfile(log_file):
		os.makedirs(os.path.dirname(log_file), exist_ok=True)
		open(log_file, "w").close()
	file_handler = safewrite(log_file, maxBytes=10*1024*1024, backupCount=5, encoding='utf-8')
	file_handler.setFormatter(log_format)
	logger.addHandler(file_handler)

	# Если запущено из консоли — добавим вывод и туда
	if sys.stdout and sys.stdout.isatty():
		console_handler = logging.StreamHandler(sys.stdout)
		console_handler.setFormatter(log_format)
		logger.addHandler(console_handler)

	return logger

logger = setup_logging()



###HELPING FUNCTIONS###
def fix(value, name=None, limit=100):
	frame = inspect.currentframe().f_back
	sub = None
	for var, val in frame.f_locals.items():
		if val is value:
			sub = var
			break
	name = f'{name}:{sub}' if name and sub else sub
	s = str(value)
	short = s if len(s) <= limit else s[:limit] + "…"
	print(f'[FIX] {name or "?"} ({type(value).__name__}, len={len(s)}): {short}')

def usm(m):
	messages.append(m)
	logger.info(m)

def pgupd(p: int, d: int, t: str = ""):
	global progress
	d = d or 100
	progress["fill"] = round(p/d*100)
	progress["text"] = t or f'{p}/{d}'
	progress["style"] = "init.Horizontal.TProgressbar"

def pgerr():
	progress["text"] = "ERROR"
	progress["style"] = "err.Horizontal.TProgressbar"

def dectx(file):
	try:
		with open(file, "rb") as f:
			raw = f.read()
		enc1 = chardet.detect(raw)["encoding"]
		enc2 = (ee := from_bytes(raw).best()) and ee.encoding
		with open(file, "r", encoding=enc1) as f:
			etry1 = f.read()
		with open(file, "r", encoding=enc2) as f:
			etry2 = f.read()
		with open(file, "r", encoding="cp437") as f:
			ntry = f.read()
		nfos = txspairs.get("nfos", {})
		nsig = next(iter(txspairs.get("nfos", {}).values()))[0]
		if isnfo(etry1):
			return nsig + etry1
		elif isnfo(etry2):
			return nsig + etry2
		elif isnfo(ntry):
			return nsig + ntry
		return etry1 if etry1 == etry2 else etry2
	except Exception as e:
		raise LookupError(f'Ошибка чтения текстового файла: {file}') from e

def isnfo(txt: str, score: int = 0, match: int = 4) -> bool:
	if re.search(rf'{[oem_symgraph]}{{4,}}', txt):
		score += 2
		ttxt = tt(txt)
		if re.search(rf'{[oem_symgraph]}{{4,}}', ttxt):
			score += 2
	score += sum(1 for k in nfo_words if k in txt.lower())
	return score >= match

def tt(t: str) -> str:
	ls = t.splitlines()
	w = max(len(l) for l in ls)
	ls = [l.ljust(w) for l in ls]
	return "\n".join("".join(l[x] for l in ls) for x in range(w))

def ztx(data, pfx="ztx:"):
	if isinstance(data, str) and data.startswith(pfx):
		b64 = data[len(pfx):]
		try:
			raw = base64.b64decode(b64)
			return zlib.decompress(raw).decode("utf-8")
		except Exception:
			raise ValueError("Некорректные данные ztx-формата.")
	elif isinstance(data, str):
		compressed = zlib.compress(data.encode("utf-8"))
		b64 = base64.b64encode(compressed).decode("ascii")
		return pfx + b64
	else:
		raise TypeError("ztx принимает только str или ztx:b64")

def walk(node, sect):
	if isinstance(node, dict):
		if sect in node:
			yield node
		for child in node.values():
			yield from walk(child, sect)

def extvl(node, *sections):
	try:
		collection = []
		if not isinstance(node, dict):
			raise IndexError("Structure is incorrect.")
		for section in sections:
			for album in walk(node, section):
				item = album.get(section, [])
				if isinstance(item, list):
					collection.extend(item)
				else:
					collection.append(item)
		return collection
	except Exception as e:
		raise IndexError("Ошибка извлечения значений структуры.") from e

def extnd(node, *sections):
	try:
		collection = []
		if not isinstance(node, dict):
			raise IndexError("Structure is incorrect.")
		for section in sections:
			if isinstance(section, str):
				collection.extend(list(walk(node, section)))
			else:
				raise ValueError("Section is expected to be str-type.")
			return collection
	except Exception as e:
		raise IndexError("Ошибка извлечения нодов структуры.") from e

def injvs(pc: dict, pd: dict):
	for k in pd:
		if k in pc:
			if all(isinstance(p[k], dict) for p in (pc, pd)):
				pc[k] = injvs(pc[k], pd[k])
		else:
			pc[k] = pd[k]
	return pc

def injds(sm: dict, ss: dict):
	for k in ss:
		if not k in sm:
			sm[k] = ss[k]
		if all(isinstance(s[k], dict) for s in (sm, ss)):
			if ss[k] and all(isinstance(v, dict) for v in ss[k].values()):
				sm[k] = injds(sm[k], ss[k])
	return sm

def sback():
	if bstructure:
		if bstructure.get("_isolated_start"):
			structure.clear()
			bstructure.clear()
		else:
			structure.clear()
			structure.update(bstructure)
			bstructure.clear()
	elif structure:
		bstructure.update(structure)
		structure.clear()
	else:
		bstructure.setdefault("_isolated_start", True)

def nxval(*vs, default=""):
	for v in vs:
		if v is None:
			continue
		elif (isinstance(v, int) and v != 0) or (isinstance(v, str) and v.strip() and "Unknown" not in v):
			return v
	else:
		if any(isinstance(v, int) for v in vs):
			return 0
		return default

def nsort(path: str):
	def nat(s):
		return [int(t) if t.isdigit() else t.lower() for t in re.split(r'(\d+)', s)]
	comps = []
	for part in path.split(os.sep):
		name, ext = os.path.splitext(part)
		nat_name = nat(name)
		ext = ext.lower()
		name_len = len(name)
		comps.append((nat_name, ext, name_len))
	return tuple(comps)

def sorts(s):
	if isinstance(s, dict):
		return {k: sorts(s[k]) for k in sorted(s, key=nsort)}
	return s

def fnum(num, nums, zm=1):
	return str(num).zfill(max(zm, len(str(nums))))

def ftime(seconds, hours):
	if hours:
		return f'{seconds//3600:02}:{(seconds%3600)//60:02}:{seconds%60:02}'
	return f'{seconds//60:02}:{seconds%60:02}'

def fsmpr(sr, ex=False):
	sr_khz = sr//1000
	if ex and sr_khz < 100:
		return f'_{sr_khz}'
	return str(sr_khz)

def flink(dl, pl, fs):
	if fs == "tagged":
		return f'[img]{dl}[/img]'
	elif fs == "linked":
		return f'[url={dl}][img]{dl}[/img][/url]'
	elif fs == "preview":
		return f'[url={dl}][img]{pl}[/img][/url]'
	else:
		return dl

def avrg(x):
	if isinstance(x, (tuple, list, set)) and all(isinstance(n, (int, float)) for n in x):
		return sum(x)/len(x)
	else:
		raise ValueError("Error in avrg. Not digit-list?")

def chnrm(s: str) -> str:
	un = unicodedata.normalize("NFKD", s)
	return "".join(c for c in un if unicodedata.category(c) != "Mn")

def sterm(name: str):
	name = chnrm(name.lower())
	cleaned = regex.sub(r'[^\p{L}\p{N}\s]+', " ", name)
	cleaned = regex.sub(r'\s+', " ", cleaned).strip()
	return set(cleaned.split()) if cleaned else set()

def sdfp(path: str):
	if not os.path.exists(path):
		raise ValueError("Safe del error: path doesn’t exist.")
	try:
		send2trash(path)
	except:
		try:
			os.remove(path)
		except Exception as e:
			raise Exception from e

def ifhs(data: bytes) -> str | None:
	for f, sigs in img_signatures.items():
		for s in sigs:
			if data.startswith(s):
				if s == b"RIFF":
					if data[8:12] == b"WEBP":
						return f
					continue
				return f
	return None
