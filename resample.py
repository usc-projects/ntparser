from dataclasses import dataclass
from PIL import Image, ImageFilter
import cv2
import numpy as np
#local
from config import logger, fix

# ---------------------------------------------------------
# PREFILTER
# ---------------------------------------------------------
@dataclass
class PrefilterProfile:
	blur: float
	sharp: float

PREFILTER_PROFILES = {
	"turbid":  PrefilterProfile(blur=1.25, sharp=0.05),
	"smooth":  PrefilterProfile(blur=0.75, sharp=0.15),
	"balance": PrefilterProfile(blur=0.45, sharp=0.25),
	"sharp":   PrefilterProfile(blur=0.25, sharp=0.75),
	"harsh":   PrefilterProfile(blur=0.05, sharp=1.45),
}

def apply_prefilter(arr: np.ndarray, mode: str, scale: float) -> np.ndarray:
	prof = PREFILTER_PROFILES[mode]
	h, w = arr.shape[:2]
	mp = (w * h) / 1_000_000.0
	brush = max(1.0, min(3.0, 2.0 * mp))
	sf = min(1.0, (scale - 1.0) / 3.0)
	sigma = prof.blur * brush * sf
	if sigma > 0.05:
		arr_blur = cv2.GaussianBlur(arr, (0, 0), sigmaX=sigma, sigmaY=sigma, borderType=cv2.BORDER_REPLICATE)
	else:
		arr_blur = arr
	sharp_sigma = 0.5 * brush
	blur_sharp = cv2.GaussianBlur(arr_blur, (0, 0), sigmaX=sharp_sigma, sigmaY=sharp_sigma, borderType=cv2.BORDER_REPLICATE)
	amount = prof.sharp * (1.0 - 0.6 * sf)
	out = cv2.addWeighted(arr_blur, 1.0 + amount, blur_sharp, -amount, 0)
	return out

def _to_gray(arr: np.ndarray) -> np.ndarray:
	if arr.shape[2] == 1:
		return arr[..., 0].astype(np.float32)
	return cv2.cvtColor(arr.astype(np.float32), cv2.COLOR_RGBA2GRAY)

