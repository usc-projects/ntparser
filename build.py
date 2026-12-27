import os, re, subprocess, struct

main_name = 'ntparser'
launcher_name = 'launcher'
version_file = "version"
spec_file = "ntparser.spec"
vinfo_file = 'vinfo_file.txt'
main_script = 'ntparser.py'
launcher_script = 'launcher.py'
main_ico = 'ntparser.ico'
launcher_ico = 'launcher.ico'

spec_template = '''# -*- mode: python ; coding: utf-8 -*-
import os
datas = []
binaries=[]
hiddenimports = []
excludes = ['PyQt5']

a_main = Analysis(
	['{main_script}'],
	pathex=[os.path.abspath('.')],
	binaries=binaries,
	datas=datas,
	hiddenimports=hiddenimports,
	hookspath=[],
	runtime_hooks=[],
	excludes=excludes,
	noarchive=False,
	cipher=None
)

a_launcher = Analysis(
	['{launcher_script}'],
	pathex=[os.path.abspath('.')], 
	binaries=[],
	datas=[],
	hiddenimports=[],
	hookspath=[],
	runtime_hooks=[],
	excludes=[],
	noarchive=False,
	cipher=None
)

pyz_main = PYZ(
	a_main.pure,
	a_main.zipped_data,
	cipher=None
)

pyz_launcher = PYZ(
	a_launcher.pure,
	a_launcher.zipped_data,
	cipher=None
)

main_exe = EXE(
	pyz_main,
	a_main.scripts,
	exclude_binaries=True,
	name='{main_name}',
	icon='{main_ico}',
	version='{vinfo_file}',
	debug=False,
	bootloader_ignore_signals=False,
	strip=False,
	console=False,
	disable_windowed_traceback=False,
	argv_emulation=False,
	target_arch=None,
	codesign_identity=None,
	entitlements_file=None,
)

launcher_exe = EXE(
	pyz_launcher,
	a_launcher.scripts,
	exclude_binaries=True,
	name='{launcher_name}',
	icon='{launcher_ico}',
	debug=False,
	bootloader_ignore_signals=False,
	strip=False,
	console=False,
	disable_windowed_traceback=False,
	argv_emulation=False,
	target_arch=None,
	codesign_identity=None,
	entitlements_file=None,
)

coll = COLLECT(
	main_exe,
	launcher_exe,
	a_main.binaries,
	a_main.zipfiles,
	a_main.datas,
	a_launcher.binaries,
	a_launcher.zipfiles,
	a_launcher.datas,
	strip=False,
	upx=True,
	name='{dist_folder}'
)'''

vinfo_template = '''VSVersionInfo(
		ffi=FixedFileInfo(
			filevers=({major}, {minor}, {subrv}, {build}),
			prodvers=({major}, {minor}, {subrv}, {build}),
			mask=0x3f,
			flags=0x0,
			OS=0x40004,
			fileType=0x1,
			subtype=0x0,
			date=(0, 0)
		),
		kids=[
			StringFileInfo([
				StringTable("040904B0", [
						StringStruct("FileDescription", "{exe_name}"),
						StringStruct("FileVersion", "{major}.{minor}.{subrv}.{build}"),
						StringStruct("ProductVersion", "{major}.{minor}.{subrv}.{build}"),
						StringStruct("OriginalFilename", "{exe_name}.exe"),
					]
				)
			]),
			VarFileInfo([VarStruct("Translation", [1033, 1200])])
		]
	)'''



def read_version():
	init = 0, 0, 0, 0
	if not os.path.isfile(version_file):
		with open(version_file, 'w') as f:
			f.write(".".join(map(str, init)))
		return init
	with open(version_file, 'r') as f:
		v = f.read().strip()
	m = re.match(r'(\d+)\.(\d+)\.(\d+).(\d+)', v)
	if not m:
		return init
	return m.groups()

def write_version(v):
	with open(version_file, 'w') as f:
		f.write(".".join(map(str, v)))

def inc_version(vg):
	major, minor, subrv, build = map(int, vg)
	major = major + 1 if minor == 99 else major
	minor = minor + 1 if subrv == 99 else minor
	subrv = subrv + 1 if subrv <= 98 else 0
	build = build + 1
	return major, minor, subrv, build

def detect_architecture():
	return struct.calcsize("P") * 8

def make_spec(dist_folder, version):
	major, minor, subrv, build = version
	vinfo = vinfo_template.format(
		exe_name = main_name,
		major = major,
		minor = minor,
		subrv = subrv,
		build = build
	)
	with open(vinfo_file, 'w', encoding='utf-8') as f:
		f.write(vinfo)
	print("📝 Version file generated.")
	spec_content = spec_template.format(
		main_name = main_name,
		launcher_name = launcher_name,
		dist_folder = dist_folder,
		main_script = main_script,
		launcher_script = launcher_script,
		main_ico = main_ico,
		launcher_ico = launcher_ico,
		vinfo_file = vinfo_file
	)
	with open(spec_file, 'w', encoding='utf-8') as f:
		f.write(spec_content)
	print("📝 Spec file generated.")

def build():
	ab = detect_architecture()
	pv = read_version()
	nv = inc_version(pv) if ab == 64 else pv
	v = ".".join(map(str, nv))
	print(f"🔧 Building version: {v}-{ab}")

	df = f'{main_name}-{v}-{ab}'
	make_spec(df, nv)

	cmd = ['pyinstaller', spec_file, '--noconfirm']
	print("⚙️ Running:", ' '.join(cmd))

	result = subprocess.run(cmd)
	if result.returncode == 0:
		print(f"✅ Build completed: dist/{df}")
		if ab == 64:
			write_version(nv)
			print("📝 Version file written.")
	else:
		print("❌ Build failed.")

	if os.path.exists(spec_file):
		try:
			os.remove(spec_file)
			print("🧽 Spec file removed.")
		except Exception as e:
			print(f"⚠️ Could not remove spec file: {e}")

	if os.path.exists(vinfo_file):
		try:
			os.remove(vinfo_file)
			print("🧽 Version info file removed.")
		except Exception as e:
			print(f"⚠️ Could not remove version info file: {e}")



# --- Точка входа ---
if __name__ == '__main__':
	build()
