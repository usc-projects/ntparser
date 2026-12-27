import sys, os, ctypes, time, asyncio, threading, argparse, pyautogui, psutil, traceback, tempfile
sys.dont_write_bytecode = True
import tkinter as tk
from tkinter import Tk, ttk, font, Menu, Label, Button, Radiobutton, Scrollbar, Frame, filedialog, messagebox, Toplevel, BooleanVar, StringVar, IntVar, DoubleVar, Canvas, Scale, Listbox
from tkinterdnd2 import TkinterDnD
#local modules
import functions, config
from tools import transmeta
from widgets import HoverGuard, Event, Hotkey, MainMenu, SmartEntry, MText, Dropzone, SmartComboBox, SettingsDialog, ConfirmDialog, CustomDialog, FieldsDialog, ReuploaderDialog, TransmetaDialog
from config import uio, structure, bbcode, history, messages, sparams, load_config, save_config, get_param, set_param, load_json, save_json, save_bbcode, load_flags, load_history, save_history, pgupd, nsort, injds, extvl, extnd, sorts, sback, sdfp, logger, fix
from defaults import rbs
from proxy import resolve_proxy

if sys.platform == "win32":
	try:
		import win32api
		win_aware = True
	except ModuleNotFoundError:
		win_aware = False
else:
	win_aware = False

def register(f):
	uio.setdefault("functions", {})[f.__name__] = f
	return f

def gettitle():
	title = []
	title.append("ntparser")
	if getattr(sys, 'frozen', False):
		exe = sys.executable
		info = win32api.GetFileVersionInfo(exe, '\\')
		ms = info['FileVersionMS']
		ls = info['FileVersionLS']
		major = ms >> 16
		minor = ms & 0xFFFF
		subrv = ls >> 16
		build = ls & 0xFFFF
		ver = f'v{major}.{minor}.{subrv}.{build}'
	if os.path.isfile(config.version_file):
		with open(config.version_file, "r", encoding="utf-8") as f:
			ver = "v" + f.read().strip()
	title.append(ver)
	title.append(config.version_flavour)
	return " ".join(title)

def geticon():
	if getattr(sys, 'frozen', False):
		return sys.executable
	if os.path.isfile(config.icon_file):
		return config.icon_file
	return ""

alert = lambda a_title, a_text, a_button: pyautogui.alert(title=a_title, text=a_text, button=a_button)

