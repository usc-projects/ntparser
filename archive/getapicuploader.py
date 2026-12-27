import os, asyncio, time, base64, json
from PIL import Image
from io import BytesIO
#local modules
import config
from config import logger

def wait_for_load(timeout):
	start = time.time()
	while time.time() - start < timeout:
		ready = config.webview_window.evaluate_js("document.readyState")
		if ready == "complete":
			return
		time.sleep(0.1)
	raise TimeoutError(f"Load timeout: URL не изменился за {timeout} секунд")

def wait_for_navigation(current_url, timeout):
	"""
	Ждём, пока URL страницы изменится относительно старого.
	:param current_url: исходный URL, который должен поменяться
	:param timeout: максимальное время ожидания в секундах
	:param check_interval: интервал между проверками
	"""
	start = time.time()
	while time.time() - start < timeout:
		new_url = config.webview_window.evaluate_js("window.location.href")
		if new_url != current_url:
			# Подождать, пока страница загрузится полностью (необязательно)
			wait_for_load(10)
			return
		time.sleep(0.2)
	raise TimeoutError(f"Navigation timeout: URL не изменился за {timeout} секунд")

async def prepare_covers(target_size=500, format='JPEG', quality=85):
	result = []
	covers = config.extract_values(config.structure, "covers", flatten = True)
	for cover in covers:
		try:
			with Image.open(cover) as img:
				if img.mode != "RGB":
					img = img.convert("RGB")
				if target_size == "original":
					target_size = img.size
				if format == "original":
					format = img.format
				data = list(img.getdata())
				width, height = img.size
				img = Image.new(img.mode, img.size)
				img.putdata(data)
				scale = target_size / max(width, height)
				new_size = (int(width * scale), int(height * scale))
				img = img.resize(new_size, Image.Resampling.LANCZOS)
				buffer = BytesIO()
				img.save(buffer, format=format, quality=quality)
				data = buffer.getvalue()
				name = os.path.basename(cover)
				result.append((name, data))
		except Exception as e:
			logger.error(e)
	return result

async def replace_cover_links(cover_links):
	cover_nodes = config.extract_nodes(config.structure, "covers")
	cover_paths = config.extract_values(config.structure, "covers", flatten = True)
	link_index = 0
	if len(cover_paths) != len(cover_links):
		raise IndexError(f"Количество входящих обложек: ({len(cover_nodes)})\nне совпадает с количеством залитых: ({len(cover_links)})")
	for node in cover_nodes:
		new_links = []
		for _ in node["covers"]:
			new_links.append(cover_links[link_index])
			link_index += 1
		node["covers"] = new_links
	logger.debug("Ссылки на обложки в структуре заменены на залитые на хостинг.")

def dropzone_injection(filelist):
	# Преобразуем список файлов в формат base64
	b64list = []
	
	for idx, (name, data) in enumerate(filelist):
		try:
			# Присваиваем уникальное имя: cover-0001.jpg
			ext = os.path.splitext(name)[1] or ".jpg"
			new_name = f"cover-{idx+1:04d}{ext}"
			b64 = base64.b64encode(data).decode()
			b64list.append({'name': new_name, 'data': b64})
		except Exception as e:
			return logger.error(e)

	# Преобразуем данные в формат JSON
	files_json = json.dumps(b64list)

	return f"""
	(() => {{
		const files = {files_json};

		// Функция для преобразования base64 в Blob
		const b64toBlob = (b64, mime = 'image/jpeg') => {{
			const byteChars = atob(b64);  // декодируем base64
			const byteArray = new Uint8Array([...byteChars].map(c => c.charCodeAt(0)));  // конвертируем в массив байтов
			return new Blob([byteArray], {{ type: mime }});  // возвращаем Blob
		}};
	
		(function waitForElement(selector, callback) {{
			const el = document.querySelector(selector);
			if (el) return callback(el);
			const observer = new MutationObserver(() => {{
				const found = document.querySelector(selector);
				if (found) {{
					observer.disconnect();
					callback(found);
				}}
			}});
			observer.observe(document.documentElement, {{ childList: true, subtree: true }});
		}})("#imagedropzone", el => {{
			const linkdropzone = Dropzone.instances.find(dz => dz.element === el);
			if (!linkdropzone) {{
				console.error("Dropzone не найдена на элементе #imagedropzone");
				return;
			}}
			files.forEach(f => {{
				try {{
					const file = new File([b64toBlob(f.data)], f.name, {{ type: 'image/jpeg' }});
					setTimeout(() => linkdropzone.addFile(file), 100);
					console.log("Добавлен файл: " + f.name);
				}} catch (e) {{
					console.error("Ошибка при добавлении файла:", f.name, e.message);
				}}
			}});
			let link = document.querySelector('a.btn.btn-primary.btn-lg[href="/upload"]');
			setTimeout(() => link.click(), 3000);
		}});
	}})();
	"""

def extract_links():
	return """
	(() => {{
		const listItems = document.querySelectorAll('li');
		for (const li of listItems) {{
			const span = li.querySelector('span');
			if (span) {{
				if (span.textContent.includes('Все прямые ссылки:')) {{
					const textarea = li.querySelector('textarea');
					if (textarea) {{
						const links = textarea.value
							.split('\\n')
							.map(line => line.trim())
							.filter(line => line.length > 0);
						console.log('Найдено ссылок:', links.length);
						return links;
					}}
				}} else if (span.textContent.includes('Ссылка на картику:')) {{
					const input = li.querySelector('input[type="text"]');
					if (input && input.value.trim().length > 0) {{
						console.log('Найдена отдельная ссылка:', input.value.trim());
						return [input.value.trim()];
					}}
				}}
			}}
		}}
		return [];
	}})()
	"""

async def webview_main():
	await asyncio.sleep(0.1)
	coverset = await prepare_covers() #подготовка базы изображений заданного размера
	coversdone = 0
	cover_links = []
	
	def chunkset(lst, size):
		for i in range(0, len(lst), size):
			yield lst[i:i + size]

	for chunk in chunkset(coverset, 10):
		# Отправляем в Dropzone
		logger.debug("Закидываем ссылки в дропзону хостера и сабмитим.")
		current_url = config.webview_window.evaluate_js("window.location.href")
		config.webview_window.evaluate_js(dropzone_injection(chunk))
		wait_for_navigation(current_url, 30)

		# Забираем ссылки
		logger.debug("Собираем ссылки на изображения.")
		current_url = config.webview_window.evaluate_js("window.location.href")
		links_chunk = config.webview_window.evaluate_js(extract_links())
		
		# Добавляем в общий список
		if links_chunk and isinstance(links_chunk, list):
			cover_links.extend(links_chunk)
			logger.debug("Кладём ссылки на изображения в список.")
		else:
			return logger.error("Не удалось получить ссылки.")
		
		# Возвращаемся на домашнюю
		logger.debug("Возвращаемся на домашнюю страницу хостера.")
		config.webview_window.load_url(config.webview_homeurl)
		wait_for_navigation(current_url, 10)
		
		coversdone += len(chunk)
		config.progress = round(coversdone/len(coverset)*100)

	# Заменяем JPG-ссылки в структуре
	await replace_cover_links(cover_links)
	logger.debug("Заменяем ссылки на обложки в основной структуре.")

	output = f"Uploaded {len(cover_links)} covers"
	return output
