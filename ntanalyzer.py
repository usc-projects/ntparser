import sys, os, subprocess, threading, librosa, math, json
sys.dont_write_bytecode = True

import soundfile as sf
import numpy as np
import tkinter as tk
import matplotlib
import matplotlib.pyplot as plt

from tkinter import filedialog, ttk
from tkinterdnd2 import DND_FILES, TkinterDnD
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from PIL import Image
from mutagen.mp3 import MP3
from mutagen.flac import FLAC
import imageio.v3 as imageio

#local
from resample import ntresize
# ==============================
# GLOBALS
# ==============================
matplotlib.use("Agg")  # отключает GUI, включает offscreen rendering
DATASET_OUTPUT_DIR = r"F:\Test\dataset"
conf = {
	"spec": {
		"chunk": 60, # seconds
		"dbmin": -120.0,
		"dbmax": 0.0
	},
	"stft": {
		"fft": 4096, # not less than hop | coarse <- value -> fine
		"hop": 512, # not less than oversample | fine <- value -> coarse
		"oversample": 2, # sharp more noise <- value -> smooth less noise
		"mode": "median" # mean/median
	}
}
# ==============================
# 1. Encode FLAC → MP3 presets
# ==============================
CBR_PRESETS = [f"-b.{i}" for i in range(32, 321, 32) if i != 288]
#ABR_PRESETS = [f"--abr.{i}" for i in range(32, 321, 32) if x != 288]
#VBR_PRESETS = [f"-V.{i}" for i in range(10)]  # V0..V9
ALL_PRESETS = CBR_PRESETS# + ABR_PRESETS + VBR_PRESETS

def encode_decode_with_lame(pcm, sr, p):
	pcm = np.asarray(pcm, dtype=np.float32)

	# --- 1. Пишем WAV 16 bit в память ---
	buf = BytesIO()
	sf.write(buf, pcm, 44100, format="WAV", subtype="PCM_16")
	wav_bytes = buf.getvalue()

	# --- 2. Кодирование через LAME с фиксированным 44.1 kHz ---
	arg1, arg2 = p.split(".")  # например "-b.32" -> "-b", "32"

	enc = subprocess.Popen(
		["lame", "--resample", "44.1", arg1, arg2, "-", "-"],
		stdin=subprocess.PIPE,
		stdout=subprocess.PIPE,
		stderr=subprocess.PIPE
	)
	mp3_bytes, enc_err = enc.communicate(wav_bytes)
	print("LAME encode stderr:")
	print(enc_err.decode(errors="ignore"))
	# enc_err можно логировать, если нужно

	# --- 3. Декодирование через LAME обратно в WAV ---
	dec = subprocess.Popen(
		["lame", "--decode", "-", "-"],
		stdin=subprocess.PIPE,
		stdout=subprocess.PIPE,
		stderr=subprocess.PIPE
	)
	wav_dec_bytes, dec_err = dec.communicate(mp3_bytes)
	print("LAME decode stderr:")
	print(dec_err.decode(errors="ignore"))
	# dec_err тоже можно логировать

	# --- 4. Читаем декодированный WAV как float32 ---
	if len(wav_dec_bytes) < 1000:
		raise ValueError("Decoded WAV too short or empty — возможно, LAME не выдал корректный поток.")
	try:
		pcm_dec, sr_dec = sf.read(BytesIO(wav_dec_bytes), dtype="float32")
	except Exception as e:
		raise RuntimeError(f"Ошибка чтения WAV после декодирования MP3: {e}")
	if pcm_dec.ndim > 1:
		pcm_dec = pcm_dec.mean(axis=1)

	# --- 5. Выравниваем длину по входу, чтобы позиционирование совпадало ---
	L = min(len(pcm), len(pcm_dec))
	pcm_dec = pcm_dec[:L]

	return pcm_dec

def log_remap(S_db, a=5.0):
	T, F = S_db.shape
	x = np.linspace(0.0, 1.0, F)
	x_log = 1.0 - (np.log(1.0 + a * (1.0 - x)) / np.log(1.0 + a))
	freq_map = (x_log * (F - 1)).astype(np.int32)
	S_log = np.empty_like(S_db)
	for i in range(F):
		S_log[:, i] = S_db[:, freq_map[i]]
	return S_log