# --- Формирование основного интерфейса ---
def run_tk():
	try:
		### gui init ###
		load_config()
		load_history()
		load_flags()
		
		uio["ico"] = geticon()
		uio["gui"] = TkinterDnD.Tk()
		uio["gui"].withdraw()
		uio["gui"].title(gettitle())
		uio["gui"].geometry(get_param("gui", "window_geometry"))
		uio["gui"].resizable(False, False)
		uio["gui"].protocol("WM_DELETE_WINDOW", on_closing)
		uio["gui"].iconbitmap(uio.get("ico"))
		uio["gui.dfbg"] = uio.get("gui").cget("bg")
		uio["guard"] = HoverGuard()
		uio["mfont"] = font.Font(family="Courier New", size=8)
		
		### uio globals ###
		uio.setdefault("radios", {}).update(svconv(get_param("radios", "")))
		uio.setdefault("controls", set())
		uio.setdefault("enable_controls", True)
		
		### widget post-init ###
		Hotkey.init_os_key_map()
		for cls in ("Entry", "Text"):
			uio["gui"].bind_class(cls, "<Control-c>", lambda _: "break")
			uio["gui"].bind_class(cls, "<Control-v>", lambda _: "break")
			uio["gui"].bind_class(cls, "<Control-x>", lambda _: "break")
			uio["gui"].bind_class(cls, "<Control-a>", lambda _: "break")
		
		### ttk styles ###
		style = ttk.Style()
		style.theme_use("alt")
		for widget in {"TFrame", "TLabel", "TButton", "TCheckbutton", "TRadiobutton"}:
			style.configure(widget, background=uio["gui.dfbg"], indicatorcolor="white")
			style.map(widget, focuscolor=[("focus", "darkgray")])
		style.map("TScrollbar", background=[("disabled", "darkgray")], arrowcolor=[("disabled", "white")], troughcolor=[("disabled", "white")])
		style.map("Menu.TRadiobutton", background=[("active", "lightblue")])
		style.configure("Cascade.TFrame", background="darkgray")
		style.configure("Dropdown.TFrame", background="white")
		style.configure("Separator.TFrame", background="darkgray")
		style.configure("init.Horizontal.TProgressbar", background="forestgreen", thickness=20, borderwidth=2)
		style.configure("err.Horizontal.TProgressbar", background="firebrick", thickness=20, borderwidth=2)

		### gui menu ###
		menu_root = Frame(uio.get("gui"))
		menu_root.pack(fill="x", padx=10)
		menu_frame_left = Frame(menu_root)
		menu_frame_left.pack(side="left")
		menu_frame_right = Frame(menu_root)
		menu_frame_right.pack(side="right")

		uio["m.main"] = MainMenu(menu_frame_left, "Main", [
			("Setup", None),
			("Settings (not yet...)", on_settings),
			("---", None),
			("Exit", on_closing)
		])
		uio["m.file"] = MainMenu(menu_frame_left, "File", [
			("Structure Operations", None),
			("Load", on_loadstructure),
			("Save", on_savestructure),
			("Save to...", lambda p="structure": on_saveto(p)),
			("Clean", on_cleanstructure),
			("---", None),
			("Auto Clean >>>", rbs.structure_autoclean.get_items()),
			("Auto Save >>>", rbs.structure_autosave.get_items()),
			("Save Path >>>", rbs.structure_savepath.get_items()),
			("BBCode Operations", None),
			("Save", on_savebbcode),
			("Save to...", lambda p="bbcode": on_saveto(p)),
			("---", None),
			("Auto Save >>>", rbs.bbcode_autosave.get_items()),
			("Save Path >>>", rbs.bbcode_savepath.get_items()),
			("---", None),
			("Downloader", None),
			("Save Path >>>", rbs.downloader_savepath.get_items())
		])
		uio["m.control"] = MainMenu(menu_frame_left, "Control", [
			("Uploader", None),
			("Format >>>", rbs.upload_format.get_items()),
			("Dimensions >>>", rbs.target_size.get_items()),
			("Prefilter >>>", rbs.prefilter.get_items()),
			("Link Type >>>", rbs.link_type.get_items()),
			("Reuploader", None),
			("Auto Clean >>>", rbs.reuploader_autoclean.get_items()),
			("Reupload Getapic >>>", rbs.reupload_getapic.get_items()),
			("Metadata", None),
			("Parsing Control >>>", rbs.parsing_control.get_items()),
			("Cue Control >>>", rbs.cue_control.get_items()),
			("Numbering Control >>>", rbs.numbering_control.get_items()),
			("---", None),
			("Fields (not yet...)", on_fields),
			("BBCode Designer", None),
			("Individual Mode >>>", rbs.individual_mode.get_items()),
		])
		uio["m.control"] = MainMenu(menu_frame_left, "Tools", [
			("Utility", None),
			("For Images >>>", [
				("Transmeta", on_transmeta)
			])
		])
		uio["m.about"] = MainMenu(menu_frame_right, "Help", [
			("About", on_about)
		], True)

		### gui body ###
		main_frame = Frame(uio.get("gui"))
		main_frame.grid_rowconfigure(0, weight=0)
		main_frame.grid_rowconfigure(1, minsize=10)
		main_frame.grid_rowconfigure(2, weight=0)
		main_frame.grid_rowconfigure(3, minsize=10)
		main_frame.grid_rowconfigure(4, weight=1)
		main_frame.grid_rowconfigure(5, minsize=10)
		main_frame.grid_rowconfigure(6, weight=0)
		main_frame.grid_columnconfigure(0, weight=1)
		main_frame.pack(fill="both", padx=10, pady=10)

		input_frame = Frame(main_frame)
		input_frame.grid_columnconfigure(0, weight=8, uniform="input")
		input_frame.grid_columnconfigure(1, minsize=10)
		input_frame.grid_columnconfigure(2, weight=2, uniform="input")
		input_frame.grid_rowconfigure(0, weight=1, uniform="input")
		input_frame.grid_rowconfigure(1, weight=1, uniform="input")
		input_frame.grid(row=0, sticky="we")

		input_frame_top = Frame(input_frame)
		input_frame_top.grid(row=0, column=0, sticky="we")
		Label(input_frame_top, text="Input path:").pack(side="left", padx=(0,5))
		uio["epath"] = SmartEntry(input_frame_top)
		uio["epath"].pack(side="left", fill="x", expand=True, padx=(0,10))
		uio["epath"].insert(0, get_param("gui", "last_path"))
		bframe = Frame(input_frame_top, width=80, height=21)
		bframe.pack(side="left")
		uio["b.browse"] = Button(bframe, text="Browse", command=on_browse)
		uio["b.browse"].place(width=80, height=21)
		uio["controls"].update({"epath", "b.browse"})
		
		input_frame_bottom = Frame(input_frame)
		input_frame_bottom.grid_columnconfigure(0, weight=1, uniform="tagfields")
		input_frame_bottom.grid_columnconfigure(1, minsize=5)
		input_frame_bottom.grid_columnconfigure(2, weight=1, uniform="tagfields")
		input_frame_bottom.grid_columnconfigure(3, minsize=5)
		input_frame_bottom.grid_columnconfigure(4, weight=1, uniform="tagfields")
		input_frame_bottom.grid(row=1, column=0, sticky="we")
		uio["scb.country"] = SmartComboBox(input_frame_bottom, "Country:")
		uio["scb.country"].get_main().grid(row=0, column=0, sticky="we")
		uio["scb.country"].set_value(get_param("gui", "meta_country"))
		uio["scb.country"].set_values(sorted(config.country_flags))
		uio["scb.country.e"] = uio["scb.country"].get_entry()
		uio["scb.country.b"] = uio["scb.country"].get_clear_btn()
		uio["scb.format"] = SmartComboBox(input_frame_bottom, "Format:", False)
		uio["scb.format"].get_main().grid(row=0, column=2, sticky="we")
		uio["scb.format"].set_value(get_param("gui", "meta_format"))
		uio["scb.format"].set_values(sorted(config.common_formats))
		uio["scb.format.e"] = uio["scb.format"].get_entry()
		uio["scb.format.b"] = uio["scb.format"].get_clear_btn()
		uio["scb.source"] = SmartComboBox(input_frame_bottom, "Source:", False)
		uio["scb.source"].get_main().grid(row=0, column=4, sticky="we")
		uio["scb.source"].set_value(get_param("gui", "meta_source"))
		uio["scb.source"].set_values(sorted(config.common_sources))
		uio["scb.source.e"] = uio["scb.source"].get_entry()
		uio["scb.source.b"] = uio["scb.source"].get_clear_btn()
		uio["controls"].update({"scb.country.e", "scb.country.b", "scb.format.e", "scb.format.b", "scb.source.e", "scb.source.b"})

		input_frame_r = Frame(input_frame)
		input_frame_r.grid(row=0, rowspan=2, column=2, sticky="we")
		uio["dropzone"] = Dropzone(input_frame_r, on_drop)
		uio["dropzone"].pack(side="right", padx=(0,10))

		actions_frame = Frame(main_frame)
		actions_frame.grid_columnconfigure(0, weight=8, uniform="actions")
		actions_frame.grid_columnconfigure(1, minsize=10)
		actions_frame.grid_columnconfigure(2, weight=2, uniform="actions")
		actions_frame.grid_rowconfigure(0, weight=1, uniform="actions")
		actions_frame.grid_rowconfigure(1, minsize=5)
		actions_frame.grid_rowconfigure(2, weight=1, uniform="actions")
		actions_frame.grid(row=2, sticky="we")

		buttons_frame_l1 = Frame(actions_frame)
		buttons_frame_l1.grid(row=0, column=0, sticky="w")
		uio["b.main"] = Button(buttons_frame_l1, text="Main Task", width=14, command=on_main, bg="sienna", fg="ivory")
		uio["b.main"].pack(side="left", padx=(0,5))
		uio["b.parse"] = Button(buttons_frame_l1, text="Parse directory", width=14, command=on_parse)
		uio["b.parse"].pack(side="left", padx=(0,5))
		uio["b.upload"] = Button(buttons_frame_l1, text="Upload covers", width=14, command=on_uploadcovers)
		uio["b.upload"].pack(side="left", padx=(0,5))
		uio["b.meta"] = Button(buttons_frame_l1, text="Collect metadata", width=14, command=on_collectmeta)
		uio["b.meta"].pack(side="left")

		buttons_frame_l2 = Frame(actions_frame)
		buttons_frame_l2.grid(row=2, column=0, sticky="w")
		uio["b.image"] = Button(buttons_frame_l2, text="Image Task", width=14, command=on_image, bg="teal", fg="ivory")
		uio["b.image"].pack(side="left", padx=(0,5))
		uio["b.makebb"] = Button(buttons_frame_l2, text="Make BBCode", width=14, command=on_makebbcode)
		uio["b.makebb"].pack(side="left", padx=(0,5))
		uio["b.savebb"] = Button(buttons_frame_l2, text="Save BBCode", width=14, command=on_savebbcode)
		uio["b.savebb"].pack(side="left", padx=(0,5))
		uio["b.prnbb"] = Button(buttons_frame_l2, text="Print BBCode", width=14, command=on_printbbcode)
		uio["b.prnbb"].pack(side="left")

		buttons_frame_r1 = Frame(actions_frame)
		buttons_frame_r1.grid(row=0, column=2, sticky="e")
		uio["b.reup"] = Button(buttons_frame_r1, text="Reuploader", width=14, command=on_reuploader, bg="royalblue", fg="ivory")
		uio["b.reup"].pack(side="right", anchor="s")
		
		buttons_frame_r2 = Frame(actions_frame)
		buttons_frame_r2.grid(row=2, column=2, sticky="e")
		uio["b.copy"] = Button(buttons_frame_r2, text="Copy to clipboard", width=14, command=on_copyclipboard)
		uio["b.copy"].pack(side="right", anchor="s")
		
		uio["controls"].update({"b.main", "b.image", "b.parse", "b.meta", "b.upload", "b.makebb", "b.savebb", "b.prnbb", "b.reup"})

		consoles_frame = Frame(main_frame)
		consoles_frame.grid_columnconfigure(0, weight=1, uniform="consoles")
		consoles_frame.grid_columnconfigure(1, minsize=10)
		consoles_frame.grid_columnconfigure(2, weight=1, uniform="consoles")
		consoles_frame.grid_rowconfigure(0, weight=1)
		consoles_frame.grid(row=4, sticky="nswe")

		info_frame = Frame(consoles_frame)
		info_frame.grid(row=0, column=0)
		Label(info_frame, text="Info:").pack(anchor="w")
		uio["info"] = MText(info_frame)
		info_scrollbar = ttk.Scrollbar(info_frame, orient="vertical", command=uio["info"].yview)
		info_scrollbar.pack(side="right", fill="y")
		uio["info"].pack()
		uio["info"].config(yscrollcommand=info_scrollbar.set)

		output_frame = Frame(consoles_frame)
		output_frame.grid(row=0, column=2)
		Label(output_frame, text="Output:").pack(anchor="w")
		uio["out"] = MText(output_frame)
		output_scrollbar = ttk.Scrollbar(output_frame, orient="vertical", command=uio["out"].yview)
		output_scrollbar.pack(side="right", fill="y")
		uio["out"].pack()
		uio["out"].config(yscrollcommand=output_scrollbar.set)

		prog_frame = Frame(main_frame)
		prog_frame.grid(row=6, sticky="we")
		uio["pbar"] = ttk.Progressbar(prog_frame, orient="horizontal", length=500, mode="determinate", style="init.Horizontal.TProgressbar")
		uio["pbar"].pack(fill="x")
		uio["pbarfrm"] = Canvas(uio["pbar"], width=100, height=9, highlightthickness=0, bg="darkslategray")
		uio["pbarfrm"].place(in_=uio["pbar"], relx=0.5, rely=0.5, anchor="center")
		uio["pbartxt"] = uio["pbarfrm"].create_text(50, 4, text="", fill="white", anchor="center", font=uio.get("mfont"))
		pgupd(0, 0, "READY")

		#launch
		threading.Thread(target=gui_updater, daemon=True).start()
		threading.Thread(target=resolve_proxy, daemon=True).start()
		uio["gui"].after(100, uio["gui"].deiconify)
		uio["gui"].mainloop()

	except Exception as e:
		catch_error(e)



