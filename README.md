<div align="center">

# ntparser

<img src="assets/icons/ntparser.png" alt="ntparser logo" width="120">

**A fast, compact, cross-platform Bandcamp downloader written in pure Rust.**

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)
![Version](https://img.shields.io/badge/version-0.2.6.48-green.svg)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey.svg)](#)

Freecamp downloads albums, tracks and purchased collection items from Bandcamp —
128 kbps streams, original-quality artwork and free (name-your-price) FLAC —
with a clean, modern interface, a powerful download manager, full tagging, and
a scriptable CLI for agents and automation.

</div>

---

[align=center][img]https://c.i.getapic.me/r6az.jpeg[/img]

[b]ntparser[/b] приложение для автоматического формирования bbcode-оформления для дискографий и отдельных релизов.
[b]Стабильная[/b]: [b][color=green]0.12.0.182[/color][/b] (18.12.2026)[/align]
[hr]
[b]Как пользоваться графической версией[/b]:
0. Открываете файл параметров config.json в любом текстовом редакторе и прописываете логин-пароль или фингерпринт* Getapic как показано ниже (кавычки обязательны!).
(в дальнейшем это будет возможно делать в настройках при первом запуске)
[code]...
"user": {
		"getapic_fp": "aaabbbccc0123456789",
		"getapic_lg": "user@example.com",
		"getapic_pw": "mypassword",
}[/code]
[color=darkgreen][i]* чтобы получить фингерпринт и использовать его вместо логина и пароля (и это является более безопасным и рекомендуемым методом, так как настройки хранятся в открытом виде) - вам нужно залогиниться на Getapic в своём браузере, а потом открыть куки сайта и найти единственный параметр [b]getapime[/b] - его значение (хеш) и является фингерпринтом сессии[/i][/color]

Запускаете программу!

1. Выбираете папку кнопкой Browse или вводите путь в поле Input path.
2. Нажимаете Parse directory. Программа циклично проходит по всем папкам, собирает список файлов и древо директорий для создания структуры спойлеров. После сбора структуру можно сохранить в файл в формате JSON с помощью кнопки Save structure (появится в папке data).
3. Нажимаете Upload covers. Программа формирует пачки по 10 изображений, уменьшает размеры до 500 пикселей и делает JPEG с качеством 80 и заливает на Getapic. Прогресс бар показывает ход работы. После окончания залива программа прописывает в структуру вместо локальных путей - прямые ссылки.
4. Нажимаете Collect metadata. Программа опрашивает все аудиофайлы, которые ранее были найдены, в случае с форматом image+.cue - анализирует индексные карты и формирует базу метаданных.
5. Нажимаете Make bbcode. Программа берёт ваш файл шаблона (который вам нужно предварительно оформить под свои нужды) для одиночного или группового релиза из папки data файлов и построчно заполняет его имеющимися данными, если какие-то данные отсутствуют, то поля остаются пустыми для ручного заполнения. В месте технического тега вставляются в отдельные спойлеры все найденные документы (в порядке значимости): *.log (лог рипа и другие логи), *.cue (индексная карта), *.arc (проверка CTDB/AR), *.tac (проверка aucdtect), *.txt (любые текстовые файлы). Документы анализируются по содержанию, тип документа выносится в заголовок, все прочие текстовые файлы публикуются в спойлерах "Описание".
6. Нажимаете Save bbcode для сохранения оформления в текстовый файл в папку data или Print bbcode для вывода в консоль программы.

[b][color=brown]Main Task[/color][/b] - выполняет все действия пунктов 2-5 самостоятельно и выводит bbcode в output. Его также можно сохранить в файл.
[b][color=#006699]Image Task[/color][/b] - заливает все изображения, которые рекурсивно найдёт по указанному пути
[b][color=red]Dropzone (цель в правом углу)[/color][/b] - работает как Image Task, но можно использовать между другими задачами (не изменяет текущую рабочую структуру!), чтобы быстро получить ссылки на изображения по закинутым на дропзону путям

[b]Как пользоваться консольной версией[/b]:
[code]C:\Portable\ntparser>ntparser -h
usage: ntparser [arguments] [path], use -h for help

Automatic parser for releases and images.

positional arguments:
  path            input album or collection path

options:
  -i [paths ...]  upload image(s) recursively in specified paths
  -v              show program version
  -h              show this help

Made by Klorus X for New-Team.org[/code]
[hr]
[b]Техническая информация[/b]:
• Программа написана на Python 3.13 и скомпилирована в Pyinstall и включает все необходимые модули. Не без помощи ChatGPT и Copilot. )))
• Минимальные системные требования для .exe:
- Windows 10 x32/x64
• Минимальные системные требования для .py:
- Windows 7 x32/x64 + Python 3.8