def evaluate_noise(arr: np.ndarray, block: int = 5) -> float:
	H, W = arr.shape
	size = (min(H, W) // block) * block
	canvas = arr[:size, :size]

	noise_values = []

	for y in range(0, size, block):
		for x in range(0, size, block):
			patch = canvas[y:y+block, x:x+block]
			noise_values.append(float(patch.max() - patch.min()))

	noise_values = np.array(noise_values, dtype=np.float32)
	if noise_values.size == 0:
		return 0.0

	# бины по силе шума в блоке
	bins = np.array([0, 5, 10, 20, 30, 50, 80, 256], dtype=np.float32)
	centers = np.array([2.5, 7.5, 15, 25, 40, 65, 120], dtype=np.float32)
	weights = np.array([0.1, 0.3, 0.6, 1.0, 1.5, 2.0, 3.0], dtype=np.float32)

	hist, _ = np.histogram(noise_values, bins=bins)

	# средневзвешенный шум блока (0–255)
	# сначала средний контраст по центрам бинов
	mean_contrast = float((hist * centers).sum() / max(1, hist.sum()))
	# усиливаем вклад сильных шумов
	weighted_mean = float((hist * centers * weights).sum() / max(1, hist.sum()))

	# можно взять либо weighted_mean, либо смесь
	noise_raw = weighted_mean  # ожидаем 0–255

	# нормализация 0–255 → 0–100
	noise_norm = max(0.0, min(100.0, noise_raw * 0.390625))

	return noise_norm


def evaluate_sharp(arr: np.ndarray, threshold: int = 25) -> float:
	H, W = arr.shape
	# горизонтальные и вертикальные перепады
	dh = np.abs(arr[:, 1:] - arr[:, :-1])
	dv = np.abs(arr[1:, :] - arr[:-1, :])
	edges = np.concatenate([dh.ravel(), dv.ravel()])
	edges = edges[edges >= threshold]
	if edges.size == 0:
		return 0.0
	# диапазоны контраста
	bins = np.array([25, 50, 75, 100, 125, 150, 256], dtype=np.int16)
	centers = np.array([37, 62, 87, 112, 137, 190], dtype=np.float32)  # условные центры групп
	hist, _ = np.histogram(edges, bins=bins)
	total_edges = hist.sum()
	# средневзвешенный контраст
	mean_contrast = float((hist * centers).sum() / max(1, total_edges))  # 0–255
	# плотность перепадов (приближённо)
	max_possible_edges = (H * (W - 1)) + ((H - 1) * W)
	edge_density = total_edges / max_possible_edges  # 0–1
	# хотим:
	# - высокий mean_contrast
	# - умеренную плотность (не шумовая каша)
	# clamp плотности, чтобы не убивать всё
	density_penalty = np.clip(edge_density, 0.0, 0.7)  # всё выше 70% считаем шумом
	sharp_raw = mean_contrast * (1.0 - density_penalty)
	# нормализация 0–255 → 0–100
	sharp_norm = max(0.0, min(100.0, sharp_raw * 0.390625))
	return sharp_norm

def auto_mode_selector(arr: np.ndarray, scale: float) -> str:
	gray = _to_gray(arr)
	sharpN = evaluate_sharp(gray)
	noiseN = evaluate_noise(gray)
	log = lambda mode: (logger.info(f'AUTO: mode={mode}, sharp={sharpN:.1f}, noise={noiseN:.1f}'), mode)[1]
	if noiseN >= 50:
		return log("turbid")
	if sharpN > 50 or 25 > noiseN < 50:
		return log("smooth")
	if 10 < sharpN <= 25 and 10 < noiseN <= 20:
		return log("sharp")
	if sharpN <= 10 and noiseN <= 10:
		return log("harsh")
	return log("balance")
# ---------------------------------------------------------
# Public API
# ---------------------------------------------------------
def ntresize(img: Image.Image, td: tuple[int, int], prefilter: str = "off") -> Image.Image:
	try:
		src_w, src_h = img.size
		dst_w, dst_h = td
		scale_x = src_w / dst_w
		scale_y = src_h / dst_h
		scale = float((scale_x + scale_y) * 0.5)
		arr = np.array(img, dtype=np.uint8)
		
		if prefilter == "auto":
			if scale >= 1.4:
				minsize = min(dst_w, dst_h)
				arr_prev = np.array(img.resize((minsize, minsize), Image.LANCZOS), dtype=np.uint8)
				pfmode = auto_mode_selector(arr_prev, scale)
			elif 1.2 <= scale < 1.4:
				pfmode = "balance"
			else:
				pfmode = "off"
		elif scale < 1.2:
			pfmode = "off"
		else:
			pfmode = prefilter
		if pfmode != "off":
			arr = apply_prefilter(arr, pfmode, scale)
		
		img_pref = Image.fromarray(arr)	
		rsmode = Image.LANCZOS if scale >= 2.0 else Image.BICUBIC
		resized = img_pref.resize((dst_w, dst_h), resample=rsmode)
		return resized
	except Exception as e:
		raise ValueError("Error in ntresize.") from e

def monochrome(img, tolerance=0.03, coverage=0.99):
# Модуль определения моносовместимости и преобразования RGBA > LLLA
# tolerance — допустимое среднее различие каналов
# coverage — минимальное моно-покрытие изображения
	try:
		arr = np.asarray(img, dtype=np.float32)
		R = arr[..., 0:1]
		G = arr[..., 1:2]
		B = arr[..., 2:3]
		A = arr[..., 3:4]
		M = (R + G + B) / 3
		gray = np.concatenate([M, M, M, A], axis=2)
		diff = (np.abs(R - M) + np.abs(G - M) + np.abs(B - M)) / 255
		result = np.mean(diff < tolerance) >= coverage
		mono = Image.fromarray(np.clip(gray, 0, 255).astype(np.uint8))
		out = mono if result else img
		return result, out
	except Exception as e:
		raise ValueError("Error in monochrome converter.") from e

def alphamean(img, tolerance=0.02, coverage=0.02):
# Модуль определения содержательности альфа-канала
# threshold — допустимое среднее значение прозрачности
# coverage — максимальное альфа-покрытие изображения
	try:
		arr = np.asarray(img, dtype=np.float32)
		alpha = arr[..., 3:4]
		diff = np.abs(alpha - 255) / 255
		result = np.mean(diff > tolerance) <= coverage
		return result
	except Exception as e:
		raise ValueError("Error in alpha checker.") from e