# --- Лаунчер и вотчдог ---
def init_launcher():
	try:
		if not is_instance_running():
			create_lock()
			run_tk()
		else:
			atit = "Warning"
			atex = "ntparser instance already running..."
			abut = "OK"
			alert(atit, atex, abut)
			sys.exit()
	except Exception as e:
		catch_error(e)
		sys.exit()

def gui_updater():
	r = config.gui_refresh
	uio["run.watch"] = True
	while uio["run.watch"]:
		update_progressbar()
		while messages:
			catch_message(messages.pop(0))
		time.sleep(r)



# --- Функции взаимодействия с интерфейсом ---
def on_about():
	messagebox.showinfo(title="About", message=f'{gettitle()}\n{config.about}\n\n{config.epilog}')

def on_copyclipboard():
	uio.get("gui").clipboard_clear()
	uio.get("gui").clipboard_append(uio["out"].get("1.0", "end-1c"))
	logger.debug("Содержимое вывода скопировано в буфер обмена.")

def on_closing():
	try:
		uio["run.watch"] = False
		set_param("gui", "last_path", get_path())
		set_param("gui", "window_geometry", uio.get("gui").geometry())
		set_param("gui", "meta_country", uio.get("scb.country").get_value())
		set_param("gui", "meta_format", uio.get("scb.format").get_value())
		set_param("gui", "meta_source", uio.get("scb.source").get_value())
		set_param("radios", "", svconv(uio.get("radios")))
		save_config()
		
		bak_history = history.copy()
		history.clear()
		load_history()
		if bak_history != history:
			history.clear()
			history.update(sorts(bak_history))
			catch_message(save_history())
		
		remove_lock()
		uio.get("gui").destroy()
	except Exception as e:
		catch_error(e)
	finally:
		sys.exit()

