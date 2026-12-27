import time, ctypes
import tkinter as tk
from tkinter import ttk, Toplevel, BooleanVar, StringVar, IntVar, DoubleVar, font, Label, Entry, Button, Listbox, Scale, Text, Menu, Frame, Canvas, messagebox
from tkinterdnd2 import DND_FILES
#local
import config
from config import uio, logger, get_param, set_param, chnrm

# global functions #
def self_center(a, w, h):
	p = uio.get("gui")
	p.update_idletasks()
	a.update_idletasks()
	px = p.winfo_rootx()
	py = p.winfo_rooty()
	pw = p.winfo_width()
	ph = p.winfo_height()
	x = px + (pw // 2) - (w // 2)
	y = py + (ph // 2) - (h // 2)
	return x, y

def cascade_place(a, c, m):
	p = a.winfo_toplevel()
	p.update_idletasks()
	a.update_idletasks()
	c.update_idletasks()
	ax = a.winfo_rootx()
	ay = a.winfo_rooty()
	aw = a.winfo_width()
	ah = a.winfo_height()
	px = p.winfo_rootx()
	py = p.winfo_rooty()
	rx = ax - px
	ry = ay - py
	x = rx
	y = ry + ah
	c.update_idletasks()
	dw = c.winfo_reqwidth() or c.winfo_width() or 200
	dh = c.winfo_reqheight() or c.winfo_height() or 100
	sw = p.winfo_screenwidth()
	sh = p.winfo_screenheight()
	if x + dw > sw:
		x = max(0, sw - dw)
	if y + dh > sh:
		y = max(0, rel_y - dh)
	if m == "right_root":
		x = rx + aw - dw
	elif m == "submenu_right":
		x = rx + aw
		y = ry
	elif m == "submenu_left":
		x = rx + aw - dw
		y = ry
	return int(x), int(y)

def bind_release(i, cmd):
	def on_press(_):
		i._pressed = True
	def on_release(e):
		if getattr(i, "_pressed", False):
			if 0 <= e.x < i.winfo_width() and 0 <= e.y < i.winfo_height():
				cmd()
		i._pressed = False
	i.bind("<ButtonPress-1>", on_press)
	i.bind("<ButtonRelease-1>", on_release)



# helpers #
class HoverGuard:
	def __init__(self):
		self.master = uio.get("gui")
		self.interval = 100 # update freq
		self.active_chain = [] # list of (sector, cascade)
		self.zones = set()
		self._running = False

	def set_root(self, root_sector):
		self._hide_all()
		self.active_chain.clear()
		self.zones.clear()
		self.zones.add(root_sector)

	def attach(self, sector, cascade, level):
		# cut tail beyond level
		for i in range(len(self.active_chain)-1, level-1, -1):
			old_sector, old_cascade = self.active_chain[i]
			self._forget_zone(old_sector, old_cascade)
			self.active_chain.pop()
		# register level
		self.active_chain.append((sector, cascade))
		self.zones.add(sector)
		self.zones.add(cascade)

	def level_of(self, sector):
		for idx, (s, _) in enumerate(self.active_chain):
			if s is sector:
				return idx
		# if not found, consider it as level -1 (parent not in chain yet)
		return len(self.active_chain) - 1

	def start(self):
		if not self._running:
			self._running = True
			self.master.after(self.interval, self._tick)

	def close(self):
		self._hide_all()
		self.active_chain.clear()
		self.zones.clear()
		self._running = False

	def _tick(self):
		x, y = self.master.winfo_pointerx(), self.master.winfo_pointery()
		w = self.master.winfo_containing(x, y)
		if not self._in_any_zone(w):
			self._hide_all()
			self.active_chain.clear()
			self.zones.clear()
			self._running = False
			return
		self.master.after(self.interval, self._tick)

	def _in_any_zone(self, widget):
		def is_inside(w, container):
			while w:
				if w is container:
					return True
				w = w.master
			return False
		return widget is not None and any(is_inside(widget, z) for z in list(self.zones))

	def _forget_zone(self, sector, cascade):
		self.zones.discard(sector)
		self.zones.discard(cascade)
		try:
			cascade.place_forget()
			cascade.destroy()
		except Exception:
			pass

	def _hide_all(self):
		for sector, cascade in self.active_chain:
			try:
				cascade.place_forget()
				cascade.destroy()
			except Exception:
				pass

class Hotkey:
	base_symbols = [
		# Буквы
		"a", "b", "c", "d", "e", "f", "g", "h", "i", "j", "k", "l", "m", 
		"n", "o", "p", "q", "r", "s", "t", "u", "v", "w", "x", "y", "z",
		# Цифры
		"0", "1", "2", "3", "4", "5", "6", "7", "8", "9",
		# Знаки препинания (используем их стандартные латинские keysym)
		"minus", "equal", "grave", "backslash", "slash", 
		"comma", "period", "semicolon", "apostrophe", 
		"bracketleft", "bracketright"
    ]
	canonical = {
		# --- Модификаторы ---
		"Control": {"ctrl", "control", "control_l", "control_r"}, "Shift": {"shift", "shift_l", "shift_r"},
		"Alt": {"alt", "alt_l", "alt_r"}, "Super": {"win", "win_l", "win_r", "super", "super_l", "super_r"},
		"Scroll_Lock": {"scroll", "scroll_lock", "hyper", "hyper_l", "hyper_r", "meta", "meta_l", "meta_r"},
		"Caps_Lock": {"caps", "caps_lock"}, "Num_Lock": {"num", "num_lock"},
		# --- Основные клавиши ---
		"Escape": {"esc", "escape"}, "Return": {"enter", "return"},
		"Space": {"space", " "}, "BackSpace": {"backspace", "bksp"}, "Clear": {"clear"},
		"Insert": {"ins", "insert"}, "Delete": {"del", "delete"}, "Home": {"home", "hm"}, "End": {"end"},
		"Prior": {"pageup", "pgup", "prior"}, "Next": {"pagedown", "pgdn", "next"}, "App": {"menu", "app"},
		"Left": {"left"}, "Right": {"right"}, "Up": {"up"}, "Down": {"down"}, "Tab": {"tab"},
		# --- Print / SysRq ---
		"Print": {"printscreen", "printscr", "printsc", "prtsc", "print", "sysrq", "sys_req"},
		"Pause": {"pause", "break"},
		# --- Двойные клавиши ---
		"1": {"1", "!", "exclam"}, "2": {"2", "@", "at"}, "3": {"3", "#", "numbersign"},
		"4": {"4", "$", "dollar"}, "5": {"5", "%", "percent"}, "6": {"6", "^", "asciicircum"},
		"7": {"7", "&", "ampersand"}, "8": {"8", "*", "asterisk"}, "9": {"9", "(", "parenleft"},
		"0": {"0", ")", "parenright"}, "Grave": {"`", "~", "grave", "asciitilde"},
		"Minus": {"-", "_", "minus", "underscore"}, "Equal": {"=", "+", "plus", "equal"},
		"Backslash": {"\\", "|", "backslash", "bar"}, "Slash": {"/", "?", "slash", "question"},
		"Comma": {",", "<", "comma", "less"}, "Period": {".", ">", "dot", "period", "greater"},
		"Semicolon": {";", ":", "semicolon", "colon"}, "Apostrophe": {"'", '"', "apostrophe", "quotedbl"},
		"BracketLeft": {"[", "{", "bracketleft", "braceleft"},
		"BracketRight": {"]", "}", "bracketright", "braceright"},
		# --- Function keys ---
		**{f'F{i}': {f'f{i}'} for i in range(1, 25)}
	}
	mod_bits = {"shift": 0x1, "ctrl": 0x4, "alt": 0x20000}
	bit_mask = (0x2 | 0x8 | 0x20 | 0x40000)
	ignore_keys = ("ctrl", "alt", "shift", "super", "caps", "num", "scroll")
	
	def __init__(self, event, *keys):
		self.result = BooleanVar()
		self.event = event
		self.keys = keys
		self.event_combo = None
		self.keys_combos = None
		#print(f'Input: {self.event.keycode}, {self.event.keysym}, {self.event.state}, {self.keys}')
		try:	
			self.event_combo = self.from_event(self.event)
		except Exception as e:
			logger.error(f'Hotkey event: {e}')
		if not self.event_combo:
			return
		try:
			self.keys_combos = self.from_keys(self.keys)
		except Exception as e:
			logger.error(f'Hotkey keys: {e}')
		if not self.keys_combos:
			return
		#print(f'Output: {self.event_combo} vs {self.keys_combos}')
		self.result.set(any(self.event_combo == kc for kc in self.keys_combos))
	
	@classmethod
	def init_os_key_map(cls):
		root = uio.get("gui")
		syms = cls.base_symbols
		km = {}
		try:
			HKL_EN_US = 0x04090409
			user32 = ctypes.windll.user32
			curkbl = user32.GetKeyboardLayout(0)
			user32.ActivateKeyboardLayout(HKL_EN_US, 0)
		except Exception as e:
			logger.error(e)
		try:			
			for sym in syms:
				root.after(0, lambda s=sym: root.bind(f"<Key-{s}>", lambda e: km.setdefault(e.keycode, e.keysym)))
				root.after(0, lambda s=sym: root.event_generate(f'<Key-{s}>'))
				root.after(100, lambda s=sym: root.unbind(f'<Key-{s}>'))
		except Exception as e:
			logger.error(e)
		finally:
			set_param("session", "os_key_map", km)
			root.after(200, lambda l=curkbl: user32.ActivateKeyboardLayout(l, 0))
	
	@classmethod
	def match(cls, e, *keys):
		res = cls(e, *keys).result.get()
		return res
	
	@classmethod
	def base_combos(cls, e):
		w = e.widget
		if cls.match(e, "ctrl+c", "ctrl+ins"):
			w.event_generate("<<Copy>>")
		elif cls.match(e, "ctrl+v"):
			w.event_generate("<<Paste>>")
		elif cls.match(e, "ctrl+x"):
			w.event_generate("<<Cut>>")
		elif cls.match(e, "ctrl+z"):
			if hasattr(w, "undo"):
				w.undo()
		elif cls.match(e, "ctrl+y"):
			if hasattr(w, "redo"):
				w.redo()
		elif cls.match(e, "ctrl+w"):
			w.event_generate("<<Clear>>")
		elif cls.match(e, "ctrl+a"):
			if isinstance(w, Text):
				w.tag_add("sel", "1.0", "end-1c")
				w.mark_set("insert", "1.0")
				w.see("insert")
			if isinstance(w, Entry):
				w.select_range(0, 'end')
	
	def get_can(self, s):
		for can, sv in self.canonical.items():
			if s in sv:
				return can

	def get_chr(self, code):
		okm = get_param("session", "os_key_map")
		return okm.get(code)

	def from_event(self, event):
		try:
			sym = event.keysym.lower()
			key = self.get_can(sym)
			if not key:
				key = self.get_chr(event.keycode).upper() or sym
			for ikey in self.ignore_keys:
				if self.get_can(ikey) == key:
					return
			
			combo = set()
			st = event.state & ~self.bit_mask
			for mod, bit in self.mod_bits.items():
				if st & bit:
					combo.add(self.get_can(mod))
			combo.add(key)
			return combo
		except Exception as e:
			raise TypeError(f'From Event: {e}')

	def from_keys(self, keys):
		try:
			combos = set()
			for ks in keys:
				combo = set()
				for key in map(lambda m: m.strip().lower(), ks.split("+")):
					combo.add(self.get_can(key) or key.upper())
				combos.add(frozenset(combo))
			return combos
		except Exception as e:
			raise TypeError(f'From String: {e}')

class Event:
	_events = {}
	
	@classmethod
	def send(cls, key, *args):
		cls._events.setdefault(key, []).append(args)
	
	@classmethod
	def get(cls, key):
		if q := cls._events.get(key):
			e = q.pop(0)
			if not q:
				cls._events.pop(key, None)
			return e
	
	@classmethod
	def get_all(cls, key):
		if q := cls._events.pop(key, None):
			return q
		return []
	
	@classmethod
	def peek(cls, key):
		if q := cls._events.get(key):
			return q[0]
	
	@classmethod
	def has(cls, key):
		return bool(cls._events.get(key))
	
	@classmethod
	def clear(cls, key):
		cls._events.pop(key, None)



# objects #
class SmartEntry(Entry):
	undo_delay = 1.0
	def __init__(self, master, **kwargs):
		self.var = kwargs.pop("textvariable", StringVar())
		super().__init__(master, textvariable=self.var, **config.insert_args, **kwargs)
		self.undo_stack = [self.var.get()]
		self.redo_stack = []
		self._history_lock = False
		self._last_change = time.monotonic()
		self.var.trace_add("write", self._on_change)
		self.bind("<KeyPress>", self._on_key)
	
	def _on_key(self, e):
		if Hotkey.base_combos(e):
			return "break"
	
	def _on_change(self, *_):
		if self._history_lock:
			return
		value = self.var.get()
		now = time.monotonic()
		delta = now - self._last_change
		if delta > self.undo_delay:
			last = self.undo_stack[-1]
			if value != last:
				self.undo_stack.append(value)
				self.redo_stack.clear()
		else:
			if self.undo_stack:
				self.undo_stack[-1] = value
		self._last_change = now
	
	def _set_value(self, value):
		self._history_lock = True
		self.var.set(value)
		self._history_lock = False
	
	def undo(self):
		if len(self.undo_stack) < 2:
			return
		current = self.undo_stack.pop()
		self.redo_stack.append(current)
		value = self.undo_stack[-1]
		self._set_value(value)
	
	def redo(self):
		if not self.redo_stack:
			return
		value = self.redo_stack.pop()
		self.undo_stack.append(value)
		self._set_value(value)

class MText(Text):
	def __init__(self, parent, **kwargs):
		super().__init__(parent, font=uio.get("mfont"), **config.insert_args, **kwargs)
		self.bind("<Key>", self.on_key)
		self.bind("<Button-3>", self.show_menu)
		
		self.menu = Menu(self, tearoff=0)
		self.menu.add_command(label="Select All", command=self.on_select_all)
		self.menu.add_command(label="Copy Selected", command=self.on_copy)
		self.menu.add_command(label="Clear", command=self.on_clear)
	
	def show_menu(self, e):
		self.menu.tk_popup(e.x_root + 10, e.y_root - 25)
	
	def on_select_all(self):
		self.tag_add("sel", "1.0", "end-1c")
		self.mark_set("insert", "1.0")
		self.see("insert")
	
	def on_copy(self):
		self.event_generate("<<Copy>>")
		
	def on_clear(self):
		self.delete("1.0", "end")
		
	def on_key(self, e):
		if Hotkey.match(e, "ctrl+c", "ctrl+ins"):
			self.on_copy()
		if Hotkey.match(e, "ctrl+a"):
			self.on_select_all()
		if Hotkey.match(e, "left", "right", "up", "down", "hm", "end", "pgup", "pgdn", "bksp", "del", "esc"):
			return
		return "break"

class Dropzone(Frame):
	def __init__(self, parent, func):
		super().__init__(parent, width=50, height=50, relief="sunken", bd=2)
		self.drop_target_register(DND_FILES)
		self.dnd_bind('<<Drop>>', func)
		self.canvas = Canvas(self, width=40, height=40, highlightthickness=0)
		self.canvas.create_line(0, 20, 40, 20, fill="black", width=2)
		self.canvas.create_line(20, 0, 20, 40, fill="black", width=2)
		self.canvas.create_oval(3, 3, 36, 36, outline="black", width=2)
		self.canvas.place(relx=0.5, rely=0.5, anchor="center")

class MainMenu:
	def __init__(self, parent, title, items, right=False):
		self.parent = parent
		self.master = uio.get("gui")
		self.guard = uio.get("guard")
		self.title = title
		self.items = items
		self.dfbg = self.master.cget("bg")
		self.mode = "left_root" if not right else "right_root"
		if uio.get("enable_controls"):
			self.make_menu()
		
	# --- Menu build ---
	def make_menu(self):
		self.section = Label(self.parent, text=self.title, padx=10)
		self.section.pack(side="left")
		self.section.bind("<Enter>", lambda _, i=self.section: i.config(bg="lightblue"))
		self.section.bind("<Leave>", lambda _, i=self.section: i.config(bg=self.dfbg))
		bind_release(self.section, self.on_open_section)
	
	def on_open_section(self):
		if not self.guard._running:
			self.guard.set_root(self.section)
			self.show_cascade(self.section, self.items, self.mode)
		else:
			self.guard.close()
	
	# --- Cascade creation ---
	def show_cascade(self, anchor, items, mode, level=0):
		cascade = ttk.Frame(self.master, style="Cascade.TFrame", padding=config.menu_shadow.get(mode, (0,0,0,0)))

		for btn, cmd in items:
			if btn == "---":
				ttk.Frame(cascade, height=1, style="Separator.TFrame").pack(fill="x")
				continue

			# пункт с подкаскадом
			if ">>>" in btn:
				label = btn.replace(">>>", "▶").strip()
				item = Label(cascade, text=label, anchor="w", padx=10, bg=self.dfbg)
				item.pack(fill="x")
				submode = "submenu_left" if mode == "right_root" else "submenu_right"

				def on_enter_sub(subsect, subitems, submode, sublevel):
					subsect.config(bg="lightblue")
					self.show_cascade(subsect, subitems, submode, sublevel)

				def on_leave_sub(subsect):
					subsect.config(bg=self.dfbg)
					level = self.guard.level_of(subsect)
					x, y = self.master.winfo_pointerx(), self.master.winfo_pointery()
					w = self.master.winfo_containing(x, y)

				def is_inside(w, container):
					while w:
						if w is container:
							return True
						w = w.master
					return False

				for _, cascade in self.guard.active_chain[level:]:
					if w and (is_inside(w, subsect) or is_inside(w, cascade)):
						return
				for i in range(len(self.guard.active_chain)-1, level-1, -1):
					sector, cascade = self.guard.active_chain[i]
					self.guard._forget_zone(sector, cascade)
					self.guard.active_chain.pop()

				item.bind("<Enter>", lambda _, i=item, si=cmd, sm=submode, sl=level+1: on_enter_sub(i,si,sm,sl))
				item.bind("<Leave>", lambda _, i=item: on_leave_sub(i))
				continue

			# радиокнопка
			is_radio, label, group, value = self.parse_radio(btn)
			if is_radio:
				self.make_radio(cascade, label, group, value, cmd)
				continue

			# заголовок
			if not cmd:
				header = Label(cascade, text=btn, bg="lavender", anchor="w", padx=10)
				header.pack(fill="x")
				current = font.Font(font=header.cget("font"))
				bold = current.copy()
				bold.configure(weight="bold")
				header.config(font=bold)
				continue

			# обычный пункт
			item = Label(cascade, text=btn, anchor="w", padx=10, bg=self.dfbg)
			item.pack(fill="x")
			item.bind("<Enter>", lambda _, i=item: i.config(bg="lightblue"))
			item.bind("<Leave>", lambda _, i=item: i.config(bg=self.dfbg))
			bind_release(item, cmd)

		# позиционирование
		x, y = cascade_place(anchor, cascade, mode)
		cascade.place(x=x, y=y)

		# регистрация в guard
		self.guard.attach(anchor, cascade, level)
		self.guard.start()

		return cascade

	# --- Radio buttons parsing and placement ---
	def parse_radio(self, b):
		t = b.strip()
		if "<r:" not in t:
			return (False, t, None, None) # other element in radio-group
		label = t.split("<r:")[0].strip()
		inside = t.split("<r:")[1].split(">")[0].strip()
		parts = inside.split(":")
		param = parts[0]
		value = parts[1]
		return (True, label, param, value)

	def make_radio(self, parent, text, param, value, cmd):

		def on_select():
			if isinstance(cmd, tuple):
				cmd_name = cmd[0]
				args = cmd[1:]
				func = uio.get("functions").get(cmd_name)
				if callable(func):
					func(*args)
			else:
				func = uio.get("functions").get(cmd)
				if callable(func):
					func()

		rb = ttk.Radiobutton(
			parent,
			text=text,
			variable=uio.get("radios").get(param),
			value=value,
			style="Menu.TRadiobutton",
			command=on_select if cmd else None,
			padding=(10, 1)
		)
		rb.pack(anchor="w", fill="x")
		return rb

class SmartComboBox:
	MIN_ROWS = 4
	MAX_ROWS = 10

	def __init__(self, parent, title, strict=True, case=True):
		self.parent = parent
		self.title = title
		self.master = uio.get("gui")
		self.guard = uio.get("guard")
		self.values = []
		self.strict = strict
		self.case_insensitive = case
		self.init_value = ""
		self.jump_buffer = ""
		self.jump_time = 0
		self.dropdown = None
		self.listbox = None
		self._guard_action = None

		# objects
		self.main_frame = ttk.Frame(self.parent)
		self.caption = Label(self.main_frame, text=self.title)
		self.caption.pack(side="left", padx=(0,5))
		self.entry = SmartEntry(self.main_frame)
		self.entry.pack(side="left", fill="x")
		self.side_frame = ttk.Frame(self.main_frame, width=15, height=self.entry.winfo_reqheight())
		self.side_frame.pack(side="right", padx=(5,0))
		self.clear_btn = Button(self.side_frame, text="¤")
		self.clear_btn.place(relx=1, rely=0.49, anchor="e", width=15, height=15)

		# binds
		self.entry.bind("<Button-1>", self._on_entry_click)
		self.entry.bind("<KeyPress>", self._on_entry_key_press, add=True)
		self.entry.bind("<KeyRelease>", self._on_entry_key_release, add=True)
		self.clear_btn.configure(command=self._on_clear)

		logger.debug("[SCB] initialized")
		
	# ---------------- dropdown lifecycle ----------------

	def _dropdown_exists(self):
		return self.listbox and self.listbox.winfo_exists()

	def _destroy_dropdown(self):
		logger.debug("[SCB] _destroy_dropdown")
		if self.dropdown and self.dropdown.winfo_exists():
			try:
				self.dropdown.destroy()
			except Exception:
				pass
		self.dropdown = None
		self.listbox = None

	def _on_dropdown_destroy(self, event):
		logger.debug("[SCB] _on_dropdown_destroy")
		self.dropdown = None
		self.listbox = None
		self._confirm_or_cancel_on_guard_exit()

	def _create_dropdown(self):
		if self._dropdown_exists():
			return True

		self._destroy_dropdown()

		try:
			logger.debug("[SCB] _create_dropdown")
			main_width = self.main_frame.winfo_width() - self.caption.winfo_width() - 2
			self.dropdown = self.make_dropdown(self.master, self.entry)
			self.dropdown.place_configure(width=main_width)
			self.dropdown.bind("<Destroy>", self._on_dropdown_destroy)
		except Exception as e:
			logger.debug(f'[SCB] make_dropdown failed {e}')
			return False

		if not self.dropdown or not self.dropdown.winfo_exists():
			return False

		try:
			bg = ttk.Frame(self.dropdown, style="Dropdown.TFrame")
			bg.pack(fill="both")
			sb = ttk.Scrollbar(bg, orient="vertical")
			self.listbox = Listbox(
				bg,
				yscrollcommand=sb.set,
				borderwidth=0,
				highlightthickness=0,
				activestyle="none",
				exportselection=False
			)
			sb.config(command=self.listbox.yview)
			sb.pack(side="right", fill="y")
			self.listbox.pack(side="left", fill="both", padx=4, pady=2)

			# запрет edge-autoscroll (не ломает колесо и скроллбар)
			self.listbox.bind("<B1-Leave>", self._stop_autoscroll)
			bind_release(self.listbox, self._on_listbox_click)
			# listbox keyboard
			self.listbox.bind("<Key>", self._on_listbox_key)
			self._populate_listbox(self.values)
			# guard attach/start
			self.guard.attach(self.main_frame, self.dropdown, 0)
			self.guard.start()
		except Exception as e:
			logger.debug(f'[SCB] make_dropdown failed {e}')
			self._destroy_dropdown()
			return False
		return True

	# ---------------- show / hide ----------------

	def _hide_dropdown_by_sc(self, action="confirm"):
		self._guard_action = action
		logger.debug(f'[SCB] _hide_dropdown_by_sc → guard.close(): {action}')
		self.guard.close()

	# ---------------- helpers ----------------

	def make_dropdown(self, root, anchor, mode="left_root"):
		dropdown = ttk.Frame(root, style="Cascade.TFrame", padding=config.menu_shadow.get(mode, (0,0,0,0)))
		x, y = cascade_place(anchor, dropdown, mode)
		dropdown.place(x=x, y=y)
		return dropdown

	def sort_key(self, name: str):
		return chnrm(name).lower()

	def _populate_listbox(self, items):
		if not self._dropdown_exists():
			return
		self.listbox.delete(0, "end")
		items = sorted(items, key=self.sort_key)
		for it in items:
			self.listbox.insert("end", it)

		size = len(items)
		rows = self.MIN_ROWS if size < self.MIN_ROWS else (
			self.MAX_ROWS if size > self.MAX_ROWS else size
		)
		self.listbox.config(height=rows)

	def _on_clear(self):
		self.entry.delete(0, "end")
		self.init_value = ""
		if self._dropdown_exists():
			self._populate_listbox(self.values)

	# ---------- key / focus / selection ----------

	def _on_entry_click(self, event):
		logger.debug("[SCB] _on_entry_click")
		if uio.get("enable_controls"):
			self.entry.focus_set()
			self._create_dropdown()

	def _find_index_by_entry(self):
		if not self._dropdown_exists():
			return None
		text = self.entry.get().strip()
		if self.case_insensitive:
			t = text.lower()
			for i, v in enumerate(self.values):
				if v.lower() == t:
					return i
		else:
			for i, v in enumerate(self.values):
				if v == text:
					return i
		return None

	def _on_entry_key_press(self, e):
		if Hotkey.match(e, "down"):
			if self._dropdown_exists():
				self.listbox.focus_set()
				size = self.listbox.size()
				if size > 0:
					idx = self._find_index_by_entry()
					if idx is None:
						target = 0
					else:
						target = idx + 1
						if target >= size:
							target = size - 1
					self._select_index(target)
			return "break"

		if Hotkey.match(e, "up"):
			if self._dropdown_exists():
				self.listbox.focus_set()
				size = self.listbox.size()
				if size > 0:
					idx = self._find_index_by_entry()
					if idx is None:
						target = size - 1
					else:
						target = idx - 1
						if target < 0:
							target = 0
					self._select_index(target)
			return "break"

		if Hotkey.match(e, "esc"):
			# отмена правки → вернуть init_value
			self._hide_dropdown_by_sc(action="cancel")
			return "break"

		if Hotkey.match(e, "enter"):
			# подтверждение значения с strict/case
			self._hide_dropdown_by_sc(action="confirm")
			return "break"
		
	def _on_entry_key_release(self, e):
		ch = e.char
		if (ch and len(ch) == 1 and ch.isprintable()) or Hotkey.match(e, "bksp"):
			text = self.entry.get().strip()
			if text == "":
				if self._dropdown_exists():
					self._populate_listbox(self.values)
			else:
				self._apply_filter(text)

	def _current_selection(self):
		if not self._dropdown_exists():
			return None
		sel = self.listbox.curselection()
		return sel[0] if sel else None

	def _select_index(self, idx):
		if not self._dropdown_exists():
			return
		size = self.listbox.size()
		if idx < 0 or idx >= size:
			return
		self.listbox.selection_clear(0, "end")
		self.listbox.selection_set(idx)
		self.listbox.activate(idx)
		self.listbox.see(idx)
		try:
			val = self.listbox.get(idx)
		except Exception:
			pass

	def _on_listbox_click(self, event=None):
		idx = self._current_selection()
		if idx is not None:
			val = self.listbox.get(idx)
			self.entry.delete(0, "end")
			self.entry.insert(0, val)
			self._hide_dropdown_by_sc(action="confirm")

	# ---------- listbox keyboard ----------

	def _on_listbox_key(self, e):

		# --- ENTER → confirm ---
		if Hotkey.match(e, "enter"):
			idx = self._current_selection()
			if idx is not None:
				val = self.listbox.get(idx)
				self.entry.delete(0, "end")
				self.entry.insert(0, val)
			self._hide_dropdown_by_sc(action="confirm")
			return "break"
	
		# --- ESC → cancel ---
		if Hotkey.match(e, "esc"):
			self.entry.focus_set()
			return "break"
	
		# --- UP → wrap-around or move ---
		if Hotkey.match(e, "up"):
			cur = self.listbox.curselection()
			if not cur:
				return "break"
	
			idx  = cur[0]
			last = self.listbox.size() - 1
	
			if idx == 0:
				# wrap to last
				self.listbox.selection_clear(0, "end")
				self.listbox.selection_set(last)
				self.listbox.activate(last)
				self.listbox.see(last)
			else:
				new = idx - 1
				self.listbox.selection_clear(0, "end")
				self.listbox.selection_set(new)
				self.listbox.activate(new)
				self.listbox.see(new)
	
			return "break"
	
		# --- DOWN → wrap-around or move ---
		if Hotkey.match(e, "down"):
			cur = self.listbox.curselection()
			if not cur:
				return "break"
	
			idx  = cur[0]
			last = self.listbox.size() - 1
	
			if idx == last:
				# wrap to first
				self.listbox.selection_clear(0, "end")
				self.listbox.selection_set(0)
				self.listbox.activate(0)
				self.listbox.see(0)
			else:
				new = idx + 1
				self.listbox.selection_clear(0, "end")
				self.listbox.selection_set(new)
				self.listbox.activate(new)
				self.listbox.see(new)
	
			return "break"
	
		# --- JUMP SEARCH (letters, digits, printable chars) ---
		# Listbox получает char корректно, мы проверили отладкой
		ch = e.char
		if ch and len(ch) == 1 and ch.isprintable():
			self._jump_search(ch.lower())
			return "break"
	
		return None

	# ---------- confirm/cancel ----------

	def _confirm_or_cancel_on_guard_exit(self):
		val = self.entry.get().strip()
		action = self._guard_action or "confirm"
		self._guard_action = None
	
		# отмена (Esc на entry)
		if action == "cancel":
			self.entry.delete(0, "end")
			self.entry.insert(0, self.init_value)
			logger.debug(f'[SCB] cancel → rollback to init: {self.init_value}')
			self.entry.master.focus_set()
			return
	
		# подтверждение (Enter / клик)
		if self.strict:
			canonical = None
	
			if self.case_insensitive:
				t = val.lower()
				for v in self.values:
					if v.lower() == t:
						canonical = v
						break
			else:
				if val in self.values:
					canonical = val
	
			# нет полного совпадения → откат
			if canonical is None:
				self.entry.delete(0, "end")
				self.entry.insert(0, self.init_value)
				logger.debug("[SCB] strict mismatch rollback")
				self.entry.master.focus_set()
				return
	
			# есть совпадение → исправляем case на канонический вариант
			self.entry.delete(0, "end")
			self.entry.insert(0, canonical)
			val = canonical
	
		# обновляем last/init и снимаем фокус
		self.init_value = val
		logger.debug(f'[SCB] value confirmed: {val}')
		self.entry.master.focus_set()

	# ---------- filtering ----------

	def _apply_filter(self, pattern):
		p = pattern.lower() if self.case_insensitive else pattern
		filtered = [
			v for v in self.values
			if (v.lower().startswith(p) if self.case_insensitive else v.startswith(p))
		]
		if self._dropdown_exists():
			self._populate_listbox(filtered)

	# ---------- jump search ----------

	def _jump_search(self, char):
		now = int(time.time() * 1000)
		if now - self.jump_time < 500:
			self.jump_buffer += char
		else:
			self.jump_buffer = char
		self.jump_time = now

		buf = self.jump_buffer.lower() if self.case_insensitive else self.jump_buffer

		if not self._dropdown_exists():
			return

		for idx, v in enumerate(self.listbox.get(0, "end")):
			vv = v.lower() if self.case_insensitive else v
			if vv.startswith(buf):
				self._select_index(idx)
				return

	# ---------- edge-autoscroll block ----------

	def _stop_autoscroll(self, event):
		try:
			self.listbox.tk.call("tk::CancelRepeat")
		except Exception:
			pass
		return "break"

	# ---------- public API ----------
	
	def get_main(self):
		return self.main_frame
		
	def get_entry(self):
		return self.entry
	
	def get_clear_btn(self):
		return self.clear_btn
	
	def set_values(self, values: list):
		self.values = values

	def set_value(self, value: str):
		self.entry.delete(0, "end")
		self.entry.insert(0, value)

	def get_value(self):
		return self.entry.get().strip()



# dialogs #
class ConfirmDialog(Toplevel):
	def __init__(self, parent, question, slug):
		self.result = BooleanVar()
		self.parent = parent
		self.question = question
		self.slug = slug
		self.pre()

	def pre(self):
		if self.load(self.slug):
			return
		self.build()

	def build(self):
		self.remember = BooleanVar()
		super().__init__(self.parent)
		self.withdraw()
		self.title("Confirmation")
		self.iconbitmap(uio.get("ico"))
		w, h = 300, 120
		x, y = self_center(self, w, h)
		self.geometry(f'{w}x{h}+{x}+{y}')
		self.attributes("-toolwindow", True)
		self.resizable(False, False)
		self.protocol("WM_DELETE_WINDOW", self.close)
		self.bind_all("<Escape>", self.on_close)
		self.grab_set()

		ttk.Label(self, text=self.question, wraplength=280).pack(pady=10)
		self.remember_checkbox = ttk.Checkbutton(self, text="Remember choice", variable=self.remember)
		self.remember_checkbox.pack()
		btn_frame = ttk.Frame(self)
		btn_frame.pack(pady=10)
		ttk.Button(btn_frame, text="Yes", command=self.on_yes).pack(side="left", padx=10)
		ttk.Button(btn_frame, text="No", command=self.on_no).pack(side="right", padx=10)
		self.after(50, self.deiconify)
		self.parent.wait_variable(self.result)

	def on_yes(self):
		self.result.set(True)
		if self.remember.get():
			self.save(self.slug, True)
		self.unbind_all("<Escape>")
		self.grab_release()
		self.withdraw()

	def on_no(self):
		self.result.set(False)
		if self.remember.get():
			self.save(self.slug, False)
		self.unbind_all("<Escape>")
		self.grab_release()
		self.withdraw()
	
	def on_close(self):
		self.result.set(False)
		self.unbind_all("<Escape>")
		self.grab_release()
		self.withdraw()

	def load(self, slug):
		if isinstance(result := get_param("confirmations", slug), bool):
			self.result.set(result)
			return True

	def save(self, slug, choice):
		set_param("confirmations", slug, choice)

	@classmethod
	def ask(cls, parent, question, slug):
		dlg = cls(parent, question, slug)
		return dlg.result.get()

class ReuploaderDialog(Toplevel):
	def __init__(self):
		self.root = uio.get("gui")
		self.launcher = uio.get("functions").get("reupload_launcher")
		super().__init__(self.root)
		self.withdraw()
		self.grab_set()
		self.title("Reuploader")
		self.iconbitmap(uio.get("ico"))
		w, h = 400, 300
		x, y = self_center(self, w, h)
		self.geometry(f'{w}x{h}+{x}+{y}')
		self.attributes("-toolwindow", True)
		self.resizable(False, False)
		self.protocol("WM_DELETE_WINDOW", self.on_close)
		self.bind_all("<Escape>", self.on_close)
				
		self.mframe = ttk.Frame(self)
		self.mframe.grid_rowconfigure(0, weight=1)
		self.mframe.grid_rowconfigure(1, minsize=10)
		self.mframe.grid_rowconfigure(2, weight=0)
		self.mframe.grid_columnconfigure(0, weight=1)
		self.mframe.pack(fill="both", padx=10, pady=10)
		
		self.tframe = ttk.Frame(self.mframe)
		self.tframe.grid(row=0, sticky="nswe")
		
		self.text = MText(self.tframe, wrap="none")
		self.xscr = ttk.Scrollbar(self.tframe, orient="horizontal", command=self.text.xview)
		self.yscr = ttk.Scrollbar(self.tframe, orient="vertical", command=self.text.yview)
		self.xscr.pack(side="bottom", fill="x")
		self.yscr.pack(side="right", fill="y")
		self.text.pack(fill="both")
		self.text.config(xscrollcommand=self.xscr.set, yscrollcommand=self.yscr.set)

		self.bframe = ttk.Frame(self.mframe)
		self.bframe.grid(row=2)
		ttk.Button(self.bframe, text="Paste", command=self.on_paste).pack(side="left", padx=20)
		ttk.Button(self.bframe, text="Reupload", command=self.on_reupload).pack(side="left", padx=20)
		
		self.after(50, self.deiconify)

	def on_close(self, e = None):
		self.unbind_all("<Escape>")
		self.grab_release()
		self.withdraw()

	def on_paste(self):
		self.text.delete("1.0", "end")
		self.text.insert("1.0", str(self.root.clipboard_get()))

	def on_reupload(self):
		lines = self.text.get("1.0", "end-1c").splitlines()
		links = [line.strip() for line in lines if line.startswith("http")]
		if links:
			self.grab_release()
			self.withdraw()
			return self.launcher(links)
		else:
			messagebox.showwarning(title="Reuploader", message="No links for reupload")

class CustomDialog(Toplevel):
	def __init__(self):
		self.root = uio.get("gui")
		super().__init__(self.root)
		self.withdraw()
		self.grab_set()
		self.title("Custom target image size")
		self.iconbitmap(uio.get("ico"))
		w, h = 300, 200
		x, y = self_center(self, w, h)
		self.geometry(f'{w}x{h}+{x}+{y}')
		self.attributes("-toolwindow", True)
		self.resizable(False, False)
		self.protocol("WM_DELETE_WINDOW", self.on_close)
		self.bind_all("<Escape>", self.on_close)
		
		self.sccfg = config.resize_scales.copy()
		self.scale_value = DoubleVar()
		self.entry_value = StringVar()
		self.radio_value = StringVar()
		self.cur_ival = None
		self.cur_fval = None

		def vint(x):
			return x.isdigit() or x == ""

		def vflt(x):
			return self.is_float(x) or x == ""

		def on_scale(v):
			if self.entry_value.get() != v:
				self.entry_value.set(v)

		def on_entry(*_):
			if enval := self.entry_value.get():
				self.scale_value.set(float(enval))

		def on_swmode(*_):
			if enval := self.entry_value.get():
				if enval.isdigit():
					self.cur_ival = int(enval)
				else:
					self.cur_fval = float(enval)
			if self.radio_value.get() == "m":
				self.scale.config(from_=self.sccfg["fmin"], to=self.sccfg["fmax"], resolution=self.sccfg["fstp"])
				self.sllab.config(text=str(self.sccfg["fmin"]))
				self.srlab.config(text=f'{self.sccfg["fmax"]:.2f}')
				self.entry.config(validatecommand=vfcmd)
				self.entry_value.set(f'{self.cur_fval:.2f}')
			else:
				self.scale.config(from_=self.sccfg["imin"], to=self.sccfg["imax"], resolution=self.sccfg["istp"])
				self.sllab.config(text=str(self.sccfg["imin"]))
				self.srlab.config(text=str(self.sccfg["imax"]))
				self.entry.config(validatecommand=vicmd)
				self.entry_value.set(self.cur_ival)

		scl_frame = ttk.Frame(self)
		scl_frame.grid_columnconfigure(0, weight=2, uniform="scale")
		scl_frame.grid_columnconfigure(1, weight=6, uniform="scale")
		scl_frame.grid_columnconfigure(2, weight=2, uniform="scale")
		scl_frame.pack(fill="x")
		self.sllab = Label(scl_frame, text="0")
		self.sllab.grid(row=0, column=0, sticky="e", padx=5, pady=(28,0))
		self.scale = Scale(scl_frame, from_=0, to=100, takefocus=1, orient="horizontal", variable=self.scale_value, command=on_scale, highlightthickness=1, highlightcolor="darkgray")
		self.scale.grid(row=0, column=1, sticky="ew", pady=(10,0))
		self.scale.bind("<Button-1>", lambda e: self.scale.focus_set())
		self.srlab = Label(scl_frame, text="100")
		self.srlab.grid(row=0, column=2, sticky="w", padx=5, pady=(28,0))

		self.entry = SmartEntry(self, width=10, justify="center", textvariable=self.entry_value, validate="key")
		self.entry.pack(pady=5)

		rad_frame = ttk.Frame(self)
		rad_frame.pack(pady=5)
		lrd_frame = ttk.Frame(rad_frame)
		lrd_frame.pack(side="left", fill="x", padx=10)
		rb1 = ttk.Radiobutton(lrd_frame, text="by longest side", variable=self.radio_value, value="l")
		rb1.pack(anchor="w", fill="x")
		rb2 = ttk.Radiobutton(lrd_frame, text="by shortest side", variable=self.radio_value, value="s")
		rb2.pack(anchor="w", fill="x")
		rb3 = ttk.Radiobutton(lrd_frame, text="by megapixel", variable=self.radio_value, value="m")
		rb3.pack(anchor="w", fill="x")
		rrd_frame = ttk.Frame(rad_frame)
		rrd_frame.pack(side="right", fill="x", padx=10)
		rb4 = ttk.Radiobutton(rrd_frame, text="by width", variable=self.radio_value, value="w")
		rb4.pack(anchor="w", fill="x")
		rb5 = ttk.Radiobutton(rrd_frame, text="by height", variable=self.radio_value, value="h")
		rb5.pack(anchor="w", fill="x")
		rb6 = ttk.Radiobutton(rrd_frame, text="by average", variable=self.radio_value, value="a")
		rb6.pack(anchor="w", fill="x")

		btn_frame = ttk.Frame(self)
		btn_frame.pack(pady=5)
		ttk.Button(btn_frame, text="Set", command=self.on_set).pack(side="right", padx=20)

		vicmd = (self.register(vint), "%P")
		vfcmd = (self.register(vflt), "%P")
		self.load()
		self.entry_value.trace_add("write", on_entry)
		self.radio_value.trace_add("write", on_swmode)
		on_swmode()
		self.after(50, self.deiconify)

	def control(self):
		if self.is_float(self.entry_value.get()):
			return True

	def is_float(self, x):
		try:
			float(x)
			return True
		except ValueError:
			return False

	def on_set(self):
		if self.control():
			self.save()
			self.on_close()

	def on_close(self):
		self.grab_release()
		self.withdraw()

	def load(self):
		try:
			tsize = get_param("uploader", "custom_size")
			for rm in config.resize_modes:
				if rm in tsize:
					self.radio_value.set(rm)
					v = tsize.strip(rm)
					if self.radio_value.get() == "m":
						self.cur_fval = float(v)
						self.cur_ival = get_param("session", "custom_cur_ival") or self.sccfg["idef"]
					else:
						self.cur_fval = get_param("session", "custom_cur_fval") or self.sccfg["fdef"]
						self.cur_ival = int(float(v))
					break
		except Exception as e:
			raise ValueError("Custom Size") from e

	def save(self):
		try:
			enval = float(self.entry_value.get())
			rdval = self.radio_value.get()
			if rdval == "m":
				if enval < 0.01:
					enval = 0.01
				tsize = str(enval) + rdval
			else:
				if enval < 16:
					enval = 16
				tsize = str(int(enval)) + rdval
			set_param("uploader", "custom_size", tsize)
			set_param("session", "custom_cur_fval", self.cur_fval)
			set_param("session", "custom_cur_ival", self.cur_ival)
		except Exception as e:
			raise ValueError("Custom Size") from e

class SettingsDialog(Toplevel):
	def __init__(self):
		self.root = uio.get("gui")
		super().__init__(self.root)
		self.withdraw()
		self.grab_set()
		self.title("Settings")
		self.iconbitmap(uio.get("ico"))
		w, h = 600, 400
		x, y = self_center(self, w, h)
		self.geometry(f'{w}x{h}+{x}+{y}')
		self.attributes("-toolwindow", True)
		self.resizable(False, False)
		
		self.create_widgets()
		self.after(100, self.deiconify)

	def create_widgets(self):
		notebook = ttk.Notebook(self)
		notebook.pack(fill="both", expand=True)

		# Страница: Общие
		general_frame = ttk.Frame(notebook)
		notebook.add(general_frame, text="Common")
		ttk.Label(general_frame, text="Язык интерфейса:").pack(pady=5)
		lang_var = StringVar(value=("lang", "ru"))
		ttk.Combobox(general_frame, textvariable=lang_var, values=["ru", "en"]).pack()

		# Страница: Парсинг
		parsing_frame = ttk.Frame(notebook)
		notebook.add(parsing_frame, text="Uploader")
		ttk.Label(parsing_frame, text="Макс. количество релизов:").pack(pady=5)
		max_releases = IntVar(value=("max_releases", 100))
		SmartEntry(parsing_frame, textvariable=max_releases).pack()

		# Страница: Оформление
		design_frame = ttk.Frame(notebook)
		notebook.add(design_frame, text="Template")
		ttk.Label(design_frame, text="Шаблон заголовка:").pack(pady=5)
		title_template = StringVar(value=("title_template", "[%artist% - %album%]"))
		SmartEntry(design_frame, textvariable=title_template).pack()

		# Кнопки
		button_frame = ttk.Frame(self)
		button_frame.pack(fill="x", pady=10)
		ttk.Button(button_frame, text="Cancel", command=self.destroy).pack(side="right", padx=10)
		ttk.Button(button_frame, text="Save", command=self.save).pack(side="left", padx=10)

	def save(self):
		self.destroy()

class FieldsDialog(Toplevel):
	def __init__(self):
		self.root = uio.get("gui")
		super().__init__(self.root)
		self.withdraw()
		self.grab_set()
		self.title("Metadata Fields")
		self.iconbitmap(uio.get("ico"))
		w, h = 500, 300
		x, y = self_center(self, w, h)
		self.geometry(f'{w}x{h}+{x}+{y}')
		self.resizable(False, False)
		self.create_widgets()
		self.after(100, self.deiconify)

	def create_widgets(self):
		notebook = ttk.Notebook(self)
		notebook.pack(fill="both", expand=True)

		# Страница: Общие
		general_frame = ttk.Frame(notebook)
		notebook.add(general_frame, text="Common")
		ttk.Label(general_frame, text="Язык интерфейса:").pack(pady=5)
		lang_var = StringVar(value=("lang", "ru"))
		ttk.Combobox(general_frame, textvariable=lang_var, values=["ru", "en"]).pack()

		# Страница: Парсинг
		parsing_frame = ttk.Frame(notebook)
		notebook.add(parsing_frame, text="Uploader")
		ttk.Label(parsing_frame, text="Макс. количество релизов:").pack(pady=5)
		max_releases = IntVar(value=("max_releases", 100))
		SmartEntry(parsing_frame, textvariable=max_releases).pack()

		# Страница: Оформление
		design_frame = ttk.Frame(notebook)
		notebook.add(design_frame, text="Template")
		ttk.Label(design_frame, text="Шаблон заголовка:").pack(pady=5)
		title_template = StringVar(value=("title_template", "[%artist% - %album%]"))
		SmartEntry(design_frame, textvariable=title_template).pack()

		# Кнопки
		button_frame = ttk.Frame(self)
		button_frame.pack(fill="x", pady=10)
		ttk.Button(button_frame, text="Cancel", command=self.destroy).pack(side="right", padx=10)
		ttk.Button(button_frame, text="Save", command=self.save).pack(side="left", padx=10)

	def save(self):
		self.destroy()

class TransmetaDialog(Toplevel):
	def __init__(self):
		self.root = uio.get("gui")
		self.fix_path = uio.get("functions").get("fix_path")
		self.transmeta_launcher = uio.get("functions").get("transmeta_launcher")
		self.src_paths = []
		self.dst_paths = []
		self.exif = BooleanVar()
		self.iptc = BooleanVar()
		self.xmp = BooleanVar()
		super().__init__(self.root)
		self.withdraw()
		self.grab_set()
		self.title("Transmeta: image metadata transferer")
		self.iconbitmap(uio.get("ico"))
		w, h = 600, 400
		x, y = self_center(self, w, h)
		self.geometry(f'{w}x{h}+{x}+{y}')
		self.attributes("-toolwindow", True)
		self.resizable(False, False)
		self.protocol("WM_DELETE_WINDOW", self.on_close)
		self.bind_all("<Escape>", self.on_close)
		self.grab_set()

		self.mframe = ttk.Frame(self)
		self.mframe.grid_rowconfigure(0, weight=0)
		self.mframe.grid_rowconfigure(1, minsize=10)
		self.mframe.grid_rowconfigure(2, weight=1)
		self.mframe.grid_rowconfigure(3, minsize=10)
		self.mframe.grid_rowconfigure(4, weight=0)
		self.mframe.grid_columnconfigure(0, weight=1)
		self.mframe.grid_columnconfigure(1, minsize=10)
		self.mframe.grid_columnconfigure(2, weight=1)
		self.mframe.pack(fill="both", padx=10, pady=10)
		
		#src_frame
		self.src_dframe = ttk.Frame(self.mframe)
		self.src_dframe.grid(row=0, column=0, sticky="nswe")
		self.srcdz = Dropzone(self.src_dframe, self.on_src_drop)
		self.srcdz.pack()
				
		self.src_tframe = ttk.Frame(self.mframe)
		self.src_tframe.grid(row=2, column=0, sticky="nswe")
		uio["t.tm.src"] = MText(self.src_tframe, wrap="none")
		self.src_xscr = ttk.Scrollbar(self.src_tframe, orient="horizontal", command=uio["t.tm.src"].xview)
		self.src_yscr = ttk.Scrollbar(self.src_tframe, orient="vertical", command=uio["t.tm.src"].yview)
		self.src_xscr.pack(side="bottom", fill="x")
		self.src_yscr.pack(side="right", fill="y")
		uio["t.tm.src"].pack(fill="both")
		uio["t.tm.src"].config(xscrollcommand=self.src_xscr.set, yscrollcommand=self.src_yscr.set)
		
		#dst_frame
		self.dst_dframe = ttk.Frame(self.mframe)
		self.dst_dframe.grid(row=0, column=2, sticky="nswe")
		self.dstdz = Dropzone(self.dst_dframe, self.on_dst_drop)
		self.dstdz.pack()
		
		self.dst_tframe = ttk.Frame(self.mframe)
		self.dst_tframe.grid(row=2, column=2, sticky="nswe")
		uio["t.tm.dst"] = MText(self.dst_tframe, wrap="none")
		self.dst_xscr = ttk.Scrollbar(self.dst_tframe, orient="horizontal", command=uio["t.tm.dst"].xview)
		self.dst_yscr = ttk.Scrollbar(self.dst_tframe, orient="vertical", command=uio["t.tm.dst"].yview)
		self.dst_xscr.pack(side="bottom", fill="x")
		self.dst_yscr.pack(side="right", fill="y")
		uio["t.tm.dst"].pack(fill="both")
		uio["t.tm.dst"].config(xscrollcommand=self.dst_xscr.set, yscrollcommand=self.dst_yscr.set)
		
		#bottom
		self.lbframe = ttk.Frame(self.mframe)
		self.lbframe.grid(row=4, column=0)
		uio["b.tm.transfer"] = ttk.Button(self.lbframe, text="Transfer", command=self.on_transfer)
		uio["b.tm.transfer"].pack(side="left", padx=20)
		uio["b.tm.reset"] = ttk.Button(self.lbframe, text="Reset", command=self.on_reset)
		uio["b.tm.reset"].pack(side="left", padx=20)
		
		self.rbframe = ttk.Frame(self.mframe)
		self.rbframe.grid(row=4, column=2)
		ttk.Label(self.rbframe, text="Metadata:").pack(side="left",padx=(0,10))
		ttk.Checkbutton(self.rbframe, text="EXIF", variable=self.exif).pack(side="left", padx=5)
		ttk.Checkbutton(self.rbframe, text="IPTC", variable=self.iptc).pack(side="left", padx=5)
		ttk.Checkbutton(self.rbframe, text="XMP", variable=self.xmp).pack(side="left", padx=(5,0))
		
		self.load()
		self.after(100, self.deiconify)

	def load(self):
		try:
			exif = get_param("session", "transmeta_exif")
			iptc = get_param("session", "transmeta_iptc")
			xmp = get_param("session", "transmeta_xmp")
			self.exif.set(exif if exif is not None else True)
			self.iptc.set(iptc if iptc is not None else True)
			self.xmp.set(xmp if xmp is not None else True)
		except Exception as e:
			raise ValueError("Transmeta: Load") from e

	def save(self):
		try:
			set_param("session", "transmeta_exif", self.exif.get())
			set_param("session", "transmeta_iptc", self.iptc.get())
			set_param("session", "transmeta_xmp", self.xmp.get())
		except Exception as e:
			raise ValueError("Transmeta: Save") from e

	def on_close(self, e = None):
		if uio.get("enable_controls"):
			uio["controls"].difference_update({"b.tm.transfer", "b.tm.reset", "t.tm.src", "t.tm.dst"})
			self.unbind_all("<Escape>")
			self.save()
			self.grab_release()
			self.withdraw()

	def on_reset(self):
		self.src_paths = []
		self.dst_paths = []
		uio["t.tm.src"].delete("1.0", "end")
		uio["t.tm.dst"].delete("1.0", "end")

	def on_transfer(self):
		wsrc_paths = uio["t.tm.src"].get("1.0", "end-1c").splitlines()
		wdst_paths = uio["t.tm.dst"].get("1.0", "end-1c").splitlines()
		if not wsrc_paths:
			messagebox.showwarning(title="Transmeta", message="No source files given")
			return
		if not wdst_paths:
			messagebox.showwarning(title="Transmeta", message="No destination files given")
			return
		if len(wsrc_paths) != len(wdst_paths):
			messagebox.showwarning(title="Transmeta", message="Quantity of source and destination files should be same")
			return
		if set(wsrc_paths) & set(wdst_paths):
			messagebox.showwarning(title="Transmeta", message="Source and destination are not allowed to contain same files at once")
			return
		meta_types = set()
		if self.exif.get():
			meta_types.add("exif")
		if self.iptc.get():
			meta_types.add("iptc")
		if self.xmp.get():
			meta_types.add("xmp")
		if not meta_types:
			messagebox.showwarning(title="Transmeta", message="At least one metadata type should be selected")
			return
		uio["controls"].update({"b.tm.transfer", "b.tm.reset", "t.tm.src", "t.tm.dst"})
		self.transmeta_launcher(wsrc_paths, wdst_paths, meta_types)

	def on_src_drop(self, event):
		if uio.get("enable_controls"):
			dpaths = self.root.splitlist(event.data)
			for dp in dpaths:
				self.src_paths.append(self.fix_path(dp.strip("{}")))
			uio["t.tm.src"].delete("1.0", "end")
			uio["t.tm.src"].insert("1.0", "\n".join(self.src_paths))

	def on_dst_drop(self, event):
		if uio.get("enable_controls"):
			dpaths = self.root.splitlist(event.data)
			for dp in dpaths:
				self.dst_paths.append(self.fix_path(dp.strip("{}")))
			uio["t.tm.dst"].delete("1.0", "end")
			uio["t.tm.dst"].insert("1.0", "\n".join(self.dst_paths))
