import os, re, time, math, asyncio, requests
from mutagen.flac import FLAC
from mutagen.mp3 import MP3
from PIL import Image, ImageCms
from io import StringIO, BytesIO
from concurrent.futures import ThreadPoolExecutor
from requests.cookies import create_cookie
from urllib.parse import unquote, urlparse
from collections import defaultdict
from itertools import chain
from copy import deepcopy
#local modules
import config
from config import structure, logger, get_param, set_param, do_history, pgupd, pgerr, dectx, ztx, fnum, ftime, fsmpr, flink, avrg, nxval, chnrm, sterm, nsort, injds, extvl, extnd, sorts, ifhs, usm, fix
from resample import ntresize, monochrome, alphamean

###UNIVERSAL FUNCTIONS###
def smart_request(s, m, u, **kwargs):
	rqout = config.request_timeout
	rqret = config.request_retries
	timer = lambda: time.time() + rqout
	cg = 5 # init connect timeout
	rg = 10 # init read timeout
	for _ in range(rqret):
		t = timer()
		try:
			if kwargs.get("timeout"):
				return s.request(m, u, **kwargs)
			return s.request(m, u, timeout=(cg, rg), **kwargs)
		except requests.exceptions.ConnectTimeout as e:
			logger.info(f'SR: Connection timeout for {u}: {e}')
			if time.time() < t:
				cg = min(cg + 5, rqout)
				continue
			raise Exception("Connection timeout")
		except requests.exceptions.ReadTimeout as e:
			logger.info(f'SR: Read timeout for {u}: {e}')
			if time.time() < t:
				rg = min(rg + 5, rqout)
				continue
			raise Exception("Read timeout")
		except (ConnectionResetError, ConnectionAbortedError) as e:
			logger.info(f'SR: Connection refused for {u}: {e}')
			if time.time() < t:
				time.sleep(3)
				continue
			raise Exception("Connection refused")
		except Exception as e:
			logger.info(f'SR: Exception for {u}: {e}')
			if time.time() < t:
				continue
			raise Exception("Other error")
	else:
		raise Exception("Max retries")

###COLLECT FOLDER STRUCTURE###
async def collect_structure(path):
	cdpat = config.cd_pattern
	audext = config.audio_ext
	imgext = config.image_ext
	txtext = config.texts_ext
	spcdir = config.specs_dir
	artdir = config.artwk_dir
	covnam = config.cover_name
	prfnam = config.pfile_name
	dumcov = config.dummy_cover
	count = defaultdict(int)
	fcount = defaultdict(int)
	ncvrels = []

	def iscdf(name: str) -> bool:
		cd_subfolder_pattern = re.compile(cdpat, re.I)
		return cd_subfolder_pattern.match(name.strip())

	def isimg(dname: str, fname: str, kws: tuple) -> bool:
		dt = sterm(dname)
		ft = sterm(fname)
		if not (dt, ft):
			return False
		tm = len(dt & ft)
		cm = len(set(kws) & ft)
		return tm + cm > 0

	async def collect_files(path):
		nonlocal count
		collected = {}
		try:
			for root, _, files in os.walk(path):
				count["tfiles"] += len(files)
				for file in files:
					fpath = os.path.join(root, file)
					parent = os.path.basename(os.path.dirname(fpath)).lower()
					gparent = os.path.basename(os.path.dirname(os.path.dirname(fpath))).lower()
					parent = gparent if iscdf(parent) else parent
					ext = os.path.splitext(file)[1].lower()
					if ext in audext:
						collected.setdefault("audio", []).append(fpath)
					elif ext in imgext:
						filename = os.path.splitext(os.path.basename(fpath))[0].lower()
						if parent in spcdir:
							collected.setdefault("specs", []).append(fpath)
						elif parent in artdir:
							collected.setdefault("artwk", []).append(fpath)
						elif isimg(parent, filename, covnam):
							collected.setdefault("cover", []).append(fpath)
						elif isimg(parent, filename, prfnam):
							collected.setdefault("pfile", []).append(fpath)
						else:
							collected.setdefault("image", []).append(fpath)
					elif ext in txtext:
						collected.setdefault("texts", []).append(fpath)
					else:
						collected.setdefault("other", []).append(fpath)
					count["fdone"] += 1
					pgupd(count["fdone"], count["tfiles"])
			for v in collected.values():
				v.sort(key=nsort)
			return collected
		except Exception as e:
			pgerr()
			raise LookupError("Error arranging files in structure.") from e

	async def scan(path):
		nonlocal count, fcount
		try:
			entries = os.listdir(path)
			root = os.path.basename(path)
			dirs = [d for d in entries if os.path.isdir(os.path.join(path, d))]
			files = [f for f in entries if os.path.isfile(os.path.join(path, f))]
			has_audio = any(f.lower().endswith(ext) for f in files for ext in audext)
			has_cds = any(iscdf(d) for d in dirs)

			if has_audio or has_cds:
				collected = await collect_files(path)
				count["relss"] += 1
				fcount["cover"] += len(collected.get("cover", []))
				fcount["audio"] += len(collected.get("audio", []))
				fcount["texts"] += len(collected.get("texts", []))
				fcount["specs"] += len(collected.get("specs", []))
				fcount["artwk"] += len(collected.get("artwk", []))
				fcount["image"] += len(collected.get("image", []))
				fcount["other"] += len(collected.get("other", []))

				if not collected.get("cover"):
					collected.setdefault("cover", []).append(dumcov)
					ncvrels.append(root)
				for old, new in [("cover", "covers"), ("artwk", "artwork")]:
					if collected.get(old):
						collected[new] = collected.pop(old)
				return collected

			elif files:
				collected = await collect_files(path)
				fcount["pfile"] += len(collected.get("pfile", []))
				fcount["cover"] += len(collected.get("cover", []))
				fcount["texts"] += len(collected.get("texts", []))
				fcount["specs"] += len(collected.get("specs", []))
				fcount["artwk"] += len(collected.get("artwk", []))
				fcount["image"] += len(collected.get("image", []))
				fcount["other"] += len(collected.get("other", []))

			substructure = {}
			for d in dirs:
				subpath = os.path.join(path, d)
				result = await scan(subpath)
				if result:
					substructure[d] = result
			return substructure
		except Exception as e:
			raise LookupError("Error during scanning directory.") from e

	try:
		entries = os.listdir(path)
		root = os.path.basename(path)
		dirs = [d for d in entries if os.path.isdir(os.path.join(path, d))]
		files = [f for f in entries if os.path.isfile(os.path.join(path, f))]
		has_audio = any(f.lower().endswith(ext) for f in files for ext in audext)
		has_cds = any(iscdf(d) for d in dirs)

		workstructure = {root: await scan(path) or {}}
		tempstructure = structure.copy()
		structure.clear()
		structure.update(sorts(injds(workstructure, tempstructure)))

		return (
			f'○ Releases: {count["relss"]}\n'
			f'{"="*20}\n'
			f'› Audio: {fcount["audio"]}\n'
			f'{"="*20}\n'
			f'Graphic files:\n'
			f'› Covers: {fcount["cover"]}\n'
			f'› Profile: {fcount["pfile"]}\n'
			f'› Artwork: {fcount["artwk"]}\n'
			f'› Spectrums: {fcount["specs"]}\n'
			f'› Misc: {fcount["image"]}\n'
			f'{"="*20}\n'
			f'› Texts: {fcount["texts"]}\n'
			f'› Other: {fcount["other"]}\n'
			f'{"="*20}\n'
			f'≡ Files parsed: {sum(fcount.values())}')+(
			f'\n{"="*20}\nReleases without covers: {", ".join(ncvrels)}' if ncvrels else f''
		)
	except Exception as e:
		pgerr()
		raise IndexError("Error collecting structure.") from e

async def collect_image_structure(paths):
	imgext = config.image_ext
	count = defaultdict(int)
	workstructure = {}
	images = []
	ts = time.strftime("%Y%m%d%H%M%S")
	try:
		for path in paths:
			if os.path.isfile(path):
				ext = os.path.splitext(os.path.basename(path))[1].lower()
				if ext in imgext:
					images.append(path)
					count["idone"] += 1
					count["timgs"] += 1
					pgupd(count["idone"], count["timgs"])
			elif os.path.isdir(path):
				for root, _, files in os.walk(path):
					for f in files:
						ext = os.path.splitext(f)[1].lower()
						if ext in imgext:
							path = os.path.join(root, f)
							images.append(path)
							count["idone"] += 1
							count["timgs"] += 1
							pgupd(count["idone"], count["timgs"])
		if not count.get("timgs"):
			raise StopIteration("Specified directories and files don’t contain compatible images.")

		for i, img_path in enumerate(sorted(set(images), key=nsort)):
			workstructure.setdefault(f'img_album_{ts}_{str(i).zfill(10)}', {}).update({
				"images": [img_path]
			})
		tempstructure = structure.copy()
		structure.clear()
		structure.update(sorts(injds(workstructure, tempstructure)))

		return f'Specified directories and files contain {count["timgs"]} compatible images.'
	except Exception as e:
		pgerr()
		raise LookupError("Error collecting image structure") from e