def on_browse():
	try:
		d = get_path()
		if os.path.isdir(d):
			spath = filedialog.askdirectory(initialdir = d)
			logger.debug("Открываем указанную директорию.")
		else:
			spath = filedialog.askdirectory(initialdir = os.getcwd())
			logger.debug("Указанная директория неверная или не указана. Открываем системную.")
	except Exception as e:
		catch_error(e)
	finally:
		if spath:
			uio["epath"].delete(0, "end")
			uio["epath"].insert(0, spath)

def on_main():
	try:
		threading.Thread(target = lambda: main(get_path()), daemon = True).start()
	except Exception as e:
		catch_error(e)

def on_image():
	try:
		threading.Thread(target = lambda: image(list(get_path())), daemon = True).start()
	except Exception as e:
		catch_error(e)

def on_parse():
	try:
		parse_directory(get_path())
	except Exception as e:
		catch_error(e)

def on_collectmeta():
	try:
		args, kwargs = set_metadata()
		collect_metadata(*args, **kwargs)
	except Exception as e:
		catch_error(e)

def on_uploadcovers():
	try:
		args, kwargs = set_uploader("covers")
		upload_images(*args, **kwargs)
	except Exception as e:
		catch_error(e)

def on_drop(event):
	if uio.get("dropzone.busy"):
		return catch_message('Dropzone is busy...')
	try:
		sback()
		npaths = []
		dpaths = uio.get("gui").splitlist(event.data)
		for dp in dpaths:
			npaths.append(fix_path(dp.strip("{}")))
		if not npaths:
			raise ValueError("Dropzone: None of specified paths exist.")
		threading.Thread(target = lambda: image(npaths), daemon = True).start()
		uio["dropzone.busy"] = True
		uio.get("dropzone").config(bg="red")
	except Exception as e:
		catch_error(e)
		sback()

@register
def on_saveto(obj, simulation = False):
	last_path = save_path = ""
	try:
		if obj:
			last_path = get_param(obj, "last_path")
		start_path = last_path if os.path.isdir(last_path) else os.getcwd()
		save_path = filedialog.askdirectory(title = f'Select directory to save {obj}...', initialdir = start_path)
		if save_path and not simulation:
			if obj == "structure":
				on_savestructure(spath = save_path)
			elif obj == "bbcode":
				on_savebbcode(spath = save_path)
			else:
				raise ValueError(f'Can’t save {obj}.')
	except Exception as e:
		catch_error(e)
	finally:
		if obj and save_path:
			if simulation:
				set_param(obj, "save_path", save_path)
			set_param(obj, "last_path", save_path)

def on_cleanstructure():
	try:
		if not is_empty_structure():
			structure.clear()
			catch_message("Structure has been cleaned.")
		else:
			catch_message("Structure is already empty.")
	except Exception as e:
		catch_error(e)

def on_loadstructure(pmsg = ""):
	try:
		last_path = get_param("structure", "last_path")
		start_path = last_path if os.path.isdir(last_path) else os.getcwd()
		file = filedialog.askopenfilename(
			title = "Select structure file for opening...",
			initialdir = start_path,
			filetypes = [("JSON file", "*.json")],
			defaultextension = ".json"
		)
		if file:
			if not is_empty_structure():
				question = "Structure is not empty. Overwrite?"
				slug = "structure_overwrite"
				if ConfirmDialog.ask(uio.get("gui"), question, slug):
					pmsg = "\n\nAttention! Structure is updated with loaded data, matching sections overwritten."
				else:
					return catch_message("Structure is not empty. Doing nothing...")

			tempstructure = structure.copy()
			structure.clear()
			structure.update(sorts(injds(load_json(file), tempstructure)))
			catch_message(f'Structure is loaded from file: {os.path.basename(file)}' + pmsg)
	except Exception as e:
		catch_error(e)
	finally:
		if file:
			set_param("structure", "last_path", os.path.dirname(file))

def on_savestructure(spath = None):
	if not spath:
		spath = set_path("structure")
	try:
		if not is_empty_structure():
			catch_message(save_json(spath))
		else:
			catch_message("Structure is empty. Nothing to save.")
	except Exception as e:
		catch_error(e)

def on_savebbcode(spath = None):
	if not spath:
		spath = set_path("bbcode")
	try:
		if bbcode:
			catch_message(save_bbcode(spath))
		else:
			catch_message("BBCode is not formed. Nothing to save.")
	except Exception as e:
		catch_error(e)

def on_makebbcode():
	try:
		make_bbcode(*set_bbcode())
	except Exception as e:
		catch_error(e)

def on_printbbcode():
	try:
		if bbcode:
			update_output(bbcode.get("code"))
			catch_message("Printed BBCode to output console.")
		else:
			catch_message("BBCode is not formed. Nothing to print.")
	except Exception as e:
		catch_error(e)

def on_reuploader():
	ReuploaderDialog()

@register
def on_custom_size():
	try:
		CustomDialog()
	except Exception as e:
		catch_error(e)

def on_settings():
	try:
		SettingsDialog()
	except Exception as e:
		catch_error(e)

def on_fields():
	pass
	#FieldsDialog()

def on_transmeta():
	TransmetaDialog()



# Лаунчеры
@register
def reupload_launcher(dlinks: list):
	try:
		threading.Thread(target = lambda: reupload(dlinks), daemon = True).start()
	except Exception as e:
		catch_error(e)

@register
def transmeta_launcher(*args):
	try:
		threading.Thread(target = lambda: transmeta_run(*args), daemon = True).start()
	except Exception as e:
		catch_error(e)



### Функции обновления интерфейса ###
def update_info(msg):
	timestamp = time.strftime("%H:%M:%S %d.%m.%Y")
	uio["info"].insert("1.0", f'[{timestamp}]\n{msg}\n\n' if uio.get("fmsg") else f'[{timestamp}]\n{msg}')
	uio["fmsg"] = True

def update_output(m):
	uio["out"].delete("1.0", "end")
	uio["out"].insert("1.0", str(m))

def update_progressbar():
	cf = uio["pbar"].cget("value")
	cs = uio["pbar"].cget("style")
	ct = uio["pbarfrm"].itemcget(uio["pbartxt"], "text")
	nf = config.progress["fill"]
	ns = config.progress["style"]
	nt = config.progress["text"]
	if cf != nf:
		uio["pbar"].configure(value=nf)
	if cs != ns:
		uio["pbar"].configure(style=ns)
	if ct != nt:
		uio["pbarfrm"].itemconfig(uio["pbartxt"], text=nt)

