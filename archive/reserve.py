def merge_dicts(dicts):
	merged = defaultdict(list)
	for d in dicts:
		for k, v in d.items():
			if isinstance(v, list):
				merged[k].extend(v)
			else:
				merged[k].append(v)
	return dict(merged)