###IMAGE DOWNLOADING###
def get_image(sess: requests.Session, index: int, dlink: str, spath: str, ts: str, getapic: bool):
	dlmax = config.download_size
	dlret = config.download_retries
	
	def get_head(r, b=8192):
		try:
			data = r.raw.read(b)
			if isinstance(data, (bytes, bytearray)) and data:
				return data, "raw"
		except Exception:
			pass
		try:
			chunk = next(r.iter_content(chunk_size=b), b"")
			if isinstance(chunk, (bytes, bytearray)) and chunk:
				return chunk, "iter"
		except Exception:
			pass
		try:
			clen = r.headers.get("Content-Length", 0)
			if int(clen) and int(clen) // 1024**2 < dlmax:
				cont = r.content
			if isinstance(cont, (bytes, bytearray)) and cont:
				return cont, "full"
		except Exception:
			pass
	
	def get_body(r, m, b=8192):
		if m == "raw":
			while True:
				ch = r.raw.read(b)
				if not ch:
					return
				yield ch
		elif m == "iter":
			for ch in r.iter_content(chunk_size=b):
				if not ch:
					return
				yield ch
	
	def cdupf(cd, up):
		m = re.search(r'filename\*?=([^;]+)', cd, re.I)
		if m:
			part = m.group(1).strip().strip('"\'')
			if part.lower().startswith("utf-8''"):
				return chnrm(unquote(part[7:]))
			return chnrm(part)
		fn = os.path.basename(up)
		fn = re.split(r'[?#&]', fn)[0]
		return chnrm(fn) if fn else "empty"
	
	try:
		h = smart_request(sess, "HEAD", dlink, allow_redirects=True)
		rlink = h.url
		if not getapic and "getapic.me" in rlink:
			return index, rlink
		clen = h.headers.get("Content-Length", 0)
		ctype = h.headers.get("Content-Type", "")
		cdisp = h.headers.get("Content-Disposition", "")
		if clen and int(clen) // 1024**2 > dlmax:
			return index, f'Downloader: file size over configured limit {dlmax} MB'
	except Exception as e:
		return index, f'Downloader [HEAD]: {e}'
		
	try:
		r = smart_request(sess, "GET", dlink, stream=True)
		hc, mode = get_head(r)
		if not hc:
			return index, "Downloader: bad header"
		if ctype.startswith("image/"):
			ext = ctype.split('/')[1]
		elif not (ext := ifhs(hc[:64])):
			return index, "Downloader: not image file"
		upath = urlparse(rlink).path
		oname = cdupf(cdisp, upath)
		filename = f'img_{ts}_{str(index).zfill(16)}_{oname[:50]}.{ext}'
		file = os.path.join(spath, filename)
		os.makedirs(os.path.dirname(file), exist_ok=True)
		try:
			with open(file, "xb") as f:
				f.write(hc)
				dq = len(hc)
				for _ in range(dlret):
					try:
						if r.raw.closed or r.raw._connection is None:
							h = {"Range": f"bytes={dq}-"}
							r = smart_request(sess, "GET", dlink, stream=True, headers=h)
							if r.status_code != 206:
								sk = 0
								for sb in get_body(r, mode):
									if sk + len(sb) < dq:
										sk += len(sb)
										continue
									break
						for bc in get_body(r, mode):
							dq += len(bc)
							if dq // 1024**2 > dlmax:
								return index, f'Downloader: file size over configured limit {dlmax} MB'
							f.write(bc)
						return index, file
					except Exception as e:
						logger.info(f"Downloader: body gathering error for {dlink}: {e}")
				else:
					return index, "Downloader [FILE]: Max retries"
		except Exception as e:
			logger.warning(f"Downloader: file write error for {dlink}: {e}")
			return index, "Downloader [FILE]: Write error"
	except Exception as e:
		return index, f'Downloader [BODY]: {e}'

async def get_images_parallel(ex, *args):
	return await asyncio.get_event_loop().run_in_executor(ex, get_image, *args)

async def downloader(spath, dlinks: list, getapic = False):
	try:
		workstructure = {}
		ex = ThreadPoolExecutor(max_workers=config.executor_workers)
		sess = requests.Session()
		sess.headers.update({
			"User-Agent": "Mozilla/5.0",
			"Accept": "image/avif,image/webp,image/apng,*/*;q=0.8",
			"Sec-Fetch-Dest": "image",
			"Sec-Fetch-Mode": "no-cors",
			"Sec-Fetch-Site": "cross-site"
		})
		ts = time.strftime("%Y%m%d%H%M%S")
		jobs = [get_images_parallel(ex, sess, i, dl, spath, ts, getapic) for i, dl in enumerate(dlinks)]
		ulinks = [None] * len(dlinks)
		for s, j in enumerate(asyncio.as_completed(jobs)):
			i, ul = await j
			if os.path.isfile(ul) or ul.startswith("http"):
				ulinks[i] = ul
			else:
				ulinks[i] = f'{dlinks[i]} [{ul}]'
			pgupd(s+1, len(dlinks))
		workstructure.setdefault(f'img_album_{ts}', {}).update({
			"images": ulinks
		})
		tempstructure = structure.copy()
		structure.clear()
		structure.update(sorts(injds(workstructure, tempstructure)))
		return f'Finished downloading {len(dlinks)} images.'
	except Exception as e:
		raise ValueError("Downloader") from e



###IMAGE UPLOADING###
async def pick_images(section):
	remimg = config.remote_img
	imgext = extvl(structure, section)
	local = [img for img in imgext if not any(img.startswith(rem) for rem in remimg)]
	db = []
	for loc in local:
		try:
			with open(loc, "rb") as f:
				raw = BytesIO(f.read())
		except Exception as e:
			raise ValueError(f'Ошибка чтения файла {loc}.') from e
		db.append((loc, raw))
	return db