def disable_controls():
	uio["enable_controls"] = False
	for e in uio.get("controls"):
		uio.get(e).config(state="disabled")

def enable_controls():
	uio["enable_controls"] = True
	for e in uio.get("controls"):
		uio.get(e).config(state="normal")



### Функции автоматизации ###
def main(path):
	try:
		set_autoclean()

		uio["task.name"] = "directory parsing"
		uio["task.time"] = 10
		uio["task.done"] = False
		uio["task.good"] = False
		parse_directory(path)
		logger.debug("Started processing directory structure.")
		threading.Thread(target=lambda: task_timeout(uio["task.name"], uio["task.time"]), daemon=True).start()
		while not uio["task.done"]:
			time.sleep(0.1)
		if not uio["task.good"]:
			raise Exception(f'Error in task: {uio["task.name"]}')

		uio["task.name"] = "metadata collecting"
		uio["task.time"] = 10
		uio["task.done"] = False
		uio["task.good"] = False
		args, kwargs = set_metadata()
		collect_metadata(*args, **kwargs)
		logger.debug("Started collecting metadata from structure.")
		threading.Thread(target=lambda: task_timeout(uio["task.name"], uio["task.time"]), daemon=True).start()
		while not uio["task.done"]:
			time.sleep(0.1)
		if not uio["task.good"]:
			raise Exception(f'Error in task: {uio["task.name"]}')

		uio["task.name"] = "covers uploading"
		uio["task.time"] = 40
		uio["task.done"] = False
		uio["task.good"] = False
		args, kwargs = set_uploader("covers")
		upload_images(*args, **kwargs)
		logger.debug("Started uploading covers from structure.")
		threading.Thread(target=lambda: task_timeout(uio["task.name"], uio["task.time"]), daemon=True).start()
		while not uio["task.done"]:
			time.sleep(0.1)
		if not uio["task.good"]:
			raise Exception(f'Error in task: {uio["task.name"]}')

		if any(sp for sp in extvl(structure, "specs")):
			uio["task.name"] = "spectrums uploading"
			uio["task.time"] = 60
			uio["task.done"] = False
			uio["task.good"] = False
			args, kwargs = set_uploader("specs")
			upload_images(*args, **kwargs)
			logger.debug("Started uploading spectrums from structure.")
			threading.Thread(target=lambda: task_timeout(uio["task.name"], uio["task.time"]), daemon=True).start()
			while not uio["task.done"]:
				time.sleep(0.1)
			if not uio["task.good"]:
				raise Exception(f'Error in task: {uio["task.name"]}')

		if any(aw for aw in extvl(structure, "artwork")):
			uio["task.name"] = "artwork uploading"
			uio["task.time"] = 60
			uio["task.done"] = False
			uio["task.good"] = False
			args, kwargs = set_uploader("artwork")
			upload_images(*args, **kwargs)
			logger.debug("Started uploading artwork from structure.")
			threading.Thread(target=lambda: task_timeout(uio["task.name"], uio["task.time"]), daemon=True).start()
			while not uio["task.done"]:
				time.sleep(0.1)
			if not uio["task.good"]:
				raise Exception(f'Error in task: {uio["task.name"]}')

		uio["task.name"] = "bbcode forming"
		uio["task.time"] = 10
		uio["task.done"] = False
		uio["task.good"] = False
		make_bbcode(*set_bbcode())
		logger.debug("Started forming BBCode from structure.")
		threading.Thread(target=lambda: task_timeout(uio["task.name"], uio["task.time"]), daemon=True).start()
		while not uio["task.done"]:
			time.sleep(0.1)
		if not uio["task.good"]:
			raise Exception(f'Error in task: {uio["task.name"]}')

		if uio.get("gui"):
			on_printbbcode()
		logger.debug("Saving BBCode to file...")
	except Exception as e:
		catch_error(e)
	finally:
		set_autosave()
		uio["task.name"] = None
		uio["task.time"] = None
		uio["task.done"] = None
		uio["task.good"] = None

def image(paths):
	try:
		set_autoclean()

		uio["task.name"] = "directory parsing"
		uio["task.time"] = 10
		uio["task.done"] = False
		uio["task.good"] = False
		parse_images(paths)
		logger.debug("Started processing images list.")
		threading.Thread(target=lambda: task_timeout(uio["task.name"], uio["task.time"]), daemon=True).start()
		while not uio["task.done"]:
			time.sleep(0.1)
		if not uio["task.good"]:
			raise Exception(f'Error in task: {uio["task.name"]}')

		uio["task.name"] = "images uploading"
		uio["task.time"] = 50
		uio["task.done"] = False
		uio["task.good"] = False
		args, kwargs = set_uploader("images")
		upload_images(*args, **kwargs)
		logger.debug("Started uploading images list.")
		threading.Thread(target=lambda: task_timeout(uio["task.name"], uio["task.time"]), daemon=True).start()
		while not uio["task.done"]:
			time.sleep(0.1)
		if not uio["task.good"]:
			raise Exception(f'Error in task: {uio["task.name"]}')

		images = [img for img in extvl(structure, "images")]
		imgtxt = "\n".join(images)
		if uio.get("gui"):
			catch_message("Image links sent to the output.")
			update_output(imgtxt)
		else:
			catch_message(f'List of uploaded images:\n{imgtxt}')
		logger.debug("Uploaded images listed.")
	except Exception as e:
		catch_error(e)
	finally:
		uio["task.name"] = None
		uio["task.time"] = None
		uio["task.done"] = None
		uio["task.good"] = None
		if uio.get("dropzone.busy"):
			sback()
			uio["dropzone.busy"] = False
			uio.get("dropzone").config(bg=uio["gui.dfbg"])
		else:
			set_autosave()

