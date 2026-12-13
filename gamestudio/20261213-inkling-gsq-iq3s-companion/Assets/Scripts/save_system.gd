extends RefCounted

const SAVE_PATH = "user://lumen_lamp_save.json"

func default_state() -> Dictionary:
	return {
		"day": 1,
		"streak": 0,
		"best_streak": 0,
		"sessions": 0,
		"stats": {"focus": 0, "charm": 0, "curiosity": 0},
		"bond": 0,
		"flags": {"brave": 0, "shy": 0, "warm": 0, "guarded": 0, "restless": 0, "calm": 0},
		"arcs_done": [],
		"tasks": [],
		"settings": {"focus_minutes": 25, "break_minutes": 5, "sound": true, "volume": 0.6, "difficulty": "standard"},
		"history": [],
		"ending": null,
		"daily_sessions": 0,
		"daily_goal": 3,
		"last_day": 1
	}

func save(state: Dictionary) -> bool:
	var f := FileAccess.open(SAVE_PATH, FileAccess.WRITE)
	if f == null:
		return false
	var json := JSON.stringify(state, "  ")
	f.store_string(json)
	f.close()
	return true

func load() -> Dictionary:
	if not FileAccess.file_exists(SAVE_PATH):
		return default_state()
	var f := FileAccess.open(SAVE_PATH, FileAccess.READ)
	if f == null:
		return default_state()
	var text := f.get_as_text()
	f.close()
	var parsed = JSON.parse_string(text)
	if typeof(parsed) != TYPE_DICTIONARY:
		return default_state()
	var base := default_state()
	_merge(base, parsed)
	return base

func _merge(base: Dictionary, incoming: Dictionary) -> void:
	for k in incoming:
		var v = incoming[k]
		if base.has(k) and typeof(base[k]) == TYPE_DICTIONARY and typeof(v) == TYPE_DICTIONARY:
			_merge(base[k], v)
		elif typeof(v) == TYPE_ARRAY and typeof(base.get(k)) == TYPE_ARRAY:
			base[k] = v
		else:
			base[k] = v

func delete_save() -> void:
	if FileAccess.file_exists(SAVE_PATH):
		DirAccess.remove_absolute(SAVE_PATH)