async def prepare_images(db, target_size=500, target_format=None, quality=85, compression=6, pf="off"):
	try:
		rsmodes = config.resize_modes
		inflls = config.infmt_lossless
		infcom = config.infmt_compatible
		result = []
		count = defaultdict(int)
		count["timgs"] = len(db)
		for index, (path, raw) in enumerate(db):
			flags = defaultdict(bool)
			img = Image.open(raw)

			try:
				img.seek(0)
			except EOFError:
				pass

			in_format = img.format
			ws, hs = img.size
			for rm, f in rsmodes.items():
				if rm in target_size:
					ssize = f(*img.size)
					tsize = float(target_size.strip(rm))
					break
			else:
				tsize, ssize = 0, 0
			if tsize < ssize:
				flags["resize"] = True

			if target_format == "auto":
				if in_format in inflls:
					out_ext = ".png"
					out_format = "PNG"
					out_mime = "image/png"
				elif in_format in infcom:
					out_ext = f'.{in_format.lower()}'
					out_format = in_format
					out_mime = f'image/{in_format.lower()}'
				else:
					out_ext = ".jpeg"
					out_format = "JPEG"
					out_mime = "image/jpeg"
			elif target_format in {"png", "gif", "bmp"}:
				out_ext = f'.{target_format}'
				out_format = target_format.upper()
				out_mime = f'image/{target_format}'
			else:
				out_ext = ".jpeg"
				out_format = "JPEG"
				out_mime = "image/jpeg"
			if in_format != out_format:
				flags["format"] = True

			src_mode = img.mode
			lmodes = {"L", "LA"}
			pmodes = {"P", "PA"}
			amodes = {"RGBA", "LA", "PA"}
			icc = img.info.get("icc_profile")
			hastp = getattr(img, "has_transparency_data", False)
			isani = getattr(img, "is_animated", False)

			if isani:
				flags["transfer"] = True
			elif "16" in src_mode:
				img = img.point(lambda i: i * (1/256)).convert("L")
				dst_mode = "L"
			elif src_mode in {"I", "F"}:
				min_v, max_v = img.getextrema()
				dyn = 255 / (max_v - min_v) if max_v != min_v else 1
				img = img.point(lambda i, mn=min_v, k=dyn: (i - mn) * k).convert("L")
				dst_mode = "L"
			elif out_format not in {"JPEG", "BMP"}:
				if src_mode in chain(lmodes, pmodes):
					dst_mode = src_mode
				elif hastp:
					dst_mode = "RGBA"
				else:
					dst_mode = "RGB"
			else:
				dst_mode = "RGB"

			if dst_mode != src_mode:
				flags["mode"] = True
			
			if not flags.get("transfer") and icc:
				try:
					src_prof = ImageCms.ImageCmsProfile(BytesIO(icc))
					dst_prof = ImageCms.createProfile("sRGB")
					icc_mode = src_prof.tobytes()[16:20].decode("ascii", errors="replace")
					
					if src_mode in lmodes:
						scom_mode = "L"
					elif src_mode == "CMYK":
						scom_mode = "CMYK"
					else:
						scom_mode = "RGB"

					if icc_mode == "GRAY":
						icom_mode = "L"
					elif icc_mode == "CMYK":
						icom_mode = "CMYK"
					else:
						icom_mode = "RGB"

					achan = None
					if src_mode in amodes:
						achan = img.getchannel("A")
					
					if src_mode != scom_mode:
						img = img.convert(scom_mode)
						
					if scom_mode == icom_mode:
						trn_prof = ImageCms.buildTransform(src_prof, dst_prof, icom_mode, "RGB")
						imgicc = ImageCms.applyTransform(img, trn_prof)
						if achan:
							imgicc.putalpha(achan)
						img = imgicc
						flags["icc"] = True
						usm(f'Info: ICC-profile applied for {path}.')
					else:
						usm(f'Attention: ICC-profile color mode ({icc_mode}) for {path} is incompatible with the image color mode ({src_mode}) and has been discarded.')
				except Exception:
					usm(f'Warning: ICC-profile for {path} is corrupted and has been discarded.')

			if not flags.get("transfer"):
				img = img.convert("RGBA") if img.mode != "RGBA" else img

				if hastp and alphamean(img):
					flags["solid"] = True
					if dst_mode in amodes:
						dst_mode = dst_mode[:-1]
					else:
						dst_mode = "RGB"
					usm(f'Info: {path} alpha-channel has been discarded as useless.')

				if dst_mode not in lmodes:
					mono, img = monochrome(img)
					if mono:
						flags["mono"] = True
						if dst_mode in amodes and out_format not in {"JPEG", "BMP"}:
							dst_mode = "LA"
						else:
							dst_mode = "L"
						usm(f'Info: {path} detected as monochrome and converted to {dst_mode}-mode.')

				if flags.get("resize"):
					scale = tsize / ssize
					ndim = (round(ws * scale), round(hs * scale))
					img = ntresize(img, ndim, pf)
			
			if not any(flags.values()):
				flags["transfer"] = True
				usm(f'Info: {path} transferred for uploading without changes.')

			buffer = BytesIO()
			img = img.convert(dst_mode) if dst_mode != img.mode else img
			if flags.get("transfer"):
				buffer = raw
			elif out_format != "JPEG":
				if out_format == "PNG":
					if dst_mode in pmodes:
						img.save(buffer, format="GIF")
						img = Image.open(BytesIO(buffer.getvalue()))
						buffer.seek(0)
						buffer.truncate(0)
					img.save(buffer, format=out_format, compress_level=compression)
				else:
					img.save(buffer, format=out_format)
			else:
				img.save(buffer, format=out_format, quality=quality)
			data = buffer.getvalue()
			name = f'img_{str(index).zfill(16)}_{len(data)}{out_ext}'
			result.append((name, data, out_mime))
			count["idone"] += 1
			pgupd(count["idone"], count["timgs"])
		return result
	except Exception as e:
		raise ValueError(f'Ошибка обработки {path}.') from e

async def replace_images(links, section):
	try:
		remimg = config.remote_img
		clocal = 0
		remote = []
		link = iter(links)
		for img in extvl(structure, section):
			if any(img.startswith(rem) for rem in remimg):
				remote.append(img)
			else:
				clocal += 1
				remote.append(next(link))
		if clocal != len(links):
			raise IndexError(f'Количество локальных изображений: ({clocal})\nне совпадает с количеством залитых: ({len(links)})')
		nodes = extnd(structure, section)
		link = iter(remote)
		for node in nodes:
			for i in range(len(node.get(section))):
				node[section][i] = next(link)
		logger.debug("Ссылки на обложки в структуре заменены на залитые на хостинг.")
	except Exception as e:
		raise IndexError("Ошибка замены обложек в структуре.") from e

async def uploader(section, tsize, tformat, q, comp, pf, psize, fs):
	count = defaultdict(int)
	files = {}
	upque = []
	links = []
	hmurl = "https://getapic.me/"
	lgurl = "https://getapic.me/login/"
	auurl = "https://getapic.me/login/auth"
	upurl = "https://getapic.me/upload"
	upret = config.upload_retries
	upslp = config.upload_cooldown
	upout = config.upload_timeout
	upjbs = config.upload_jobs

	def chunkset(lst, size):
		for i in range(0, len(lst), size):
			yield lst[i:i + size]

	def is_auth(html):
		return '<a href="/login/"' not in html

	#PICK LOCAL IMAGES
	try:
		db = await pick_images(section)
	except Exception as e:
		raise ValueError("Uploader: Pick image error.") from e
	
	#IMAGE RESAMPLING
	try:
		imgset = await prepare_images(db, tsize, tformat, q, comp, pf)
		count["timgs"] = len(imgset)
		logger.debug("Формируем список изображений.")
	except Exception as e:
		raise ValueError("Uploader: Image resampler error.") from e
	
	#IMAGE HISTORY CHECK
	try:
		for name, data, mime in imgset:
			if urls := do_history(data, mime):
				links.append(flink(*urls, fs))
				count["idone"] += 1
			else:
				links.append(None)
				upque.append((name, data, mime))
		
		pgupd(count["idone"], count["timgs"])
		gaps = iter(i for i, x in enumerate(links) if not x)
	except Exception as e:
		raise ValueError("Uploader: History request error.") from e
	
	#USERDATA & AUTH
	try:
		getapic_lg = get_param("user", "getapic_lg")
		getapic_pw = get_param("user", "getapic_pw")
		getapic_fp = get_param("user", "getapic_fp")
		proxies = {
			"http": get_param("session", "http_proxy"),
			"https": get_param("session", "https_proxy")
		}
		
		sess = requests.Session()
		sess.proxies.update(proxies)
		if getapic_fp:
			cookie = create_cookie(
				name="getapime",
				value=getapic_fp,
				domain="getapic.me",
				path="/"
			)
			sess.cookies.set_cookie(cookie)

		try:
			au = smart_request(sess, "GET", hmurl).text
		except Exception as e:
			raise ValueError(f'Uploader: Got malformed auth data. {e}')
			
		if is_auth(au):
			pass
		elif getapic_lg and getapic_pw:
			h = {
				"Content-Type": "application/x-www-form-urlencoded",
				"Referer": lgurl,
				"User-Agent": "Mozilla/5.0",
				"X-Requested-With": "XMLHttpRequest"
			}
			pl = {
				"email": getapic_lg,
				"password": getapic_pw
			}
			try:
				smart_request(sess, "POST", auurl, headers=h, data=pl)
			except Exception as e:
				raise ValueError(f'Uploader: Login error. {e}')
			try:
				au = smart_request(sess, "GET", hmurl).text
			except Exception as e:
				raise ValueError(f'Uploader: Got malformed auth data after login. {e}')
			
			if is_auth(au):
				set_param("user", "getapic_fp", sess.cookies.get("getapime"))
				cookie = create_cookie(
					name="getapime",
					value=sess.cookies.get("getapime"),
					domain="getapic.me",
					path="/"
				)
			else:
				raise ValueError("Uploader: Fingerprint error.")
		else:
			raise ValueError("Uploader: Getapic auth credentials absent.")

		#JOB ASSEMBLY CYCLE
		for chunk in chunkset(upque, upjbs):
			for name, data, mime in chunk:
				files[name] = (name, BytesIO(data), mime)

			#UPLOAD-EXTRACT CYCLE
			for _ in range(upret):
				#INIT SESSION
				try:
					h = {
						"Referer": hmurl,
						"User-Agent": "Mozilla/5.0",
						"X-Requested-With": "XMLHttpRequest"
					}
					r = smart_request(sess, "GET", hmurl, headers=h)
					data = r.json().get("result", {}).get("data", {})
					seid = data.get("session")
					suid = data.get("suid")
					pl = {
						"getpreviewsize": psize,
						"getpreviewalt": "S",
						"useraltimage": "",
						"getreduceimage": 1,
						"needreduce": 0,
						"upload_quality": "100",
						"upload_angle": 0,
						"upload_resizeside": "",
						"gettypeofdownload": "",
						"session": seid,
						"suid": suid
					}
				except Exception as e:
					logger.warning(f'Uploader: Got malformed session data. {e}')
					time.sleep(upslp)
					continue

				#UPLOADING FILES
				try:
					r = smart_request(sess, "POST", upurl, headers=h, data=pl, files=files, timeout=upout)
					courl = r.json().get("result", {}).get("data", {}).get("url")
					courl = re.sub(r'^http://(www\.)?', "https://", courl)
				except Exception as e:
					logger.warning(f'Uploader: Upload job failed. {e}')
					time.sleep(upslp)
					continue

				#REQUESTING LINKS PAGE
				try:
					col = smart_request(sess, "GET", courl).text
				except Exception as e:
					logger.warning(f'Uploader: Got malformed collection page. {e}')
					time.sleep(upslp)
					continue
				
				break
			else:
				raise ValueError("Uploader: Upload cycle max retries.")
				
			#EXTRACTING LINKS
			try:
				if len(files) > 1:
					fields = re.findall(r'<textarea[^>]*class="form-control"[^>]*>(.*?)</textarea>', col, re.S)
					dirlinks = [dl for dl in fields[0].split("\n") if dl.strip()]
					prvlinks = re.findall(r'\[img\](.+?)\[/img\]', fields[2].lower())
					for dlink, plink, (_, data, mime) in zip(dirlinks, prvlinks, chunk):
						links[next(gaps)] = flink(dlink, plink, fs)
						do_history(data, mime, dlink, plink)
				else:
					fields = re.findall(r'<input[^>]+value="([^"]+)"[^>]*class="form-control"', col)
					dirlinks = (fields[0],)
					prvlinks = (m := re.search(r'\[img\](.+?)\[/img\]', fields[3].lower())) and m.groups()
					for dlink, plink, (_, data, mime) in zip(dirlinks, prvlinks, chunk):
						links[next(gaps)] = flink(dlink, plink, fs)
						do_history(data, mime, dlink, plink)
				files.clear()
				count["idone"] += len(chunk)
				pgupd(count["idone"], count["timgs"])
			except Exception as e:
				raise ValueError("Uploader: Got error extracting links.") from e
		else:
			pgupd(count["idone"], count["timgs"])
		
		try:
			await replace_images(links, section)
		except Exception as e:
			raise ValueError("Uploader: Image replace error.") from e

		return f'Finished uploading {len(links)} {section}.'
	except Exception as e:
		pgerr()
		raise Exception("Uploader error.") from e