def reupload(dlinks):
	try:
		sback()
		
		uio["task.name"] = "images downloading"
		uio["task.time"] = 50
		uio["task.done"] = False
		uio["task.good"] = False
		args, kwargs = set_downloader(dlinks, True)
		spath = kwargs.get("spath")
		clean = kwargs.get("clean")
		download_images(*args, **kwargs)
		logger.debug("Started downloading images list.")
		threading.Thread(target=lambda: task_timeout(uio["task.name"], uio["task.time"]), daemon=True).start()
		while not uio["task.done"]:
			time.sleep(0.1)
		if not uio["task.good"]:
			raise Exception(f'Error in task: {uio["task.name"]}')
		
		uio["task.name"] = "images uploading"
		uio["task.time"] = 50
		uio["task.done"] = False
		uio["task.good"] = False
		args, kwargs = set_uploader("images")
		upload_images(*args, **kwargs)
		logger.debug("Started uploading images list.")
		threading.Thread(target=lambda: task_timeout(uio["task.name"], uio["task.time"]), daemon=True).start()
		while not uio["task.done"]:
			time.sleep(0.1)
		if not uio["task.good"]:
			raise Exception(f'Error in task: {uio["task.name"]}')

		output = next(iter(extnd(structure, "images"))).get("images")
		imgtxt = "\n".join(output)
		if uio.get("gui"):
			catch_message("Reuploaded image links sent to the output.")
			update_output(imgtxt)
		else:
			catch_message(f'List of reuploaded images:\n{imgtxt}')
		logger.debug("Reuploaded images listed.")
	except Exception as e:
		catch_error(e)
	finally:
		uio["task.name"] = None
		uio["task.time"] = None
		uio["task.done"] = None
		uio["task.good"] = None
		sback()
		if os.path.exists(spath) and clean:
			try:
				sdfp(spath)
			except Exception as e:
				catch_error(e)

def transmeta_run(*args):
	try:
		uio["task.name"] = "metadata transfer"
		uio["task.time"] = 50
		uio["task.done"] = False
		uio["task.good"] = False
		transfer_image_metadata(*args)
		threading.Thread(target=lambda: task_timeout(uio["task.name"], uio["task.time"]), daemon=True).start()
		while not uio["task.done"]:
			time.sleep(0.1)
		if not uio["task.good"]:
			raise Exception(f'Error in task: {uio["task.name"]}')
		
		errors = False
		task = False
		while ev := Event.get("transmeta"):
			h, m, *_ = ev
			if h == "meta error":
				errors = True
			if h == "task":
				task = m
		if task:
			if not errors:
				messagebox.showinfo(title="Transmeta", message="Metadata successfully transferred")
			else:
				messagebox.showwarning(title="Transmeta", message="Metadata successfully transferred, but there were errors (see log)")
		else:
			messagebox.showerror(title="Transmeta", message="Metadata transfer failed (see log)")
	except Exception as e:
		catch_error(e)
	finally:
		uio["task.name"] = None
		uio["task.time"] = None
		uio["task.done"] = None
		uio["task.good"] = None



### Вспомогательные функции ###
def get_path():
	try:
		p = fix_path(uio["epath"].get(), True)
		uio["epath"].delete(0, "end")
		uio["epath"].insert(0, p)
		return p
	except Exception as e:
		raise ValueError("Getpath") from e

@register
def fix_path(p, resolve = False):
	try:
		p = os.path.normpath(p)
		while any(p.startswith(sym) or p.endswith(sym) for sym in config.path_edge if not p.endswith(":\\")):
			for sym in config.path_edge:
				p = p.strip(sym).strip()
			if not p:
				return ""
		while not os.path.exists(p):
			if not resolve:
				return ""
			up = os.path.dirname(p)
			if p != up:
				p = up
			else:
				return ""
		if win_aware:
			return win32api.GetLongPathName(p)
		return os.abspath(p)
	except Exception as e:
		raise ValueError("Fixpath") from e

def create_lock():
	try:
		with open(config.lock_file, "w", encoding="utf-8") as f:
			f.write(str(os.getpid()))
	except Exception as e:
		raise PermissionError from e

def remove_lock():
	try:
		if os.path.isfile(config.lock_file):
			os.remove(config.lock_file)
	except Exception as e:
		raise PermissionError from e

def is_instance_running():
	try:
		if not os.path.isfile(config.lock_file):
			return False
		with open(config.lock_file, "r", encoding="utf-8") as f:
			pid = int(f.read().strip())
		return psutil.pid_exists(pid)
	except Exception as e:
		raise PermissionError from e

def is_empty_structure():
	if not structure:
		return True
	elif not isinstance(structure, dict):
		raise IndexError("Structure is invalid. Processing impossible.")

def catch_message(message):
	if not message:
		return
	logger.info(str(message))
	if uio.get("gui"):
		update_info(str(message))

def catch_error(excerpts):
	mess = []
	seen = set()
	depth = 0
	max_depth = 20  # защита от бесконечных циклов
	while excerpts and depth < max_depth:
		text = str(excerpts).strip()
		typename = type(excerpts).__name__
		# Пропускаем Exception() без сообщения
		if not text and typename == "Exception":
			excerpts = getattr(excerpts, '__cause__', None)
			depth += 1
			continue
		error_msg = text if text else repr(excerpts)
		signature = (typename, error_msg)
		if signature not in seen:
			seen.add(signature)
			mess.append(f'{typename}: {error_msg}')
		excerpts = getattr(excerpts, '__cause__', None)
		depth += 1
	if mess:
		full_msg = " <- ".join(mess)
		logger.error(full_msg)
		if uio.get("gui"):
			update_info(full_msg)

def task_timeout(tn, lm):
	try:
		lv = 0
		st = time.time()
		while tn == uio["task.name"]:
			if lv != config.progress["fill"]:
				st = time.time()
				lv = config.progress["fill"]
			elif time.time() - st > lm:
				raise TimeoutError(f'Timeout of task {tn}.')
			time.sleep(1)
	except Exception as e:
		catch_error(e)

def svconv(src):

	def rv(v):
		if isinstance(v, str) and v.isdigit():
			return int(v)
		return v

	if not isinstance(src, dict):
		raise ValueError(f'Input dict is malformed.')
	dst = {}
	for k, v in src.items():
		if isinstance(v, StringVar):
			dst[k] = rv(v.get())
		elif isinstance(v, (str, int)):
			dst[k] = StringVar(master=uio.get("gui"), value=v)
		else:
			raise ValueError(f'SVCONV: Input value of {k} is malformed.')
	return dst



