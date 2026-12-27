import asyncio, pyexiv2
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
#local
import config
from config import pgupd, pgerr, usm
from widgets import Event

pyexiv2.set_log_level(4)
jpeg_header_size = 65536

def _transplant_single(spath: str, dpath: str, types: set, h = jpeg_header_size):
	
	def _read_meta_buffer(p):
		try:
			ext = Path(p).suffix.lower()
			if ext in {".jpg", ".jpeg"}:
				with open(p, "rb") as f:
					return f.read(h), True
			return Path(p).read_bytes(), False
		except Exception as e:
			raise Exception("Meta Buffer") from e

	try:
		src_data, _ = _read_meta_buffer(spath)
		dst_data, dst_jpeg = _read_meta_buffer(dpath)
		with (pyexiv2.ImageData(src_data) as src, pyexiv2.ImageData(dst_data) as dst):
			exif = src.read_exif() if "exif" in types else []
			iptc = src.read_iptc() if "iptc" in types else []
			xmp = src.read_xmp() if "xmp" in types else []
			if not exif and not iptc and not xmp:
				Event.send("transmeta", "meta error", "no source metadata")
				usm(f'No source metadata: from {spath} to {dpath}')
				return
			if exif:
				try:
					dst.modify_exif(exif)
				except Exception as e:
					Event.send("transmeta", "meta error", "EXIF")
					usm(f'EXIF transfer error: from {spath} to {dpath}: {e}')
			if iptc:
				try:
					dst.modify_iptc(iptc)
				except Exception as e:
					Event.send("transmeta", "meta error", "IPTC")
					usm(f'IPTC transfer error: from {spath} to {dpath}: {e}')
			if xmp:
				try:
					dst.modify_xmp(xmp)
				except Exception as e:
					Event.send("transmeta", "meta error", "XMP")
					usm(f'XMP transfer error: from {spath} to {dpath}: {e}')
			try:
				if dst_jpeg:
					with open(dpath, "rb") as df, open(dpath + ".exiv2tmp", "xb") as tf:
						tf.write(dst.get_bytes())
						df.seek(h)
						while chunk := df.read(1024 ** 2):
							tf.write(chunk)
					Path(dpath).unlink()
					Path(dpath + ".exiv2tmp").rename(dpath)
				else:
					Path(dpath).write_bytes(dst.get_bytes())
			except Exception as e:
				Event.send("transmeta", "meta error", "saving error")
				raise Exception("Meta Saving") from e
	except Exception as e:
		Event.send("transmeta", "meta error", "transfer error")
		raise Exception("Meta Transfer") from e

async def _transplant_parallel(ex: ThreadPoolExecutor, *args):
	try:
		return await asyncio.get_event_loop().run_in_executor(ex, _transplant_single, *args)
	except Exception as e:
		raise Exception from e

async def transfer_metadata(spaths: list, dpaths: list, types: set):
	try:
		ex = ThreadPoolExecutor(max_workers=config.executor_workers)
		tasks = [asyncio.create_task(_transplant_parallel(ex, src, dst, types)) for src, dst in zip(spaths, dpaths)]
		for i, f in enumerate(asyncio.as_completed(tasks)):
			await f
			pgupd(i+1, len(tasks))
		Event.send("transmeta", "task", True)
	except Exception as e:
		pgerr()
		Event.send("transmeta", "task", False)
		raise Exception("Transmeta") from e