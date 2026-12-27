import sys, os, subprocess
sys.dont_write_bytecode = True

def launch_main():
	# Путь к ntparser.exe рядом с launcher.exe
	exe = os.path.join(os.path.dirname(sys.executable), "ntparser.exe")
	args = sys.argv[1:]

	if not os.path.exists(exe):
		# На случай, если лаунчер запущен вне сборки
		sys.exit(f"Ошибка: {exe} не найден")

	if os.name == "nt":
		# Флаги WinAPI
		DETACHED_PROCESS = getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
		CREATE_NEW_PROCESS_GROUP = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)
		creationflags = DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
	else:
		# Для совместимости с другими ОС (не критично)
		creationflags = 0

	# Запуск без консоли и с закрытыми дескрипторами
	subprocess.Popen(
		[exe] + args,
		stdin=subprocess.DEVNULL,
		stdout=subprocess.DEVNULL,
		stderr=subprocess.DEVNULL,
		close_fds=True,
		creationflags=creationflags
	)

	# Лаунчер сразу завершает работу
	sys.exit(0)

if __name__ == "__main__":
	launch_main()