### Функции установки параметров ###
def set_autoclean():
	try:
		set_param("radios", "", svconv(uio.get("radios")))
		autosc = True if get_param("radios", "structure_autoclean") == "on" else False
		if autosc:
			structure.clear()
	except Exception as e:
		raise Exception from e

def set_autosave():
	try:
		set_param("radios", "", svconv(uio.get("radios")))
		autost = True if get_param("radios", "structure_autosave") == "on" else False
		autobb = True if get_param("radios", "bbcode_autosave") == "on" else False
		if autost:
			on_savestructure()
		if autobb and uio.get("task.good"):
			on_savebbcode()
	except Exception as e:
		raise Exception from e

def set_metadata():
	try:
		set_param("radios", "", svconv(uio.get("radios")))
		cc = True if get_param("radios", "cue_control") == "on" else False
		nc = True if get_param("radios", "numbering_control") == "on" else False
		pc = True if get_param("radios", "parsing_control") == "on" else False
		gm = {
			"country": uio.get("scb.country").get_value(),
			"format": uio.get("scb.format").get_value(),
			"source": uio.get("scb.source").get_value()
		}
		return (gm, cc, nc, pc), {"prs_control": pc}
	except Exception as e:
		raise Exception from e

def set_downloader(links, rumode = False):
	try:
		set_param("radios", "", svconv(uio.get("radios")))
		ts = time.strftime("%Y%m%d%H%M%S")
		spath = os.path.join(set_path("downloader"), config.downloader_subdir, f'session_{ts}')
		autodc = True if get_param("radios", "reuploader_autoclean") == "on" and rumode else False
		rugap = True if get_param("radios", "reupload_getapic") == "on" else False
		return (spath, links, rugap), {"spath": spath, "links": links, "clean": autodc}
	except Exception as e:
		raise Exception from e

def set_uploader(section):
	try:
		set_param("radios", "", svconv(uio.get("radios")))
		ts = (r := config.resize_presets.get(get_param("radios", "target_size"))) and (r() if callable(r) else r)
		uf = get_param("radios", "upload_format")
		jq = get_param("uploader", "jpeg_quality")
		pc = get_param("uploader", "png_compression")
		pf = get_param("radios", "prefilter")
		ps = get_param("uploader", "preview_size")
		lt = get_param("radios", "link_type")
		if section == "covers":
			ts, uf, jq, _, ps, lt = config.cover_cfg # пользовательский префильтр
		elif section == "specs":
			ts, uf, jq, pf, ps, lt = config.specs_cfg
		elif section == "artwork":
			ts, uf, jq, _, ps, lt = config.artwk_cfg # пользовательский префильтр
		return (section, ts, uf, jq, pc, pf, ps, lt), {"section": section}
	except Exception as e:
		raise Exception from e

def set_bbcode():
	try:
		set_param("radios", "", svconv(uio.get("radios")))
		mode = get_param("radios", "individual_mode")
		return (mode,)
	except Exception as e:
		raise Exception from e

def set_path(obj):
	try:
		set_param("radios", "", svconv(uio.get("radios")))
		dp = config.save_path #default
		sp = get_param("radios", f'{obj}_savepath')
		cu = get_param(obj, "save_path")
		if sp == "work_path":
			return get_path()
		elif sp == "temp_path":
			return tempfile.gettempdir()
		elif sp == "custom" and cu:
			return cu
		else:
			return dp
	except Exception as e:
		raise Exception from e



### Функции вызова обработчиков ###
def run_async_task(coroutine_func, *args, postprocess=None):

	async def asyncrun():
		try:
			if uio.get("gui"):
				disable_controls()
			output = await coroutine_func(*args)
			uio["task.good"] = True
			output = postprocess(output) if postprocess else output
			catch_message(output)
		except Exception as e:
			catch_error(e)
		finally:
			if uio.get("gui"):
				enable_controls()
			uio["task.done"] = True
			logger.debug("Флаг завершения установлен.")

	try:
		threading.Thread(target=lambda: asyncio.run(asyncrun()), daemon=True).start()
		logger.debug("Запускаем асинхронную функцию обработки в отдельном потоке.")
	except Exception as e:
		catch_error(e)

def parse_directory(path):
	pmsg=""
	try:
		if not path:
			uio["task.done"] = True
			raise ValueError("File parser: Path is not specified.")
		if not os.path.isdir(path):
			uio["task.done"] = True
			raise ValueError("File parser: Specified path is not directory.")
		if not is_empty_structure():
			question = "Structure is not empty. Overwrite?"
			slug = "structure_overwrite"
			if ConfirmDialog.ask(uio.get("gui"), question, slug):
				pmsg = "\n\nAttention! Structure is updated with newly collected data, matching sections overwritten."
			else:
				uio["task.done"] = True
				raise Exception("File parser: Structure is not empty. Doing nothing...")
		upath = os.path.dirname(path)
		if upath == path:
			question = "Working path is partition’s root. Are you sure?"
			slug = "partition_root"
			if not ConfirmDialog.ask(uio.get("gui"), question, slug):
				uio["task.done"] = True
				raise Exception("File parser: Working path is partition’s root. Parsing denied.")

		run_async_task(functions.collect_structure, path, postprocess=lambda omsg: omsg + pmsg)
		logger.debug("Запущена функция сбора структуры файлов.")
	except Exception as e:
		catch_error(e)

def parse_images(paths):
	pmsg=""
	try:
		if not is_empty_structure():
			question = "Structure is not empty. Overwrite?"
			slug = "structure_overwrite"
			if ConfirmDialog.ask(uio.get("gui"), question, slug):
				pmsg = "\n\nAttention! Structure is updated with newly collected data, matching sections overwritten."
			else:
				uio["task.done"] = True
				raise Exception("Image parser: Structure is not empty. Doing nothing...")
		for path in paths:
			if not os.path.exists(path):
				uio["task.done"] = True
				raise ValueError("Image parser: Specified path doesn’t exist.")
			if os.path.isfile(path):
				continue
			upath = os.path.dirname(path)
			if upath == path:
				question = "Working path is partition’s root. Are you sure?"
				slug = "partition_root"
				if not ConfirmDialog.ask(uio.get("gui"), question, slug):
					uio["task.done"] = True
					raise Exception("Image parser: Working path is partition’s root. Parsing denied.")

		run_async_task(functions.collect_image_structure, paths, postprocess=lambda omsg: omsg + pmsg)
		logger.debug("Запущена функция сбора обложек по указанным путям.")
	except Exception as e:
		catch_error(e)

