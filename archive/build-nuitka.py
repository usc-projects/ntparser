import sys, os, re, subprocess, struct, shutil

VERSION_FILE = 'version'
MAIN_SCRIPT = 'ntparser.py'
DATA_DIR = 'data'

def read_version():
	if not os.path.exists(VERSION_FILE):
		with open(VERSION_FILE, 'w') as f:
			f.write('v0.0.0000')
		return 'v0.0.0000'
	with open(VERSION_FILE, 'r') as f:
		return f.read().strip()

def write_version(version):
	with open(VERSION_FILE, 'w') as f:
		f.write(version)

def increment_build(version):
	m = re.match(r'v(\d+)\.(\d+)\.(\d{4})', version)
	if not m:
		return 'v0.0.0001'
	major, minor, build = m.groups()
	build_num = int(build) + 1
	new_build = f'{build_num:04d}'
	return f'v{major}.{minor}.{new_build}'

def detect_architecture():
	bits = struct.calcsize("P") * 8
	return f'ntparser-{bits}'

def build_with_nuitka(dist_folder, exe_name, version_path):
	project_root = os.path.abspath(os.path.dirname(__file__))
	main_path = os.path.join(project_root, MAIN_SCRIPT)

	nuitka_cmd = [
		sys.executable, "-m", "nuitka",
		"--standalone",
		"--remove-output",
		f"--output-dir=dist/{dist_folder}",
		f"--output-filename={exe_name}",
		f"--include-data-files={version_path}=bin/{VERSION_FILE}",
		f"--include-data-dir={DATA_DIR}=data",
		"--enable-plugin=tk-inter",
		"--nofollow-import-to=tests",
		"--nofollow-import-to=__pycache__",
		main_path
	]

	print(f"⚙️  Running Nuitka build for {exe_name} in dist/{dist_folder}...")
	result = subprocess.run(nuitka_cmd)
	return result.returncode == 0

def main():
	version = read_version()
	new_version = increment_build(version)
	write_version(new_version)

	print(f"🔧 Building version: {new_version}")

	arch_folder = detect_architecture()
	dist_folder = f"dist/{arch_folder}"
	exe_name = "ntparser.exe"
	version_path = os.path.abspath(VERSION_FILE)

	success = build_with_nuitka(arch_folder, exe_name, version_path)

	if success:
		print(f"✅ Build completed: {dist_folder}/{exe_name}")
	else:
		print("❌ Build failed")

if __name__ == "__main__":
	main()
