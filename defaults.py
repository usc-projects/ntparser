# object presets #
radiobuttons = {
	"structure_autoclean":
	{
		"on:d": ("On <r:structure_autoclean:on>", None),
		"off": ("Off <r:structure_autoclean:off>", None)
	},
	"structure_autosave":
	{
		"on:d": ("On <r:structure_autosave:on>", None),
		"off": ("Off <r:structure_autosave:off>", None)
	},
	"structure_savepath":
	{
		"default_path:d": ("Default <r:structure_savepath:default_path>", None),
		"work_path": ("Work Path <r:structure_savepath:work_path>", None),
		"temp_path": ("System Temp <r:structure_savepath:temp_path>", None),
		"custom_path": ("Custom <r:structure_savepath:custom_path>", ("on_saveto", "structure", True))
	},
	"bbcode_autosave":
	{
		"on": ("On <r:bbcode_autosave:on>", None),
		"off:d": ("Off <r:bbcode_autosave:off>", None)
	},
	"bbcode_savepath":
	{
		"default_path:d": ("Default <r:bbcode_savepath:default_path>", None),
		"work_path": ("Work Path <r:bbcode_savepath:work_path>", None),
		"temp_path": ("System Temp <r:bbcode_savepath:temp_path>", None),
		"custom_path": ("Custom <r:bbcode_savepath:custom_path>", ("on_saveto", "bbcode", True))
	},
	"target_size":
	{
		"500px:d": ("500px <r:target_size:500px>", None),
		"600px": ("600px <r:target_size:600px>", None),
		"700px": ("700px <r:target_size:700px>", None),
		"800px": ("800px <r:target_size:800px>", None),
		"source": ("Source <r:target_size:source>", None),
		"custom": ("Custom <r:target_size:custom>", "on_custom_size")
	},
	"upload_format":
	{
		"jpeg": ("JPEG <r:upload_format:jpeg>", None),
		"png": ("PNG <r:upload_format:png>", None),
		"gif": ("GIF <r:upload_format:gif>", None),
		"bmp": ("BMP <r:upload_format:bmp>", None),
		"auto:d": ("Auto <r:upload_format:auto>", None)
	},
	"prefilter": {
		"turbid": ("Turbid <r:prefilter:turbid>", None),
		"smooth": ("Smooth <r:prefilter:smooth>", None),
		"balance": ("Balance <r:prefilter:balance>", None),
		"sharp": ("Sharp <r:prefilter:sharp>", None),
		"harsh": ("Harsh <r:prefilter:harsh>", None),
		"auto": ("Auto <r:prefilter:auto>", None),
		"off:d": ("Off <r:prefilter:off>", None)
	},
	"link_type":
	{
		"direct:d": ("Direct <r:link_type:direct>", None),
		"preview": ("Preview <r:link_type:preview>", None),
		"linked": ("Linked <r:link_type:linked>", None),
		"tagged": ("Tagged <r:link_type:tagged>", None)
	},
	"individual_mode":
	{
		"separate:d": ("Separate <r:individual_mode:separate>", None),
		"group": ("Group <r:individual_mode:group>", None)
	},
	"cue_control":
	{
		"on:d": ("On <r:cue_control:on>", None),
		"off": ("Off <r:cue_control:off>", None)
	},
	"numbering_control":
	{
		"on:d": ("On <r:numbering_control:on>", None),
		"off": ("Off <r:numbering_control:off>", None)
	},
	"parsing_control":
	{
		"on:d": ("On <r:parsing_control:on>", None),
		"off": ("Off <r:parsing_control:off>", None)
	},
	"downloader_savepath":
	{
		"default_path:d": ("Default <r:downloader_savepath:default_path>", None),
		"work_path": ("Work Path <r:downloader_savepath:work_path>", None),
		"temp_path": ("System Temp <r:downloader_savepath:temp_path>", None),
		"custom_path": ("Custom <r:downloader_savepath:custom_path>", ("on_saveto", "downloader", True))
	},
	"reuploader_autoclean":
	{
		"on": ("On <r:reuploader_autoclean:on>", None),
		"off:d": ("Off <r:reuploader_autoclean:off>", None)
	},
	"reupload_getapic":
	{
		"on:d": ("On <r:reupload_getapic:on>", None),
		"off": ("Off <r:reupload_getapic:off>", None)
	}
}


# Universal Assignment Object #
class UAO:
	def __init__(self, struct: dict):
		self._keys = []
		self._children = {}
		self.default = None
		
		for key, value in struct.items():
			clean_key = key.replace(":d", "")
			self._keys.append(clean_key)
			if ":d" in key:
				self.default = clean_key
			if isinstance(value, dict):
				self._children[clean_key] = UAO(value)
			else:
				self._children[clean_key] = value

	def __iter__(self):
		return iter(self._keys)

	def __str__(self):
		return self.default

	def __repr__(self):
		return f'<UAO default={self.default}>'

	def __getattr__(self, name):
		if name in self._children:
			return self._children[name]
		raise AttributeError(name)

	def get_items(self):
		return [self._children[k] for k in self._keys]

	def validate(self, group_name: str, value):
		node = getattr(self, group_name, None)
		if node is None:
			return None
		if isinstance(node, UAO):
			return value if value in node._keys else node.default



# inits of UAOs #
rbs = UAO(radiobuttons)

# public methods #
def validator(prm):
	valid = {}
	for key, val in prm.get("radios", {}).items():
		new_val = rbs.validate(key, val)
		if new_val is None:
			continue
		valid[key] = new_val
	prm["radios"] = valid
	return prm
	



# factory defaults #
defaults = {
	"radios": {
		"structure_autoclean": rbs.structure_autoclean,
		"structure_autosave": rbs.structure_autosave,
		"structure_savepath": rbs.structure_savepath,
		"bbcode_autosave": rbs.bbcode_autosave,
		"bbcode_savepath": rbs.bbcode_savepath,
		"upload_format": rbs.upload_format,
		"target_size": rbs.target_size,
		"prefilter": rbs.prefilter,
		"link_type": rbs.link_type,
		"individual_mode": rbs.individual_mode,
		"cue_control": rbs.cue_control,
		"numbering_control": rbs.numbering_control,
		"parsing_control": rbs.parsing_control,
		"downloader_savepath": rbs.downloader_savepath,
		"reuploader_autoclean": rbs.reuploader_autoclean,
		"reupload_getapic": rbs.reupload_getapic
	},
	"gui": {
		"last_path": "",
		"meta_country": "",
		"meta_format": "",
		"meta_source": "",
		"window_geometry": "800x500"
	},
	"uploader": {
		"custom_size": "1.0m",
		"jpeg_quality": 85,
		"png_compression": 9,
		"preview_size": 180,
		"target_size": "500l"
	},
	"bbcode": {
		"last_path": "",
		"save_path": ""
	},
	"downloader": {
		"last_path": "",
		"save_path": ""
	},
	"structure": {
		"last_path": "",
		"save_path": ""
	},
	"user": {
		"getapic_fp": "",
		"getapic_lg": "",
		"getapic_pw": "",
		"http_proxy": "",
		"https_proxy": ""
	}
}