def download_images(*args, **kwargs):
	ipaths = kwargs.get("links")
	try:
		if any(i for i in ipaths if not i.startswith("http")):
			raise ValueError(f'Downloader error: links list contains malformed urls.')
		catch_message(f'Downloading links...')
		run_async_task(functions.downloader, *args)
		logger.debug("Запущена функция скачивания изображений.")
	except Exception as e:
		catch_error(e)

def upload_images(*args, **kwargs):
	section = kwargs.get("section")
	try:
		if is_empty_structure():
			uio["task.done"] = True
			return catch_message("Uploader: Structure is empty. Nothing to upload.")
		ipaths = extvl(structure, section)
		if not ipaths:
			uio["task.done"] = True
			return catch_message(f'Uploader: Section [{section}] in structure is empty. Nothing to upload.')
		elif not any(i for i in ipaths if not any(i.startswith(r) for r in config.remote_img)):
			uio["task.done"] = True
			uio["task.good"] = True
			return catch_message(f'Uploader: All images in section [{section}] are already uploaded to image hosting.')

		catch_message(f'Uploading {section}...')
		run_async_task(functions.uploader, *args)
		logger.debug("Запущена функция залива изображений на хостинг.")
	except Exception as e:
		catch_error(e)

def collect_metadata(*args, **kwargs):
	pmsg=""
	try:
		if is_empty_structure():
			uio["task.done"] = True
			return catch_message("Structure is empty. Nothing to work with.")
		if not any(v for v in extvl(structure, "audio")):
			uio["task.done"] = True
			return catch_message("Structure has no audiofiles. Nothing to work with.")
		nodes = extnd(structure, "audio")
		if not any(not n.get("parsed") == 1 for n in nodes) and kwargs.get("prs_control"):
			uio["task.done"] = True
			uio["task.good"] = True
			return catch_message("Metadata for all releases is already parsed.")
		if any(v for v in extvl(structure, "metadata")):
			question = "Structure already has metadata. Update?"
			slug = "metadata_overwrite"
			if ConfirmDialog.ask(uio.get("gui"), question, slug):
				pmsg = "\n\nAttention! Previously collected metadata updated."
			else:
				uio["task.done"] = True
				return catch_message("Structure already has metadata. Doing nothing...")

		catch_message("Collecting metadata...")
		run_async_task(functions.collect_meta_async, *args, postprocess=lambda omsg: omsg + pmsg)
		logger.debug("Запущена функция сбора метаданных.")
	except Exception as e:
		catch_error(e)

def make_bbcode(*args):
	pmsg=""
	try:
		if is_empty_structure():
			uio["task.done"] = True
			return catch_message("Structure is empty. Nothing to work with.")
		if not any(v for v in extvl(structure, "metadata")):
			uio["task.done"] = True
			return catch_message("Structure has no metadata. Collect metadata first.")
		if any(m for m in extnd(structure, "audio") if "metadata" not in m):
			uio["task.done"] = True
			return catch_message("Structure has missing metadata in audio sections. Collect metadata first.")
		if bbcode:
			question = "BBCode is already formed. Overwrite?"
			slug = "bbcode_overwrite"
			if ConfirmDialog.ask(uio.get("gui"), question, slug):
				bbcode.clear()
				pmsg = "\n\nAttention! Previously formed BBCode overwritten."
			else:
				uio["task.done"] = True
				return catch_message("BBCode is already formed. Doing nothing...")

		catch_message("Making BBCode...")
		run_async_task(functions.template_fill_bbcode, *args, postprocess=lambda omsg: omsg + pmsg)
		logger.debug("Запущена функция формирования кода публикации.")
	except Exception as e:
		catch_error(e)

def transfer_image_metadata(*args):
	try:
		run_async_task(transmeta.transfer_metadata, *args)
	except Exception as e:
		catch_error(e)


# --- Точка входа ---
if __name__ == '__main__':
	init_launcher()

### Консольный режим (отключен) ###
	#if len(sys.argv) == 1:
	#	init_launcher()
	#else:
	#	parser = argparse.ArgumentParser(
	#		prog=gettitle(),
	#		usage="ntparser [arguments] [path], use -h for help",
	#		description=config.about,
	#		epilog=" • ".join(config.epilog.split("\n")),
	#		add_help=False)
	#
	#	parser.add_argument("path", help="input album or collection path", nargs='*')
	#	parser.add_argument("-i", metavar="paths", help="upload image(s) recursively in specified paths", nargs='*')
	#	parser.add_argument("-v", action="version", version='%(prog)s', help="show program version")
	#	parser.add_argument("-h", action="help", help="show this help")
	#
	#	args = parser.parse_args()
	#
	#	def reconstruct_paths(parts):
	#		paths = []
	#		current = []
	#		for part in parts:
	#			if os.path.isabs(part) or (len(part) >= 2 and part[0] in ('/', '\\')):
	#				if current:
	#					paths.append(os.path.abspath(' '.join(current).strip("/\\")))
	#					current = []
	#			current.append(part)
	#		if current:
	#			paths.append(os.path.abspath(' '.join(current).strip("/\\")))
	#		return sorted(set(paths), key=nsort)
	#
	#	if args.path:
	#		paths = reconstruct_paths(args.path)
	#		for path in paths:
	#			if os.path.exists(path):
	#				main(path)
	#				break
	#			else:
	#				print("Specified path doesn’t exist or incorrect.")
	#		else:
	#			print("No correct paths specified.")
	#			sys.exit()
	#	elif args.i:
	#		paths = reconstruct_paths(args.i)
	#		for path in paths.copy():
	#			if os.path.exists(path):
	#				continue
	#			else:
	#				paths.remove(path)
	#				print(f'Specified path {path} is incorrect.')
	#		if paths:
	#			image(paths)
	#		else:
	#			print("No correct paths specified.")
	#			sys.exit()
	#	else:
	#		sys.exit()