###METADATA COLLECTION###
def gtag(metadata, *tags, default="", gr=0, curtag=""):
	try:
		intags = config.int_tags
	
		def slc(v, g):
			if match := re.search(r'(.+?)\s+#\s+(.+)', v):
				return match.group(g)
			return v
	
		for tag in tags:
			value = metadata(tag)
			curtag = tag
			if value:
				break
		else:
			return 0 if curtag in intags else default
		if isinstance(value, list) and len(value) > 1:
			if curtag in {"label", "publisher", "TXXX:LABEL", "TPUB"}:
				jsvalue = ", ".join(slc(val, gr).strip() for val in value if val.strip())
				return jsvalue if jsvalue else default
			jvalue = ", ".join(str(val).strip() for val in value if val.strip())
			return jvalue if jvalue else default
		elif isinstance(value, list):
			value = str(value[0])
		if curtag in intags:
			match = re.search(r'\b\d{4}\b', value)
			if match:
				year = int(match.group(0))
				if 1000 <= year <= 2999:
					return year
			elif value.isdigit():
				return int(value)
			elif value.replace('/', '').isdigit():
				return int(value.split('/')[gr-1])
			return 0
		if curtag in {"label", "publisher", "TXXX:LABEL", "TPUB"}:
			svalue = slc(value, gr).strip()
			return svalue if svalue else default
		return value if value else default
	except Exception as e:
		raise Exception("Get file tag error") from e

def cuetag(pattern, cue, mode=None, df=""):
	try:
		if mode == "m":
			m = re.search(pattern, cue, re.M)
		else:
			m = re.search(pattern, cue)
		if m:
			m = m.group(1).strip('"').strip()
			mm = re.search(r'\b\d{4}\b', m)
			if mm and "DATE" in pattern:
				year = int(mm.group(0))
				if 1000 <= year <= 2999:
					return year
			return m
		return df
	except Exception as e:
		raise Exception("Get cue tag error") from e

def ftool(f, *ss):
	try:
		if f == "FLAC":
			for s in ss:
				if s.strip() and "libflac" in s.lower():
					m = re.search(r'libflac\s*(\d+.\d+.\d+)', s.lower())
					return f'libFLAC {m.group(1)}'
				elif s.strip() and "flake" in s.lower():
					m = re.search(r'flake\s*(\d+.\d+.\d+)', s.lower())
					return f'FLAKE {m.group(1)}'
				elif s.strip() and "flaccl" in s.lower():
					m = re.search(r'flaccl\s*(\d+.\d+.\d+)', s.lower())
					return f'FLACCL {m.group(1)}'
				elif s.strip() and "lavf" in s.lower():
					m = re.search(r'lavf\s*(\d+.\d+.\d+)', s.lower())
					return f'Lavf {m.group(1)}'
			else:
				return "FLAC"
		elif f == "MP3":
			for s in ss:
				if s.strip() and "lame" in s.lower():
					m = re.search(r'lame\s*(\d+.\d+)', s.lower())
					return f'LAME {m.group(1)}'
				elif s.strip():
					return s.strip()
			else:
				return "FHG"
	except Exception as e:
		raise Exception("Format tool error") from e

def flac_vendor(path):
	try:
		with open(path, "rb") as f:
			if f.read(4) != b"fLaC":
				return ""
			while True:
				header = f.read(4)
				if len(header) < 4:
					return ""
				is_last = (header[0] & 0x80) != 0
				block_type = header[0] & 0x7F
				length = int.from_bytes(header[1:4], "big")
				if block_type == 4:  # VORBIS_COMMENT
					data = f.read(length)
					offset = 0
					vendor_len = int.from_bytes(data[0:4], "little")
					offset += 4
					vendor = data[offset:offset+vendor_len].decode("utf-8", "ignore")
					return vendor
				else:
					f.seek(length, 1)
				if is_last:
					break
		return ""
	except Exception as e:
		raise Exception("FLAC vendor extractor error") from e