def stft_db_log(x, a=5.0):
	S_db = stft_db(x)  # твоя функция
	S_log = log_remap(S_db, a=a)
	return S_log

def stft_db(x):
	n_fft=conf["stft"]["fft"]
	hop=conf["stft"]["hop"]
	oversample=conf["stft"]["oversample"]
	osmode=conf["stft"]["mode"]
	hop_fine = hop // oversample
	win = np.hanning(n_fft).astype(np.float32)
	frames = []
	scale = n_fft // 8
	for start in range(0, len(x) - n_fft, hop_fine):
		seg = x[start:start+n_fft] * win
		spec = np.fft.rfft(seg) / scale
		mag = np.abs(spec)
		frames.append(mag)
	S_hi = np.array(frames)
	T_hi, F = S_hi.shape
	T_lo = (T_hi // oversample) * oversample
	S_hi = S_hi[:T_lo].reshape(-1, oversample, F)
	if osmode == "mean":
		S = S_hi.mean(axis=1)
	else:
		S = np.median(S_hi, axis=1)
	S = np.maximum(S, 1e-20)
	S_db = 20.0 * np.log10(S)
	return S_db

def measure_global_peak_db_pcm(fpath, chunk):
	with sf.SoundFile(fpath) as f:
		sr = f.samplerate
		total_frames = len(f)
		fpc = int(chunk * sr)
		read_frames = 0
		global_peak = 0.0
		while read_frames < total_frames:
			frames_to_read = min(fpc, total_frames - read_frames)
			pcm = f.read(frames_to_read, dtype="float32")
			read_frames += frames_to_read
			if pcm.ndim == 1:
				block_peak = np.max(np.abs(pcm))
			else:
				block_peak = np.max(np.abs(pcm))
			if block_peak > global_peak:
				global_peak = block_peak
		# пиковый уровень в dBFS (ref = 1.0)
		peak_db = 20 * np.log10(global_peak) if global_peak > 0 else -np.inf
		return peak_db

def renderchunk(S_db, db_min, db_max):
	x = np.clip(S_db, db_min, db_max)
	x = (x - db_min) / (db_max - db_min)
	x = (x * 65535).astype(np.uint16)
	buffer = BytesIO()
	imageio.imwrite(buffer, x, format="png", extension=".png")
	return Image.open(BytesIO(buffer.getvalue()))

def chunkpanorama(images: list[Image.Image]) -> Image.Image:
	cmode = next(img.mode for img in images)
	widths = [img.width for img in images]
	heights = [img.height for img in images]
	total_width = sum(widths)
	max_height = max(heights)
	result = Image.new(cmode, (total_width, max_height))
	x_offset = 0
	for img in images:
		result.paste(img, (x_offset, 0))
		x_offset += img.width
	return result#.resize(tuple(x // 2 for x in result.size), Image.LANCZOS)

def process_track(fpath):
	chunk = conf["spec"]["chunk"]
	db_min = conf["spec"]["dbmin"]
	db_max = conf["spec"]["dbmax"]
	ichunks = []
	os.makedirs(DATASET_OUTPUT_DIR, exist_ok=True)
	peak_db = measure_global_peak_db_pcm(fpath, chunk)
	gain_db = -peak_db
	print(f"PCM peak: {peak_db:.2f} dBFS, gain: +{gain_db:.2f} dB")
	with sf.SoundFile(fpath) as f:
		sr = f.samplerate
		total_frames = len(f)
		fpc = int(chunk * sr)
		read_frames = 0
		while read_frames < total_frames:
			frames_to_read = min(fpc, total_frames - read_frames)
			pcm = f.read(frames_to_read, dtype="float32")
			read_frames += frames_to_read
			# левый канал для визуализации
			if pcm.ndim == 2:
				pcm_mono = pcm[:, 0]
			else:
				pcm_mono = pcm
			# dBFS относительно 1.0 + глобальный gain
			#S_db = stft_db(pcm_mono) + gain_db
			S_db = stft_db_log(pcm_mono, 100) + gain_db
			print("min:", S_db.min())
			print("1%:", np.percentile(S_db, 1))
			print("10%:", np.percentile(S_db, 10))
			print("median:", np.median(S_db))
			S_db = S_db.T[::-1, :]  # freq × time, низкие частоты внизу
			ichunks.append(renderchunk(S_db, db_min, db_max))
	out_path = os.path.join(DATASET_OUTPUT_DIR, f"{os.path.basename(fpath)}.png")
	chunkpanorama(ichunks).save(out_path, format="PNG", compress_level=9)




# ==========================
#   БАЗА ЗНАНИЙ
# ==========================

class KnowledgeBase:
	def __init__(self, path="ntanalyzer_knowledge.json"):
		self.path = path
		self.data = {}
		self._lock = threading.Lock()
		self._load()
		if "parameters" not in self.data:
			self.data["parameters"] = {}

	def _load(self):
		if os.path.isfile(self.path):
			try:
				with open(self.path, "r", encoding="utf-8") as f:
					self.data = json.load(f)
			except Exception:
				self.data = {}
		else:
			self.data = {}

	def _save(self):
		try:
			with open(self.path, "w", encoding="utf-8") as f:
				json.dump(self.data, f, ensure_ascii=False, indent="\t")
		except Exception:
			pass

	def add_sample(self, label, features):
		with self._lock:
			self.data.setdefault(label, []).append(features)
			self._save()
		print(f"[KB] Added sample to '{label}': {features}")

	def save_parameters(self, params: dict):
		with self._lock:
			self.data["parameters"] = params
			self._save()
		print("[KB] Saved calibration parameters:", params)

	def load_parameters(self):
		return self.data.get("parameters", {})



# ==========================
#   ВСПОМОГАТЕЛЬНЫЕ СТРУКТУРЫ
# ==========================

class FileTask:
	def __init__(self, path, label=None):
		self.path = path
		self.label = label  # lossless/mp3/aac/ogg/opus/...
		self.total_chunks = 0
		self.processed_chunks = 0
		self.done = False
		self.error = None
		self.score = None
		self.category = None
		self.dr = None
		self.features = None  # словарь с признаками
		self.saved_to_kb = False
		self._lock = threading.Lock()

	def set_progress(self, message, value):
		self.progress_message = message
		self.progress = value
		# если GUI слушает обновления — вызвать callback
		if hasattr(self, "on_progress"):
			self.on_progress(message, value)

	def set_result(self, *args):
		self.result = args

	def set_error(self, msg):
		self.error = msg

	def set_total_chunks(self, n):
		with self._lock:
			self.total_chunks = n

	def inc_processed(self):
		with self._lock:
			self.processed_chunks += 1

	def set_result(self, score, category, dr, features):
		with self._lock:
			self.score = score
			self.category = category
			self.dr = dr
			self.features = features
			self.done = True

	def set_error(self, err):
		with self._lock:
			self.error = err
			self.done = True

	def get_progress(self):
		with self._lock:
			if self.total_chunks <= 0:
				return 0.0
			return min(1.0, self.processed_chunks / self.total_chunks)


# ==========================
#   ОСНОВНОЙ АНАЛИЗАТОР
# ==========================

class NTAnalyzer:
	def __init__(self, max_workers=4):
		self.executor = ThreadPoolExecutor(max_workers=max_workers)

	def analyze_async(self, path, task: FileTask):
		return self.executor.submit(self._analyze_file, path, task)

	def _analyze_file(self, path, task: FileTask):
		try:
			# Колбэк для прогресса
			def progress_callback(message, progress):
				# message: текстовое описание
				# progress: число 0.0–1.0
				try:
					score = float(progress)
					task.set_progress(message, score)
				except Exception as e:
					print(f"[progress_callback ERROR] {text}: {e}")

			# Запуск анализа
			result = process_track(path)

			# Когда всё готово
			task.set_result("OK", "", "", "")

		except Exception as e:
			task.set_error(str(e))


# ==========================
#   TKINTER GUI
# ==========================

class AudioAnalyzerGUI:
	def __init__(self, root):
		self.root = root
		self.root.title("Audio Authenticity Analyzer")
		self.root.geometry("800x500")

		self.analyzer = NTAnalyzer(max_workers=4)
		self.kb = KnowledgeBase()
		self.tasks_by_item = {}

		self.tree = ttk.Treeview(root, columns=("file", "score", "dr", "params"), show="headings")
		self.tree.heading("file", text="Файл")
		self.tree.heading("score", text="Оценка")
		self.tree.heading("dr", text="DR")
		self.tree.heading("params", text="Параметры")
		self.tree.column("file", width=400)
		self.tree.column("score", width=100)
		self.tree.column("dr", width=50)
		self.tree.column("params", width=200)
		self.tree.pack(fill="both", expand=True, padx=10, pady=10)
		self.tree.drop_target_register(DND_FILES)
		self.tree.dnd_bind('<<Drop>>', self.on_drop)
		self.tree.bind("<Delete>", self.delete_selected_rows)

		# --- Строка 1: задачи ---
		frame_tasks = tk.Frame(root)
		frame_tasks.pack(fill="x", padx=10, pady=5)
		btn_add = tk.Button(frame_tasks, text="Добавить файлы", command=self.add_files)
		btn_add.pack(side="left", padx=5)
		btn_clear = tk.Button(frame_tasks, text="Очистить список", command=self.clear_list)
		btn_clear.pack(side="left", padx=5)
		btn_calib = tk.Button(frame_tasks, text="Калибровать скорер", command=self.calibrate_scorer)
		btn_calib.pack(side="left", padx=5)
		btn_plot = tk.Button(frame_tasks, text="График", command=self.show_plot)
		btn_plot.pack(side="left", padx=5)

		# --- Строка 2: анализ ---
		frame_analyze = tk.Frame(root)
		frame_analyze.pack(fill="x", padx=10, pady=5)
		btn_analyze = tk.Button(frame_analyze, text="Анализировать", command=self.analyze_files)
		btn_analyze.pack(side="left", padx=5)
		btn_lossless = tk.Button(frame_analyze, text="Lossless", command=lambda: self.analyze_files("lossless"))
		btn_lossless.pack(side="left", padx=5)
		btn_mp3 = tk.Button(frame_analyze, text="MP3", command=lambda: self.analyze_files("mp3"))
		btn_mp3.pack(side="left", padx=5)
		btn_aac = tk.Button(frame_analyze, text="AAC", command=lambda: self.analyze_files("aac"))
		btn_aac.pack(side="left", padx=5)
		btn_ogg = tk.Button(frame_analyze, text="OGG", command=lambda: self.analyze_files("ogg"))
		btn_ogg.pack(side="left", padx=5)
		btn_opus = tk.Button(frame_analyze, text="Opus", command=lambda: self.analyze_files("opus"))
		btn_opus.pack(side="left", padx=5)

		self.root.after(200, self.update_progress)

	def add_files(self):
		paths = filedialog.askopenfilenames()
		for p in paths:
			item = self.tree.insert("", "end", values=(p, "", "", ""))
			self.tasks_by_item[item] = FileTask(p)
			self.tree.set(item, "file", self.shorten_path(p))

	def on_drop(self, event):
		paths = self.root.splitlist(event.data)
		for p in paths:
			if os.path.isfile(p):
				item = self.tree.insert("", "end", values=(p, "", "", ""))
				self.tasks_by_item[item] = FileTask(p)
				self.tree.set(item, "file", self.shorten_path(p))

	def delete_selected_rows(self, event=None):
		selected = self.tree.selection()
		for item in selected:
			# удаляем задачу, если есть
			if item in self.tasks_by_item:
				del self.tasks_by_item[item]
			# удаляем строку из таблицы
			self.tree.delete(item)

	def analyze_files(self, label=None):
		for item in self.tree.get_children():
			task = self.tasks_by_item.get(item)

			if task is None:
				full_path = self.tree.item(item)["values"][0]
				task = FileTask(full_path, label=label)
				self.tasks_by_item[item] = task
			else:
				task.label = label

			self.tree.set(item, "file", self.shorten_path(task.path))
			self.tree.set(item, "score", "0% (ожидание)")
			self.tree.set(item, "dr", "")
			self.tree.set(item, "params", self.format_params(task))

			self.analyzer.analyze_async(task.path, task)

	def update_progress(self):
		for item, task in list(self.tasks_by_item.items()):
			if task is None:
				continue

			if task.done:
				if task.error is not None:
					self.tree.set(item, "score", f"Ошибка: {task.error}")
					self.tree.set(item, "dr", "")
				else:
					score = task.score
					cat = task.category
					dr = task.dr
					self.tree.set(item, "score", f"{score:.1f}% ({cat})")
					self.tree.set(item, "dr", f"{dr:.1f}" if dr is not None else "")

				# Если есть метка класса — сохраняем в базу знаний
				if task.label and task.features and not task.saved_to_kb:

					if task.label == "mp3":
						audio = MP3(task.path)
						info = audio.info
						tags = audio.tags or {}

						# --- BITRATE ---
						bitrate = info.bitrate // 1000
						task.features["bitrate"] = bitrate

						# --- CHANNELS ---
						mode = str(info.mode).upper()
						ch = info.channels

						mapping = {
							"STEREO": "s",
							"JOINTSTEREO": "j",
							"DUALCHANNEL": "d",
							"MONO": "m"
						}

						task.features["channels"] = f"{ch}{mapping.get(mode, '')}"

						# --- TOOL (кодек) ---
						tool = None

						if info.encoder_info:
							# Пример: "LAME 3.100"
							tool = info.encoder_info
							if ".0+" in tool:
								tool = tool.replace(".0+", "")

						# TSSE — самый надёжный источник
						elif "TSSE" in tags:
							t = str(tags["TSSE"])
							if "LAME" in t.upper():
								tool = t.replace(" ", "")
							elif t.strip().upper() == "MP3":
								tool = "FHG"

						# TENC — второй источник
						elif not tool and "TENC" in tags:
							t = str(tags["TENC"])
							if "LAME" in t.upper():
								tool = t.replace(" ", "")
							elif t.strip().upper() == "MP3":
								tool = "FHG"

						else:
							tool = "Unknown"

						task.features["tool"] = tool

						# --- BITRATE MODE + PROFILE ---
						mode = str(info.bitrate_mode)
						if mode == "BitrateMode.UNKNOWN":
							if (info.bitrate // 1000) % 8 == 0:
								mode = "CBR"
							else:
								mode = "VBR"
						else:
							mode = mode.split(".")[-1]  # BitrateMode.VBR → VBR

						profile = None

						# Encoder Settings (LAME writes -VX)
						es = info.encoder_settings
						if es and "-V" in es:
							v = es.split("-V")[-1][1:]
							profile = f"V{v}"

						if mode == "VBR":

							def guess_profile(b):
								if 240 <= b < 320: return 0
								if 220 <= b < 240: return 1
								if 180 <= b < 220: return 2
								if 170 <= b < 180: return 3
								if 150 <= b < 170: return 4
								if 130 <= b < 150: return 5
								if 115 <= b < 130: return 6
								if 100 <= b < 115: return 7
								if 85  <= b < 100: return 8
								if 65  <= b < 85:  return 9
								return None

							# If no profile — infer from bitrate
							if not profile and mode == "VBR":
								profile = f"VBR V{guess_profile(bitrate)}"

						task.features["bitrate_mode"] = profile if profile else mode

					elif task.label == "lossless":

						def normalize_bit_depth(subtype_info):
							s = subtype_info.lower()
							# float
							if "float" in s:
								# ищем число
								for n in ("32", "64"):
									if n in s:
										return f"{n}f"
								return "f"
							# integer PCM
							for n in ("8", "16", "24", "32"):
								if n in s:
									return f"{n}i"
							# fallback
							return subtype_info

						# извлекаем FLAC/WAV параметры
						f = sf.SoundFile(task.path)
						task.features["sample_rate"] = f.samplerate
						task.features["bit_depth"] = normalize_bit_depth(f.subtype_info)
						task.features["channels"] = str(f.channels)
						# Если FLAC — читаем битрейт через mutagen
						if task.path.lower().endswith(".flac"):
							info = FLAC(task.path)
							task.features["bitrate"] = info.info.bitrate // 1000
						else:
							# WAV/AIFF — битрейт не сохраняем
							pass

					self.kb.add_sample(task.label, task.features)
					task.saved_to_kb = True

			else:
				progress = task.get_progress() * 100.0
				self.tree.set(item, "score", f"{progress:.0f}% (анализ...)")

		self.root.after(200, self.update_progress)

	def clear_list(self):
		# Удаляем все строки из таблицы
		for item in self.tree.get_children():
			self.tree.delete(item)
		# Очищаем словарь задач
		self.tasks_by_item.clear()

	def calibrate_scorer(self):
		kb = self.kb.data

		if "lossless" not in kb or "mp3" not in kb:
			print("Недостаточно данных для калибровки")
			return

		loss = kb["lossless"]
		mp3 = kb["mp3"]

		if not loss or not mp3:
			print("Недостаточно данных для калибровки")
			return

		# Средние признаки
		def avg(lst, key):
			return float(np.mean([x[key] for x in lst]))

		L_hf = avg(loss, "mean_hf")
		L_holes = avg(loss, "mean_holes")
		L_zero = avg(loss, "mean_zero")

		M_hf = avg(mp3, "mean_hf")
		M_holes = avg(mp3, "mean_holes")
		M_zero = avg(mp3, "mean_zero")

		# Простейшая нормализация:
		# хотим:
		#   lossless → 90
		#   mp3 → 10

		# Решаем веса вручную (можно улучшить позже)
		hf_weight = 1.0 / max(1e-6, abs(L_hf - M_hf))
		holes_weight = 1.0 / max(1e-6, abs(L_holes - M_holes))
		zero_weight = 1.0 / max(1e-6, abs(L_zero - M_zero))

		params = {
			"hf_weight": hf_weight,
			"holes_weight": holes_weight,
			"zero_weight": zero_weight,
			"offset": 0.0
		}

		self.kb.save_parameters(params)
		print("Калибровка завершена:", params)

	def show_plot(self):
		sel = self.tree.selection()
		if not sel:
			return

		item = sel[0]
		path = self.tree.item(item)["values"][0]

		data, sr = sf.read(path, dtype="float32", always_2d=False)
		if data.ndim > 1:
			data = data.mean(axis=1)

		S = np.abs(librosa.stft(data, n_fft=4096, hop_length=1024))
		S_db = librosa.amplitude_to_db(S, ref=np.max)

		plt.figure(figsize=(10, 6))
		librosa.display.specshow(S_db, sr=sr, x_axis="time", y_axis="log")
		plt.colorbar(format="%+2.0f dB")
		plt.title(f"Спектр: {os.path.basename(path)}")
		plt.show()

	def format_params(self, task):
		f = task.features or {}
		parts = []
		if "sample_rate" in f:
			parts.append(f"{f['sample_rate']/1000:.1f}k")
		if "bit_depth" in f:
			parts.append(f["bit_depth"])
		if "bitrate" in f:
			parts.append(f"{f['bitrate']}k")
		if "bitrate_mode" in f:
			parts.append(f["bitrate_mode"])
		if "tool" in f and f["tool"] != "Unknown":
			parts.append(f["tool"])
		return " / ".join(parts)

	def shorten_filename(self, filename, max_len=40):
		# Если имя и так короткое — возвращаем как есть
		if len(filename) <= max_len:
			return filename

		min_start = 10
		min_end = 10

		if min_start + min_end >= max_len:
			return filename[:min_start] + "…" + filename[-min_end:]

		start_len = max_len - min_end - 1  # 1 под "…"
		if start_len < min_start:
			start_len = min_start

		return filename[:start_len] + "…" + filename[-min_end:]

	def shorten_path(self, path, max_len=60):
		dirname, filename = os.path.split(path)

		# сначала сокращаем имя файла
		filename = self.shorten_filename(filename)

		short_full = os.path.join(dirname, filename)
		if len(short_full) <= max_len:
			return short_full

		min_start = 15
		min_end = len(filename) + 5  # "/…/"

		if min_start + min_end >= max_len:
			return dirname[:min_start] + "/…/" + filename

		start_len = max_len - min_end
		if start_len < min_start:
			start_len = min_start

		return dirname[:start_len] + "/…/" + filename



# ==========================
#   MAIN
# ==========================

if __name__ == "__main__":
	root = TkinterDnD.Tk()
	app = AudioAnalyzerGUI(root)
	root.mainloop()