def profile_mp3(b, m, s, p = None):

	def gv(b):
		if 240 <= b < 320: return 0
		if 220 <= b < 240: return 1
		if 180 <= b < 220: return 2
		if 170 <= b < 180: return 3
		if 150 <= b < 170: return 4
		if 130 <= b < 150: return 5
		if 115 <= b < 130: return 6
		if 100 <= b < 115: return 7
		if 85  <= b < 100: return 8
		if 0   <= b < 85:  return 9

	m = str(m).split(".")[1] # BitrateMode-type
	if not m or m == "Unknown":
		if (b // 1000) % 8 == 0:
			m = "CBR"
		else:
			m = "VBR"
	if m == "VBR":
		if s and "-V" in s:
			v = s.split("-V")[-1][1:]
			p = f'{m} V{v}'
		if not p:
			p = f'{m} V{gv(b // 1000)}'
	return p if p else f'{m} {b // 1000}'

def select_processor(file):
	try:
		ext = os.path.splitext(file)[1].lower()
		if ext == ".flac":
			return process_flac
		elif ext == ".mp3":
			return process_mp3
		else:
			raise ValueError(f'Unsupported format: {ext}')
	except Exception as e:
		raise Exception("Select processor error") from e

async def process_file_async(subfunction, file):
	try:
		ew = config.executor_workers
		return await asyncio.get_event_loop().run_in_executor(ThreadPoolExecutor(max_workers=ew), subfunction, file)
	except Exception as e:
		raise Exception from e

def process_flac(file):
	try:
		modes = config.flac_modes
		metadata = lambda t: FLAC(file).get(t)
		infodata = FLAC(file).info
		encoder = flac_vendor(file)
		return {
			"title": nxval(gtag(metadata, "title"), "Unknown Title"),
			"artist": nxval(gtag(metadata, "artist"), "Unknown Artist"),
			"album": nxval(gtag(metadata, "album"), "Unknown Album"),
			"albumartist": nxval(gtag(metadata, "albumartist", "album artist", "artist"), "Unknown Artist"),
			"genre": nxval(gtag(metadata, "genre"), "Unknown Genre"),
			"composer": gtag(metadata, "composer"),
			"performer": gtag(metadata, "performer"),
			"comment": gtag(metadata, "comment"),
			"label": gtag(metadata, "label", "publisher", gr=1),
			"catalognumber": gtag(metadata, "catalognumber", "catalog", "labelno", "label", gr=2),
			"country": gtag(metadata, "country", "releasecountry", "discogs_country"),
			"matrix": gtag(metadata, "matrix"),
			"manufacturer": gtag(metadata, "manufacturer"),
			"format": gtag(metadata, "format", "discogs_format"),
			"source": gtag(metadata, "source"),
			"year": gtag(metadata, "date", "year"),
			"tracknumber": gtag(metadata, "tracknumber", gr=1),
			"totaltracks": gtag(metadata, "tracktotal", "totaltracks", gr=2),
			"discnumber": gtag(metadata, "discnumber", gr=1),
			"totaldiscs": gtag(metadata, "disctotal", "totaldiscs", gr=2),
			"tracktime": round(infodata.length*1000),
			"samplerate": infodata.sample_rate,
			"bitdepth": infodata.bits_per_sample,
			"bitrate": infodata.bitrate,
			"channels": infodata.channels,
			"mode": modes.get(infodata.channels, f'{infodata.channels}-channel'),
			"codec": "FLAC",
			"codecext": "*.flac",
			"tool": ftool("FLAC", encoder),
			"quality": "lossless",
			"profile": gtag(metadata, "encoder_settings")
		}
	except Exception as e:
		raise LookupError(f'Error reading tags from {file}.') from e

def process_mp3(file):
	try:
		modes = config.mp3_modes
		metadata = lambda t: MP3(file).tags.get(t).text if MP3(file).tags.get(t) else ""
		commdata = lambda t: [tx for com in MP3(file).tags.getall(t) for tx in com.text]
		infodata = MP3(file).info
		return {
			"title": nxval(gtag(metadata, "TIT2"), "Unknown Title"),
			"artist": nxval(gtag(metadata, "TPE1"), "Unknown Artist"),
			"album": nxval(gtag(metadata, "TALB"), "Unknown Album"),
			"albumartist": nxval(gtag(metadata, "TPE2", "TPE1"), "Unknown Artist"),
			"genre": nxval(gtag(metadata, "TCON"), "Unknown Genre"),
			"composer": gtag(metadata, "TCOM"),
			"performer": gtag(metadata, "TXXX:PERFORMER", "TPE3", "TPE4"),
			"comment": gtag(commdata, "COMM"),
			"label": gtag(metadata, "TXXX:LABEL", "TPUB", gr=1),
			"catalognumber": gtag(metadata, "TXXX:CATALOGNUMBER", "TXXX:CATALOG", "TXXX:LABELNO", "TXXX:LABEL", gr=2),
			"country": gtag(metadata, "TXXX:COUNTRY", "TXXX:RELEASECOUNTRY", "TXXX:DISCOGS_COUNTRY"),
			"matrix": gtag(metadata, "TXXX:MATRIX"),
			"manufacturer": gtag(metadata, "TXXX:MANUFACTURER"),
			"format": gtag(metadata, "TXXX:FORMAT", "TXXX:DISCOGS_FORMAT"),
			"source": gtag(metadata, "TXXX:SOURCE"),
			"year": gtag(metadata, "TDRC", "TYER", "TDAT"),
			"tracknumber": gtag(metadata, "TRCK", gr=1),
			"totaltracks": gtag(metadata, "TRCK", gr=2),
			"discnumber": gtag(metadata, "TPOS", gr=1),
			"totaldiscs": gtag(metadata, "TPOS", gr=2),
			"tracktime": round(infodata.length*1000),
			"samplerate": infodata.sample_rate,
			"bitdepth": 16,
			"bitrate": infodata.bitrate,
			"channels": infodata.channels,
			"mode": modes.get(infodata.mode, ""),
			"codec": "MP3",
			"codecext": "*.mp3",
			"tool": ftool("MP3", infodata.encoder_info, gtag(metadata, "TSSE"), gtag(metadata, "TENC")),
			"quality": "lossy",
			"profile": profile_mp3(infodata.bitrate, infodata.bitrate_mode, infodata.encoder_settings)
		}
	except Exception as e:
		raise LookupError(f'Error reading tags from {file}.') from e

def cuemetamap(cue: str, rwm: dict, tts: list, dn: int, dt: int):
	try:
		meta = []
		alm = cuetag(r'^TITLE\s+(.+)', cue, "m")
		aam = cuetag(r'^PERFORMER\s+(.+)', cue, "m")
		asm = cuetag(r'^SONGWRITER\s+(.+)', cue, "m")
		acm = cuetag(r'^REM COMPOSER\s+(.+)', cue, "m")
		cam = cuetag(r'^CATALOG\s+(.+)', cue, "m")
		gem = cuetag(r'^REM\s+GENRE\s+(.+)', cue, "m")
		yem = cuetag(r'^REM\s+DATE\s+(\d{4})', cue, "m")
		cmm = cuetag(r'^REM\s+COMMENT\s+(.+)', cue, "m")
		tbs = re.findall(r'(TRACK\s+\d+\s+AUDIO.*?)(?=TRACK\s+\d+\s+AUDIO|\Z)', cue, re.S)
		for ix, (tt, tb) in enumerate(zip(tts, tbs)):
			trm = cuetag(r'\s+TITLE\s+(.+)', tb)
			arm = cuetag(r'\s+PERFORMER\s+(.+)', tb)
			swm = cuetag(r'\s+SONGWRITER\s+(.+)', tb)
			com = cuetag(r'\s+REM COMPOSER\s+(.+)', tb)
			meta.append({
				"title": nxval(trm, "Unknown Title"),
				"artist": nxval(rwm.get("artist"), arm, rwm.get("albumartist"), aam, "Unknown Artist"),
				"album": nxval(rwm.get("album"), alm, "Unknown Album"),
				"albumartist": nxval(rwm.get("albumartist"), aam, rwm.get("artist"), arm, "Unknown Artist"),
				"genre": nxval(rwm.get("genre"), gem, "Unknown Genre"),
				"composer": nxval(rwm.get("composer"), swm, com, asm, acm),
				"performer": nxval(rwm.get("performer"), arm, aam),
				"comment": nxval(rwm.get("comment"), cmm),
				"label": rwm.get("label"),
				"catalognumber": nxval(rwm.get("catalognumber"), cam),
				"country": rwm.get("country"),
				"matrix": rwm.get("matrix"),
				"manufacturer": rwm.get("manufacturer"),
				"format": rwm.get("format"),
				"source": rwm.get("source"),
				"year": nxval(yem, rwm.get("year")),
				"tracknumber": ix + 1,
				"totaltracks": len(tbs),
				"discnumber": dn + 1 if dt > 1 else 0,
				"totaldiscs": dt if dt > 1 else 0,
				"tracktime": tt,
				"samplerate": rwm.get("samplerate"),
				"bitdepth": rwm.get("bitdepth"),
				"bitrate": rwm.get("bitrate"),
				"channels": rwm.get("channels"),
				"mode": rwm.get("mode"),
				"codec": rwm.get("codec"),
				"codecext": rwm.get("codecext"),
				"tool": rwm.get("tool"),
				"quality": rwm.get("quality"),
				"profile": rwm.get("profile"),
				"ripformat": "image+.cue"
			})
		return meta
	except Exception as e:
		raise LookupError("cue tags mapping error") from e

async def collect_meta_async(guimeta: dict, cue_control, num_control, prs_control):
	try:
		intags = config.int_tags
		rltags = config.release_tags
		eqtags = config.equiv_tags
		txspairs = config.txspairs
		count = defaultdict(int)
		albums = [a for a in extnd(structure, "audio", "info") if a.get("parsed") != 1 or not prs_control]
		count["aftotal"] = sum(1 for a in albums for af in a.get("audio", []))

		for album in albums:
			metadata = []
			tagsmeta = {}
			texts = {}
			matched_cues = {}
			ctags = set()
			mcues = []

			if album.get("docs"):
				del album["docs"]

			istgf = lambda i: os.path.basename(i) == "tags.txt"
			iscue = lambda i: i.lower().endswith(".cue")
			for f in album.get("texts", []):
				if istgf(f):
					texts.setdefault("tags", []).append(dectx(f))
				elif iscue(f):
					texts.setdefault("cues", []).append(dectx(f))
				else:
					texts.setdefault("txts", []).append(dectx(f))

			cues = texts.get("cues", [])
			filepaths = album.get("audio", []).copy()
			count["afdone"] += len(filepaths)

			# Дополнительный источник общеальбомных тегов — tags.txt
			try:
				for tf in texts.get("tags", []):
					for i, line in enumerate(map(lambda m: m.strip(), tf.splitlines())):
						if "###STOPREADING###" in line:
							break
						elif line.startswith("#") or not line:
							continue
						else:
							tgpair = re.search(r'(.+?):\s*(.*)', line)
							if not tgpair:
								raise ValueError(f'tags.txt error: Line {i+1} is malformed. Format should be [tag: value].')
							tg, val = tgpair.group(1).lower().strip(), tgpair.group(2).strip()
							if not (tg.isalnum() and tg.isascii()):
								raise ValueError(f'tags.txt error: Tag {tg} at line {i+1} is malformed. Only latin letters and numbers allowed.')
							if tg in intags:
								if val.isdigit():
									tagsmeta[tg] = int(val)
								else:
									tagsmeta[tg] = 0
								continue
							if eqtg := eqtags.get(tg):
								tagsmeta[eqtg] = val
								continue
							if tg not in rltags:
								ctags.add(tg)
							tagsmeta[tg] = val
			except Exception as e:
				raise Exception("tags.txt parsing error") from e

			# Определение и матчинг cue-файлов
			try:
				if cue_control:
					for i, cue in enumerate(cues):
						wavefiles = re.findall(r'FILE\s+(.+?)\s+WAVE', cue)
						trackblocks = re.findall(r'(TRACK\s+\d+\s+AUDIO.*?)(?=TRACK\s+\d+\s+AUDIO|\Z)', cue, re.S)
						if not (wavefiles or trackblocks):
							raise IndexError(f'Ошибка в индексной карте: нестандартный формат или повреждение карты.')
						if len(wavefiles) == 1:
							wave_base = os.path.splitext(os.path.basename(wavefiles[0].strip('"')))[0].lower()
							for fp in filepaths.copy():
								file_base = os.path.splitext(os.path.basename(fp))[0].lower()
								if wave_base.lower() == file_base.lower():
									matched_cues.setdefault(i, {})["cue"] = cue
									matched_cues.setdefault(i, {}).setdefault("paths", []).append(fp)
									filepaths.remove(fp)
									if len(trackblocks) == 1 and re.match(r'^\d{1,3}', file_base):
										matched_cues.setdefault(i, {})["type"] = "tracks"
									else:
										matched_cues.setdefault(i, {})["type"] = "image"
									break
							else:
								raise ValueError(f'Ошибка в индексной карте: несоответствие указанного имени \"{wave_base}\" ни одному аудиофайлу.')
						elif len(wavefiles) > 1:
							matched_waves = 0
							for wf in wavefiles:
								wave_base = os.path.splitext(os.path.basename(wf.strip('"')))[0].lower()
								for fp in filepaths.copy():
									file_base = os.path.splitext(os.path.basename(fp))[0].lower()
									if wave_base == file_base:
										matched_cues.setdefault(i, {}).setdefault("paths", []).append(fp)
										filepaths.remove(fp)
										matched_waves += 1
										break
								else:
									raise ValueError(f'Ошибка в индексной карте: несоответствие указанного имени \"{wave_base}\" ни одному аудиофайлу.')
							if len(wavefiles) == matched_waves:
								matched_cues.setdefault(i, {})["cue"] = cue
								matched_cues.setdefault(i, {})["type"] = "tracks"
							elif not matched_waves:
								raise IndexError(f'Ошибка в индексной карте: не найдено ни одного соответствия по индексной карте.')
							else:
								raise IndexError(f'Ошибка в индексной карте: ожидалось {len(wavefiles)} файлов, а найдено {matched_waves}.')
			except Exception as e:
				raise Exception("cue parsing error") from e

			try:
				for cx, md in matched_cues.items():
					# image+.cue
					if md.get("type") == "image":
						fp = md.get("paths")[0]
						cue = md.get("cue")
						mcues.append(cue)
						rwm = (r := await asyncio.gather(*[process_file_async(select_processor(fp), fp)])) and r[0]
						disctime = rwm.get("tracktime")
						indexes = re.findall(r'INDEX 01 (\d{2}):(\d{2}):(\d{2})', cue)
						xms = [(int(m) * 60 + int(s) + int(f) / 75) * 1000 for m, s, f in indexes]
						tracktimes = [round(xms[i + 1] - xms[i]) if i + 1 < len(xms)
							else round(disctime - xms[i]) for i in range(len(xms))]
						if any(t < 0 for t in tracktimes):
							wf = re.findall(r'FILE\s+(.+?)\s+WAVE', cue)
							wb = os.path.splitext(os.path.basename(wf[0].strip('"')))[0]
							raise IndexError(f'Matched cue has wrong total length or doesn’t belong to image {wb}.')
						metadata.extend(cuemetamap(cue, rwm, tracktimes, cx, len(matched_cues)))
					# tracks+.cue
					elif md.get("type") == "tracks":
						fps = md.get("paths")
						cue = md.get("cue")
						mcues.append(cue)
						gmeta = await asyncio.gather(*[process_file_async(select_processor(fp), fp) for fp in fps])
						for track in gmeta:
							track["ripformat"] = "tracks+.cue"
						metadata.extend(gmeta)
				else:
					# tracks
					if filepaths:
						fps = filepaths
						gmeta = await asyncio.gather(*[process_file_async(select_processor(fp), fp) for fp in fps])
						for track in gmeta:
							track["ripformat"] = "tracks"
						metadata.extend(gmeta)
			except Exception as e:
				raise Exception("Metadata gathering error") from e

			# Попытка отсортировать метаданные по минимальному набору данных
			if all(t.get("discnumber") and t.get("tracknumber") for t in metadata):
				metadata = sorted(metadata, key=lambda t: (t["discnumber"], t["tracknumber"]))
			
			# Проверка на пропуски в номерах треков и реконструкция нумерации треков и дисков
			try:
				if num_control:
					tdset = defaultdict(list)
					alset = []
					for track in metadata:
						tdset["tn"].append(track["tracknumber"])
						tdset["tt"].append(track["totaltracks"])
						tdset["dn"].append(track["discnumber"])
						tdset["td"].append(track["totaldiscs"])
						alset.append(track["album"])
					atitle = ", ".join(sorted(set(al.strip() for al in alset), key=nsort))
					if 0 in tdset["tn"]:
						raise ValueError(f'Обнаружен пропуск нумерации треков в {atitle}.')
					if any(ns == 0 for ns in chain(tdset["tt"], tdset["dn"], tdset["td"])):
						tnpdn = []
						curtn = 1
						for i, tn in enumerate(tdset["tn"]):
							if tn == 1 and i != 0:
								tnpdn.append(curtn - 1)
								curtn = 1
							elif tn != curtn:
								raise ValueError(f'Сбой нумерации в {atitle}: ожидался трек {curtn}, а найден {tn}.')
							curtn += 1
						tnpdn.append(curtn - 1)
						nseq = (dn for dn, cnt in enumerate(tnpdn) for _ in range(cnt))
						for track, dn in zip(metadata, nseq):
							track["totaltracks"] = tnpdn[dn]
							track["discnumber"] = dn + 1 if len(tnpdn) > 1 else 0
							track["totaldiscs"] = len(tnpdn) if len(tnpdn) > 1 else 0
			except Exception as e:
				raise Exception("Numbering control error") from e

			# Интеграция метаданных tags.txt и GUI
			for track in metadata:
				for tag, val in tagsmeta.items():
					track[tag] = val
				for tag, val in guimeta.items():
					if not track[tag]:
						track[tag] = val
			
			# Разбор текстовых документов по разделам
			try:
				for txt in chain(mcues, texts.get("txts", [])):
					for sect, pairs in txspairs.items():
						if any(all(k.lower() in txt.lower() for k in ks) for ks in pairs.values()):
							album.setdefault("docs", {}).setdefault(sect, []).append(ztx(txt))
							if sect == "drls":
								drval = (m := re.search(r'DR.+?:\s*(DR\d+)', txt.upper())) and m.group(1).strip()
								album.setdefault("dr", []).append(drval)
							break
			except Exception as e:
				raise Exception("Docs parsing error") from e

			if not metadata:
				raise ValueError("Метаданные пустые.")
			album["metadata"] = metadata
			album["ctags"] = sorted(ctags, key=nsort)
			album["parsed"] = 1
			count["rdone"] += 1
			pgupd(count["afdone"], count["aftotal"])

		return f'Parsed metadata for {count["afdone"]} audiofiles and {count["rdone"]} releases.'
	except Exception as e:
		pgerr()
		raise Exception("Ошибка сбора метаданных.") from e

###BBCODE FORMING###
async def patchline(nodes, line, rbody=False, empty="$$$EMPTY$$$"):
	tlcfg = config.tracklist_cfg
	rltags = config.release_tags
	cutags = config.custom_tags
	eqtags = config.equiv_tags
	cflags = config.country_flags
	txspairs = config.txspairs

	def patch(ln, tg, pt):
		if all(isinstance(x, str) for x in [ln, tg, pt]):
			return ln.replace(tg, pt)
		else:
			raise ValueError("Argument not str.")

	def subget(line):
		vs = line.split("$OR$")
		return next((v for v in vs if empty not in v), empty)

	try:
		if not nodes.get("metadata"):
			raise IndexError("Structure is malformed. Can’t parse template tags.")
		meta = nodes.get("metadata")
		for eqtg, tg in eqtags.items():
			line = patch(line, f'%{eqtg}%', f'%{tg}%')
		if any(tag in line for tag in tlcfg) and rbody:
			line = "\n".join(await generate_tracklist(nodes, line, empty)) + "\n"
		for tag in chain(rltags, cutags):
			values = sorted(set(m[tag] for m in meta if m.get(tag, "").strip()), key=nsort)
			if not values:
				values = [empty]
			if any(tag == tg for tg in {"genre", "label", "country"}):
				values = sorted(set(st.strip() for sp in values for st in sp.split(",")), key=nsort)
			if tag == "country":
				values = [f'[img]{v}[/img] {k}' for k, v in cflags.items() for r in values if k == r]
			line = patch(line, f'%{tag}%', ", ".join(values))
		if "%sourcemain%" in line:
			values = sorted(set(m.get("source").split("(", 1)[0].strip() for m in meta if m.get(tag, "").strip()), key=nsort)
			line = patch(line, "%sourcemain%", ", ".join(values))
		if "%year%" in line:
			yearset = (ys := set(m.get("year") for m in meta)) and ((str(min(ys)), str(max(ys))) if min(ys) != max(ys) else (str(max(ys)),))
			line = patch(line, "%year%", "-".join(yearset))
		if "%totalreleases%" in line:
			trcount = sum(1 for m in meta if m.get("tracknumber") == 1 and m.get("discnumber") < 2)
			line = patch(line, "%totalreleases%", str(trcount))
		if "%totaldiscs%" in line:
			tdcount = sum(1 for m in meta if m.get("tracknumber") == 1)
			line = patch(line, "%totaldiscs%", str(tdcount))
		if "%totaltracks%" in line:
			line = patch(line, "%totaltracks%", str(len(meta)))
		if "%totaltime%" in line:
			totaltime_precise = sum(m.get("tracktime") for m in meta)
			use_hours = totaltime_precise/1000 >= 3600
			line = patch(line, "%totaltime%", str(ftime(round(totaltime_precise/1000), use_hours)))
		if "%parameters%" in line:
			parset = sorted(set(f'{fsmpr(m.get("samplerate"))}{m.get("bitdepth")}' for m in meta), key=nsort, reverse=True)
			line = patch(line, "%parameters%", ", ".join(parset))
		if "%samplerate%" in line:
			srset = sorted(set(f'{m.get("samplerate")/1000:g}' for m in meta), key=nsort, reverse=True)
			line = patch(line, "%samplerate%", ", ".join(srset))
		if "%bitdepth%" in line:
			bitset = sorted(set(str(m.get("bitdepth")) for m in meta), key=nsort, reverse=True)
			line = patch(line, "%bitdepth%", ", ".join(bitset))
		if "%bitrate%" in line:
			brset = (bs := [m.get("bitrate") / 1000 for m in meta]) and (map(str, map(int, bs)) if all(b % 8 == 0 for b in bs) else (str(round(avrg(bs))),))
			line = patch(line, "%bitrate%", ", ".join(brset))
		if "%channels%" in line:
			chset = sorted(set(str(m.get("channels")) for m in meta), key=nsort)
			line = patch(line, "%channels%", ", ".join(chset))
		if "%cover%" in line:
			line = patch(line, "%cover%", nodes.get("covers").pop())
		if "%artwork%" in line:
			line = patch(line, "%artwork%", "да" if nodes.get("artwork") else "нет")
		if "%technical%" in line and rbody:
			line = ""
			st = ""
			drg = iter(nodes.get("dr", []))
			for sect, pairs in txspairs.items():
				if nodes.get("docs") and sect in nodes["docs"]:
					vs = [ds for ds in nodes["docs"][sect]]
					for x, v in enumerate(vs):
						txt = ztx(v)
						st = next((h for h, ss in pairs.items() if all(s.lower() in txt.lower() for s in ss)), "?")
						st = f'{st}: {nv}' if (sect == "drls" and (nv := next(drg, None))) else st
						st = f'{st} ({fnum(x+1, len(vs))})' if len(vs) > 1 else st
						if sect == "nfos":
							txt = txt.replace(next(iter(pairs.values()))[0], "")
							line += f'[spoiler="{st}"][pre][font=courier new]{txt}[/font][/pre][/spoiler]\n'
						else:
							line += f'[spoiler="{st}"][pre]{txt}[/pre][/spoiler]\n'
				if sect == "tacs" and nodes.get("specs"):
					chunks = [" ".join(nodes["specs"][i:i+5]) for i in range(0, len(nodes["specs"]), 5)]
					block = "\n".join(chunks)
					line += f'[spoiler="Спектрограммы"]{block}[/spoiler]\n'
			if nodes.get("artwork"):
				chunks = [" ".join(nodes["artwork"][i:i+5]) for i in range(0, len(nodes["artwork"]), 5)]
				block = "\n".join(chunks)
				line += f'[spoiler="Полиграфия"]{block}[/spoiler]\n'
		untag = re.search(r'%.*%', line)
		if untag:
			line = re.sub(r'%.*%', empty, line)
		hiparams_mod = re.search(r'#HIPARAMS\[(.*?)\]#', line)
		if hiparams_mod:
			hpmsub = hiparams_mod.group(1)
			has_hiparams = any(m.get("samplerate") > 44100 for m in meta) or any(m.get("bitdepth") > 16 for m in meta)
			has_much = any(m.get("channels") != 2 for m in meta)
			much_mod = re.search(r'\$MUCH\[(.*?)\]\$', hpmsub)
			if much_mod:
				if has_much:
					has_hiparams = True
					hpmsub = re.sub(r'\$MUCH\[.*?\]\$', much_mod.group(1), hpmsub)
				else:
					hpmsub = re.sub(r'\$MUCH\[.*?\]\$', "", hpmsub)
			if has_hiparams:
				line = re.sub(r'#HIPARAMS\[.*?\]#', hpmsub, line)
			else:
				line = re.sub(r'#HIPARAMS\[.*?\]#', "", line)
		if_mod = re.findall(r'#IF\[(.*?)\]#', line)
		if if_mod:
			for sub in if_mod:
				line = re.sub(r'#IF\[.*?\]#', subget(sub), line, count=1)
		if empty in line:
			line = line.replace(empty, "")
		if not line.strip():
			return ""
		return line.strip() + "\n"
	except Exception as e:
		raise ValueError("Ошибка обработки тегов шаблона.") from e

async def generate_tracklist(nodes, codeline, empty):
	try:
		rltags = config.release_tags
		cutags = config.custom_tags
		result = []
		clon = deepcopy(nodes)
		mclon = clon.get("metadata")
		discdata = defaultdict(lambda: {"tracklist": [], "metadata": []})
		use_hours = any(t["tracktime"]/1000 >= 3600 for t in mclon)
		has_longsr = any(t["samplerate"] >= 100000 for t in mclon)
		has_artvar = any(t["artist"] != t["albumartist"] for t in mclon)
		has_hiparams = any(t["samplerate"] > 44100 for t in mclon) or any(t["bitdepth"] > 16 for t in mclon)
		has_much = any(t["channels"] != 2 for t in mclon)

		# Группировка треков по дискам
		for tm in mclon:
			# Приведение числовых тегов трека
			trackmeta = tm | {
				"year": str(tm["year"]),
				"tracknumber": fnum(tm["tracknumber"], tm["totaltracks"], 2),
				"totaltracks": fnum(tm["totaltracks"], tm["totaltracks"], 2),
				"discnumber": fnum(tm["discnumber"], tm["totaldiscs"]),
				"totaldiscs": fnum(tm["totaldiscs"], tm["totaldiscs"]),
				"tracktime": ftime(round(tm["tracktime"] / 1000), use_hours),
				"parameters": f'{fsmpr(tm["samplerate"], has_longsr)}{tm["bitdepth"]}',
				"samplerate": f'{tm["samplerate"] / 1000:g}',
				"bitdepth": str(tm["bitdepth"]),
				"bitrate": str(tm["bitrate"] // 1000) if tm["bitrate"] % 8 == 0 else str(round(tm["bitrate"] / 1000)),
				"channels": str(tm["channels"])
			}
			trackline = codeline.strip()
			# Обработка #ARTISTIF[$]# / #ARTISTIFA[$]#
			for match in re.finditer(r'#(ARTISTIF|ARTISTIFA)\[(.*?)\]#', trackline):
				mod, sub = match.groups()
				sub = patchsub(trackmeta, sub, empty)
				if mod == "ARTISTIF" and trackmeta["artist"] != trackmeta["albumartist"]:
					trackline = re.sub(r'#ARTISTIF\[.*?\]#', patchsub(trackmeta, sub, empty), trackline)
				elif mod == "ARTISTIFA" and has_artvar:
					trackline = re.sub(r'#ARTISTIFA\[.*?\]#', patchsub(trackmeta, sub, empty), trackline)
				else:
					trackline = re.sub(r'#(ARTISTIF|ARTISTIFA)\[.*?\]#', "", trackline)
			# Обработка #HIPARAMS[$]# / #HIPARAMSA[$]#
			for match in re.finditer(r'#(HIPARAMS|HIPARAMSA)\[(.*?)\]#', trackline):
				mod, sub = match.groups()
				sub = patchsub(trackmeta, sub, empty)
				much_mod = re.search(r'\$MUCH\[(.*?)\]\$', sub)
				if much_mod:
					if mod == "HIPARAMS" and tm["channels"] != 2:
						sub = re.sub(r'\$MUCH\[.*?\]\$', much_mod.group(1), sub)
					elif mod == "HIPARAMSA" and has_much:
						has_hiparams = True
						sub = re.sub(r'\$MUCH\[.*?\]\$', much_mod.group(1), sub)
					else:
						sub = re.sub(r'\$MUCH\[.*?\]\$', "", sub)
				if mod == "HIPARAMS" and (tm["samplerate"] > 44100 or tm["bitdepth"] > 16):
					trackline = re.sub(r'#HIPARAMS\[.*?\]#', sub, trackline)
				elif mod == "HIPARAMSA" and has_hiparams:
					trackline = re.sub(r'#HIPARAMSA\[.*?\]#', sub, trackline)
				else:
					trackline = re.sub(r'#(HIPARAMS|HIPARAMSA)\[.*?\]#(?!#)', "", trackline)
			# Убираем модификаторы #CDHEAD[$]# / #CDFOOT[$]#
			trackline = re.sub(r'#(CDHEAD|CDFOOT)\[.*?\]#', "", trackline)
			# Формирование строки трека
			if "%tracklist-cs%" in trackline:
				trackline = trackline.replace("%tracklist-cs%", "").strip()
				for tag, val in trackmeta.items():
					trackline = trackline.replace(f'%{tag}%', val)
			else:
				base = f'{trackmeta["tracknumber"]} {trackmeta["tracktime"]}'
				if "%tracklist-pm%" in trackline:
					base += f' {trackmeta["parameters"]}'
					trackline = trackline.replace("%tracklist-pm%", "$$$$$")
				else:
					trackline = trackline.replace("%tracklist-df%", "$$$$$")
				base += f' {trackmeta["artist"]} - {trackmeta["title"]}' if trackmeta["artist"] != trackmeta["albumartist"] else f' {trackmeta["title"]}'
				trackline = trackline.replace("$$$$$", base)

			discdata[tm["discnumber"]]["tracklist"].append(trackline)
			discdata[tm["discnumber"]]["metadata"].append(tm)

		# Формирование блоков по дискам
		for i in discdata:
			if len(discdata) > 1:
				discmeta = {}
				dmlist = discdata[i]["metadata"]
				# Группировка метаданных на уровне диска
				for tag in chain(rltags, cutags):
					values = sorted(set(m[tag] for m in dmlist if m.get(tag, "").strip()), key=nsort)
					if not values:
						values = [empty]
					if any(tag == tg for tg in {"genre", "label", "country"}):
						values = sorted(set(st.strip() for sp in values for st in sp.split(",")), key=nsort)
					discmeta[tag] = ", ".join(values)
				disctime = round(sum(m.get("tracktime") / 1000 for m in dmlist))
				use_hours = disctime // 1000 >= 3600
				yearset = (ys := set(m.get("year") for m in dmlist)) and ((str(min(ys)), str(max(ys))) if min(ys) != max(ys) else (str(max(ys)),))
				parset = sorted(set(f'{fsmpr(m.get("samplerate"), has_longsr)}{m.get("bitdepth")}' for m in dmlist), key=nsort, reverse=True)
				srset = sorted(set(f'{m.get("samplerate") / 1000:g}' for m in dmlist), key=nsort, reverse=True)
				bitset = sorted(set(str(m.get("bitdepth")) for m in dmlist), key=nsort, reverse=True)
				brset = (bs := [m.get("bitrate") / 1000 for m in dmlist]) and (map(str, map(int, bs)) if all(b % 8 == 0 for b in bs) else (str(round(avrg(bs))),))
				chset = sorted(set(str(m.get("channels")) for m in dmlist), key=nsort)
				discmeta |= {
					"year": "-".join(yearset),
					"discnumber": fnum(i, len(discdata)),
					"totaldiscs": fnum(len(discdata), len(discdata)),
					"disctime": ftime(disctime, use_hours),
					"parameters": ", ".join(parset),
					"samplerate": ", ".join(srset),
					"bitdepth": ", ".join(bitset),
					"bitrate": ", ".join(brset),
					"channels": ", ".join(chset),
					"covers": clon.get("covers")
				}

				# Обработка #CDHEAD[$]# / #CDFOOT[$]#
				for match in re.finditer(r'#(CDHEAD|CDFOOT)\[(.*?)\]#', codeline):
					mod, sub = match.groups()
					if mod == "CDHEAD":
						cdheader = patchsub(discmeta, sub, empty)
					elif mod == "CDFOOT":
						cdfooter = patchsub(discmeta, sub, empty)
				# Сборка треклиста с колонтитулами
				if "#CDHEAD#" in codeline:
					result.append(f'[b]CD{discmeta["discnumber"]}[/b]:')
				if re.search(r'#CDHEAD\[.*?\]#', codeline):
					result.append(cdheader)
				result.extend(discdata[i]["tracklist"])
				if "#CDFOOT#" in codeline:
					result.append(f'[b]Длительность диска[/b]: {discmeta["disctime"]}')
				if re.search(r'#CDFOOT\[.*?\]#', codeline):
					result.append(cdfooter)
				result.append("")
			else:
				result.extend(discdata[i]["tracklist"])
				break
		else:
			result.pop() # убираем пустую строку в конце
		return result
	except Exception as e:
		raise ValueError("Ошибка генерации треклиста.") from e

def patchsub(tags, line, empty):
	try:
		cover_set = False
		dumcov = config.dummy_cover
		for tag, val in tags.items():
			if f'%{tag}%' not in line:
				continue
			sub = val
			if tag == "covers":
				if not cover_set:
					sub = dumcov
					if val:
						sub = val.pop(0)
					cover_set = True
				else:
					sub = empty
			line = line.replace(f'%{tag}%', sub)
		return line
	except Exception as e:
		raise ValueError("Ошибка обработки тегов модификатора.") from e

async def fill_release(nodes, col=False, bbcode=""):
	try:
		reltpl = config.template_release
		with open(reltpl, "r", encoding="utf-8") as f:
			lines = f.readlines()
		for line in lines:
			if "###STOPREADING###" in line:
				break
			elif ("###LPASS###" in line) or ("###MPASS###" in line and col):
				continue
			elif "###MPASS###" in line:
				line = line.replace("###MPASS###", "")
				bbcode += await patchline(nodes, line)
			elif not line.strip():
				bbcode += line
			else:
				bbcode += await patchline(nodes, line, True)
		return bbcode
	except Exception as e:
		raise ValueError("Ошибка парсера линий релиза.") from e

async def cyclic_build(nodes, codeline, sect="metadata", bbcode=""):
	try:
		for parent, child in nodes.items():
			if sect in child:
				if "%collection-cs%" in codeline:
					headline = codeline.replace("%collection-cs%", "")
					patch = await patchline(child, headline)
					bbcode += f'[spoiler="{patch.strip()}"]\n'
				elif "%collection-pl%" in codeline:
					headline = codeline.replace("%collection-pl%", "")
					patch = await patchline(child, headline)
					bbcode += f'[spoiler="{parent}{patch.strip()}"]\n'
				else:
					bbcode += f'[spoiler="{parent}"]\n'
				bbcode += await fill_release(child, col=True)
				bbcode += f'[/spoiler]\n'
				continue
			elif isinstance(child, dict):
				bbcode += f'[spoiler="{parent}"]\n'
				bbcode += await cyclic_build(child, codeline)
				bbcode += f'[/spoiler]\n'
		return bbcode
	except Exception as e:
		raise ValueError("Ошибка блока цикличного построения.") from e

async def template_fill_bbcode(mode, bbcode=""):
	try:
		bbmain = lambda x: config.bbcode.update({"code": x})
		bbname = lambda x: config.bbcode.update({"name": x})
		bbsign = config.bbcode_sign
		cutags = config.custom_tags
		coltpl = config.template_collection
		colcfg = config.collection_cfg
		clon = deepcopy(structure)
		if len(clon) > 1: # custom group structure
			rname = "Collection"
		else:
			rname = next(iter(clon))
			if "metadata" not in clon[rname]:
				clon = clon[rname]
		jnset = extnd(clon, "metadata")
		jmset = {"metadata": extvl(clon, "metadata"), "artwork": extvl(clon, "artwork")}
		jaset = sorted(set(jm.get("albumartist") for jm in jmset.get("metadata")), key=nsort)
		cutags.update(extvl(structure, "ctags"))
		if len(jnset) == 1 and mode == "separate": # individual release
			bbcode = await fill_release(*jnset)
			bbmain(bbcode + bbsign)
			bbname(rname)
			return f'BBCode formed for {rname}.'
		elif len(jnset) > 1 or mode == "group": # group release
			with open(coltpl, "r", encoding="utf-8") as f:
				lines = f.readlines()
			for line in lines:
				if "###STOPREADING###" in line:
					break
				elif "###LPASS###" in line:
					continue
				elif any(tag in line for tag in colcfg):
					bbcode += await cyclic_build(clon, line)
				elif not line.strip():
					bbcode += line
				else:
					bbcode += await patchline(jmset, line)
			bbmain(bbcode + bbsign)
			bbname(", ".join(jaset))
			return f'BBCode formed for {rname} and total of {len(jnset)} releases.'
	except Exception as e:
		raise Exception from e
