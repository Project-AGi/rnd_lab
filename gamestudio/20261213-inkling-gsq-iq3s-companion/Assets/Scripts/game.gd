extends Node3D

# Lumen's Lamp — main game logic.
# Builds the world via scene_builder, runs the Pomodoro loop, stats,
# stages, dialogue arcs, day cycle, tasks, settings, save/load, endings.

const STAGE_NAMES := ["Hatchling", "Ember", "Lantern", "Dawn Moth"]
const STAGE_THRESHOLDS := [0, 5, 12, 22]
const STAGE_WING_COLORS := [
	Color(0.98, 0.72, 0.35),
	Color(1.0, 0.55, 0.30),
	Color(0.85, 0.60, 1.0),
	Color(0.55, 0.95, 1.0),
]
const STAGE_BODY_COLORS := [
	Color(0.95, 0.78, 0.45),
	Color(1.0, 0.70, 0.40),
	Color(0.95, 0.75, 1.0),
	Color(0.75, 0.95, 1.0),
]
const STAGE_SCALE := [0.75, 0.95, 1.15, 1.4]

const SAVE_PATH := "user://lumen_lamp_save.json"

var refs := {}
var state := {}
var timer_phase := "ready"   # ready | focus | break
var timer_remaining := 0.0
var timer_running := false
var chosen_stat := "focus"
var arc_index := 0
var arc_step := 0
var arc_pending := {}
var toast_timer_active := false
var wing_phase := 0.0
var avi_bob := 0.0
var chime_focus := null
var chime_break := null
var chime_stage := null
var audio := null

# ---------------- lifecycle ----------------

func _ready() -> void:
	refs = scene_builder_refs()
	state = load_state()
	_build_audio()
	_bind_buttons()
	_apply_stage_visuals()
	_refresh_hud()
	_refresh_train_buttons()
	timer_remaining = float(state.settings.focus_minutes) * 60.0
	timer_phase = "ready"
	_update_timer_label()

func _process(delta: float) -> void:
	_animate_avi(delta)
	if timer_running:
		timer_remaining -= delta
		if timer_remaining <= 0.0:
			timer_remaining = 0.0
			_on_timer_complete()
		_update_timer_label()

func _animate_avi(delta: float) -> void:
	var speed := 6.0
	if timer_phase == "focus" and timer_running:
		speed = 11.0
	elif timer_phase == "break":
		speed = 3.0
	wing_phase += delta * speed
	 avi_bob += delta * 2.2
	var avi := refs.get("avi")
	if avi == null:
		return
	var flap := sin(wing_phase) * 0.55
	var wl := refs.get("wing_left")
	var wr := refs.get("wing_right")
	if wl:
		wl.rotation_degrees = Vector3(0, 0, 18 + flap)
	if wr:
		wr.rotation_degrees = Vector3(0, 0, -18 - flap)
	 avi.position.y = 1.72 + sin(avi_bob) * 0.05
	var lamp_light := refs.get("lamp_light")
	if lamp_light:
		var base := 2.2
		if timer_phase == "focus" and timer_running:
			base = 3.0
		elif timer_phase == "break":
			base = 1.4
		lamp_light.light_energy = base + sin(wing_phase * 0.5) * 0.25

# ---------------- scene builder ----------------

func scene_builder_refs() -> Dictionary:
	var builder := load("res://Assets/Scripts/scene_builder.gd")
	return builder.build(self)

# ---------------- save / load ----------------

func load_state() -> Dictionary:
	var save_system := load("res://Assets/Scripts/save_system.gd")
	var s := save_system.load()
	if s == null:
		s = save_system.default_state()
	return s

func persist() -> void:
	var save_system := load("res://Assets/Scripts/save_system.gd")
	save_system.save(state)

# ---------------- audio ----------------

func _build_audio() -> void:
	audio = AudioStreamPlayer.new()
	audio.name = "ChimePlayer"
	add_child(audio)
	chime_focus = _make_tone(880.0, 0.35, 0.5)
	chime_break = _make_tone(520.0, 0.35, 0.4)
	chime_stage = _make_tone(660.0, 0.6, 0.6)

func _make_tone(freq: float, duration: float, amp: float) -> AudioStreamWAV:
	var sample_rate := 22050
	var n := int(sample_rate * duration)
	var data := PackedByteArray()
	data.resize(n * 2)
	for i in range(n):
		var t := float(i) / sample_rate
		var env := 1.0 - float(i) / float(n)
		var v := sin(2.0 * PI * freq * t) * env * amp
		var s := int(clamp(v, -1.0, 1.0) * 32767.0)
		data[i * 2] = s & 0xFF
		data[i * 2 + 1] = (s >> 8) & 0xFF
	var wav := AudioStreamWAV.new()
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.stereo = false
	wav.mix_rate = sample_rate
	wav.data = data
	return wav

func play_chime(stream: AudioStreamWAV) -> void:
	if not state.settings.sound:
		return
	if audio == null or stream == null:
		return
	audio.stream = stream
	audio.volume_db = linear_to_db(max(0.05, float(state.settings.volume)))
	audio.play()

# ---------------- buttons ----------------

func _bind_buttons() -> void:
	refs.btn_start.pressed.connect(_on_start)
	refs.btn_pause.pressed.connect(_on_pause)
	refs.btn_reset.pressed.connect(_on_reset)
	refs.btn_focus.pressed.connect(_on_train_focus)
	refs.btn_charm.pressed.connect(_on_train_charm)
	refs.btn_curiosity.pressed.connect(_on_train_curiosity)
	refs.btn_tasks.pressed.connect(_on_tasks)
	refs.btn_settings.pressed.connect(_on_settings)
	refs.btn_dialogue.pressed.connect(_on_dialogue)
	refs.btn_history.pressed.connect(_on_history)
	refs.btn_end.pressed.connect(_on_end_day)
	refs.modal_close.pressed.connect(_close_modal)

func _on_train_focus() -> void:
	chosen_stat = "focus"
	_refresh_train_buttons()

func _on_train_charm() -> void:
	chosen_stat = "charm"
	_refresh_train_buttons()

func _on_train_curiosity() -> void:
	chosen_stat = "curiosity"
	_refresh_train_buttons()

func _refresh_train_buttons() -> void:
	var map := {"focus": refs.btn_focus, "charm": refs.btn_charm, "curiosity": refs.btn_curiosity}
	for k in map:
		var b := map[k]
		var active := (k == chosen_stat)
		var style := b.get_theme_style_override("normal")
		if style == null:
			return
		var s := style.duplicate()
		if active:
			s.bg_color = Color(0.55, 0.38, 0.22)
			s.border_color = Color(1.0, 0.85, 0.45)
		else:
			s.bg_color = Color(0.30, 0.22, 0.30)
			s.border_color = Color(0.80, 0.58, 0.32)
		b.add_theme_style_override("normal", s)

# ---------------- timer ----------------

func _on_start() -> void:
	if timer_phase == "break":
		return
	if timer_phase == "ready":
		timer_phase = "focus"
		timer_remaining = float(state.settings.focus_minutes) * 60.0
		timer_running = true
	elif timer_phase == "focus":
		timer_running = true
	_update_timer_label()

func _on_pause() -> void:
	timer_running = false
	_update_timer_label()

func _on_reset() -> void:
	timer_running = false
	timer_phase = "ready"
	timer_remaining = float(state.settings.focus_minutes) * 60.0
	_update_timer_label()

func _on_timer_complete() -> void:
	if timer_phase == "focus":
		timer_running = false
		_grant_session()
		timer_phase = "break"
		timer_remaining = float(state.settings.break_minutes) * 60.0
		timer_running = true
		play_chime(chime_focus)
		_show_toast("Session complete! Break time.")
	elif timer_phase == "break":
		timer_running = false
		timer_phase = "ready"
		timer_remaining = float(state.settings.focus_minutes) * 60.0
		play_chime(chime_break)
		_show_toast("Break over. Ready when you are.")
	_update_timer_label()

func _update_timer_label() -> void:
	var m := int(timer_remaining / 60.0)
	var s := int(timer_remaining % 60.0)
	refs.timer_label.text = "%02d:%02d" % [m, s]
	var phase_text := "READY"
	if timer_phase == "focus":
		phase_text = "FOCUS" if timer_running else "PAUSED"
	elif timer_phase == "break":
		phase_text = "BREAK" if timer_running else "PAUSED"
	refs.phase_label.text = phase_text

# ---------------- stats / stages ----------------

func _grant_session() -> void:
	var s := state.stats
	var old_stage := _stage_index()
	s[chosen_stat] = int(s[chosen_stat]) + 1
	# spillover
	for k in ["focus", "charm", "curiosity"]:
		if k != chosen_stat:
			s[k] = int(s[k]) + (1 if randf() < 0.35 else 0)
	state.sessions = int(state.sessions) + 1
	state.daily_sessions = int(state.daily_sessions) + 1
	state.bond = int(state.bond) + 2
	var new_stage := _stage_index()
	_refresh_hud()
	if new_stage > old_stage:
		_apply_stage_visuals()
		play_chime(chime_stage)
		_show_toast("Tavi grew! Stage: " + STAGE_NAMES[new_stage] + "!")
		_add_history("Stage up: " + STAGE_NAMES[new_stage])
	else:
		_show_toast("+1 " + chosen_stat.capitalize() + "  (+2 Bond)")
	_add_history("Session #" + str(state.sessions) + " (" + chosen_stat + ")")
	persist()
	_check_ending()

func _stage_index() -> int:
	var n := int(state.sessions)
	var idx := 0
	for i in range(STAGE_THRESHOLDS.size()):
		if n >= STAGE_THRESHOLDS[i]:
			idx = i
	return idx

func _apply_stage_visuals() -> void:
	var idx := _stage_index()
	var scale := STAGE_SCALE[idx]
	var avi := refs.get("avi")
	if avi:
		 avi.scale = Vector3(scale, scale, scale)
	var wing_mat := refs.get("wing_mat")
	if wing_mat:
		wing_mat.albedo_color = STAGE_WING_COLORS[idx]
		wing_mat.emission_color = STAGE_WING_COLORS[idx]
	var body_mat := refs.get("body_mat")
	if body_mat:
		body_mat.albedo_color = STAGE_BODY_COLORS[idx]
		body_mat.emission_color = STAGE_BODY_COLORS[idx]
	var accessory := refs.get("accessory")
	if accessory:
		accessory.visible = idx >= 1
		accessory.scale = Vector3(1.0 + idx * 0.25, 1.0 + idx * 0.25, 1.0 + idx * 0.25)
	# room upgrades
	var lamp_light := refs.get("lamp_light")
	if lamp_light:
		lamp_light.light_energy = 2.2 + idx * 0.5
	# stage label
	refs.stage_label.text = STAGE_NAMES[idx]

# ---------------- HUD ----------------

func _refresh_hud() -> void:
	refs.day_label.text = "Day " + str(state.day)
	refs.streak_label.text = "Streak " + str(state.streak)
	refs.stage_label.text = STAGE_NAMES[_stage_index()]
	var s := state.stats
	refs.stat_label.text = "Focus " + str(s.focus) + "  Charm " + str(s.charm) + "  Curiosity " + str(s.curiosity) + "  Bond " + str(state.bond)

func _show_toast(text: String) -> void:
	refs.toast.text = text
	refs.toast.visible = true
	refs.toast_timer.start()

func _add_history(text: String) -> void:
	var entry := {"day": state.day, "text": text}
	state.history.append(entry)
	if state.history.size() > 60:
		state.history.pop_front()

# ---------------- dialogue arcs ----------------

const ARCS := [
	{
		"id": "lamp_secret",
		"title": "The Lamp's Secret",
		"steps": [
			{
				"speaker": "Tavi",
				"text": "There is a little door in the lampshade. Do you want to open it?",
				"choices": [
					{"label": "Yes, let's look", "flags": {"brave": 1, "restless": 1}, "bond": 3},
					{"label": "Not yet, I'm nervous", "flags": {"shy": 1, "calm": 1}, "bond": 2},
				]
			},
			{
				"speaker": "Tavi",
				"text": "Inside is a hoard of tiny stars. Should we keep them hidden?",
				"choices": [
					{"label": "Keep them hidden", "flags": {"guarded": 1}, "bond": 2},
					{"label": "Share them with the world", "flags": {"warm": 1}, "bond": 4},
				]
			},
		]
	},
	{
		"id": "night_sky",
		"title": "The Night Sky",
		"steps": [
			{
				"speaker": "Tavi",
				"text": "The stars outside are singing. Do you want to listen?",
				"choices": [
					{"label": "Yes, I want to hear", "flags": {"restless": 1, "warm": 1}, "bond": 3},
					{"label": "No, I'd rather stay close", "flags": {"calm": 1, "guarded": 1}, "bond": 2},
				]
			},
			{
				"speaker": "Tavi",
				"text": "The sky feels lonely. Should we try to reach it?",
				"choices": [
					{"label": "Reach for it", "flags": {"brave": 1, "restless": 1}, "bond": 3},
					{"label": "Stay safe here", "flags": {"shy": 1, "calm": 1}, "bond": 2},
				]
			},
		]
	},
	{
		"id": "the_desk",
		"title": "The Desk",
		"steps": [
			{
				"speaker": "Tavi",
				"text": "The desk is getting crowded. Should we clear it out?",
				"choices": [
					{"label": "Yes, let's tidy", "flags": {"brave": 1, "calm": 1}, "bond": 3},
					{"label": "Leave it as is", "flags": {"guarded": 1, "restless": 1}, "bond": 2},
				]
			},
			{
				"speaker": "Tavi",
				"text": "You work so hard. Should I help you?",
				"choices": [
					{"label": "Yes, always", "flags": {"warm": 1}, "bond": 4},
					{"label": "Only when I ask", "flags": {"guarded": 1}, "bond": 2},
				]
			},
		]
	},
]

func _on_dialogue() -> void:
	_close_modal()
	_open_arc_picker()

func _open_arc_picker() -> void:
	var box := refs.dialogue_box
	box.visible = true
	refs.speaker_label.text = "Tavi"
	refs.dialogue_text.text = "Choose a conversation arc:"
	_clear_choices()
	for i in range(ARCS.size()):
		var arc := ARCS[i]
		var b := _make_choice_button(arc.title + (" (done)" if arc.id in state.arcs_done else ""))
		b.pressed.connect(_on_arc_pick.bind(i))
		refs.choice_container.add_child(b)

func _on_arc_pick(i: int) -> void:
	arc_index = i
	arc_step = 0
	_show_arc_step()

func _show_arc_step() -> void:
	var arc := ARCS[arc_index]
	var step := arc.steps[arc_step]
	refs.speaker_label.text = step.speaker
	refs.dialogue_text.text = step.text
	_clear_choices()
	for j in range(step.choices.size()):
		var c := step.choices[j]
		var b := _make_choice_button(c.label)
		b.pressed.connect(_on_choice.bind(i, j))
		refs.choice_container.add_child(b)

func _on_choice(arc_i: int, choice_j: int) -> void:
	var arc := ARCS[arc_i]
	var step := arc.steps[arc_step]
	var c := step.choices[choice_j]
	for k in c.flags:
		state.flags[k] = int(state.flags.get(k, 0)) + int(c.flags[k])
	state.bond = int(state.bond) + int(c.bond)
	_add_history("Arc: " + arc.title + " — " + c.label)
	persist()
	_refresh_hud()
	play_chime(chime_break)
	arc_step += 1
	if arc_step < arc.steps.size():
		_show_arc_step()
	else:
		if arc.id not in state.arcs_done:
			state.arcs_done.append(arc.id)
		persist()
		_show_arc_complete(arc)

func _show_arc_complete(arc: Dictionary) -> void:
	refs.speaker_label.text = "Tavi"
	refs.dialogue_text.text = "Thank you. I feel warmer already. (Arc complete: " + arc.title + ")"
	_clear_choices()
	var b := _make_choice_button("Close")
	b.pressed.connect(_on_dialogue_close)
	refs.choice_container.add_child(b)

func _on_dialogue_close() -> void:
	refs.dialogue_box.visible = false
	_clear_choices()

func _clear_choices() -> void:
	for child in refs.choice_container.get_children():
		child.queue_free()

func _make_choice_button(text: String) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(0, 40)
	b.add_theme_font_size_override("font_size", 16)
	var s := StyleBoxFlat.new()
	s.bg_color = Color(0.24, 0.18, 0.28)
	s.border_color = Color(0.85, 0.60, 0.32)
	s.border_width_left = 2
	s.border_width_right = 2
	s.border_width_top = 2
	s.border_width_bottom = 2
	s.corner_radius_top_left = 8
	s.corner_radius_top_right = 8
	s.corner_radius_bottom_left = 8
	s.corner_radius_bottom_right = 8
	b.add_theme_style_override("normal", s)
	b.add_theme_color_override("font_color", Color(1.0, 0.9, 0.7))
	return b

# ---------------- tasks ----------------

func _on_tasks() -> void:
	_open_modal("To-Do List")
	var body := refs.modal_body
	_clear_modal_body()
	var add_row := HBoxContainer.new()
	var input := LineEdit.new()
	input.placeholder_text = "New task..."
	input.custom_minimum_size = Vector2(0, 40)
	input.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var add_btn := Button.new()
	add_btn.text = "Add"
	add_btn.custom_minimum_size = Vector2(90, 40)
	add_row.add_child(input)
	add_row.add_child(add_btn)
	body.add_child(add_row)
	add_btn.pressed.connect(_on_task_add.bind(input))
	for i in range(state.tasks.size()):
		var task := state.tasks[i]
		var row := HBoxContainer.new()
		var check := CheckBox.new()
		check.text = task.text + "  [" + task.priority + "]"
		check.button_pressed = task.done
		check.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		check.add_theme_font_size_override("font_size", 15)
		var prio := Button.new()
		prio.text = task.priority
		prio.custom_minimum_size = Vector2(90, 34)
		var del := Button.new()
		del.text = "X"
		del.custom_minimum_size = Vector2(44, 34)
		row.add_child(check)
		row.add_child(prio)
		row.add_child(del)
		body.add_child(row)
		check.toggled.connect(_on_task_toggle.bind(i))
		prio.pressed.connect(_on_task_prio.bind(i))
		del.pressed.connect(_on_task_delete.bind(i))

func _on_task_add(input: LineEdit) -> void:
	var text := input.text.strip_edges()
	if text == "":
		return
	state.tasks.append({"text": text, "done": false, "priority": "normal"})
	persist()
	_on_tasks()

func _on_task_toggle(i: int) -> void:
	var task := state.tasks[i]
	task.done = not task.done
	if task.done:
		state.stats[chosen_stat] = int(state.stats[chosen_stat]) + 1
		state.bond = int(state.bond) + 3
		_add_history("Task done: " + task.text)
		_show_toast("Task done! +1 " + chosen_stat + ", +3 Bond")
		_refresh_hud()
		persist()
	_on_tasks()

func _on_task_prio(i: int) -> void:
	var task := state.tasks[i]
	var order := ["low", "normal", "high"]
	var idx := order.find(task.priority)
	task.priority = order[(idx + 1) % order.size()]
	persist()
	_on_tasks()

func _on_task_delete(i: int) -> void:
	state.tasks.remove_at(i)
	persist()
	_on_tasks()

# ---------------- settings ----------------

func _on_settings() -> void:
	_open_modal("Settings")
	var body := refs.modal_body
	_clear_modal_body()
	var s := state.settings
	_add_setting_row("Focus minutes", "focus_minutes", 5, 60, s.focus_minutes)
	_add_setting_row("Break minutes", "break_minutes", 1, 30, s.break_minutes)
	_add_setting_row("Volume", "volume", 0.0, 1.0, s.volume)
	_add_setting_row("Daily goal", "daily_goal", 1, 6, state.daily_goal)
	var sound_row := HBoxContainer.new()
	var sound_label := Label.new()
	sound_label.text = "Sound"
	sound_label.custom_minimum_size = Vector2(160, 40)
	var sound_check := CheckBox.new()
	sound_check.text = "On"
	sound_check.button_pressed = s.sound
	sound_check.toggled.connect(_on_sound_toggled.bind(sound_check))
	sound_row.add_child(sound_label)
	sound_row.add_child(sound_check)
	body.add_child(sound_row)
	var diff_row := HBoxContainer.new()
	var diff_label := Label.new()
	diff_label.text = "Difficulty"
	diff_label.custom_minimum_size = Vector2(160, 40)
	var diff_btn := Button.new()
	diff_btn.text = s.difficulty
	diff_btn.custom_minimum_size = Vector2(160, 40)
	diff_btn.pressed.connect(_on_difficulty_cycle.bind(diff_btn))
	diff_row.add_child(diff_label)
	diff_row.add_child(diff_btn)
	body.add_child(diff_row)
	var save_btn := Button.new()
	save_btn.text = "Save & Close"
	save_btn.custom_minimum_size = Vector2(160, 44)
	save_btn.pressed.connect(_on_settings_save)
	body.add_child(save_btn)

func _add_setting_row(label_text: String, key: String, min_v: float, max_v: float, value: float) -> void:
	var row := HBoxContainer.new()
	var label := Label.new()
	label.text = label_text
	label.custom_minimum_size = Vector2(160, 40)
	var slider := HSlider.new()
	slider.min_value = min_v
	slider.max_value = max_v
	slider.step = 1.0 if max_v - min_v >= 10 else 0.05
	slider.value = value
	slider.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var val_label := Label.new()
	val_label.text = str(value)
	val_label.custom_minimum_size = Vector2(60, 40)
	slider.value_changed.connect(_on_setting_changed.bind(key, val_label))
	row.add_child(label)
	row.add_child(slider)
	row.add_child(val_label)
	refs.modal_body.add_child(row)

func _on_setting_changed(v: float, key: String, val_label: Label) -> void:
	if key == "daily_goal":
		state.daily_goal = int(v)
		val_label.text = str(int(v))
	else:
		state.settings[key] = v
		val_label.text = str(v)
	if key == "focus_minutes" and timer_phase == "ready":
		timer_remaining = v * 60.0
		_update_timer_label()

func _on_sound_toggled(checked: bool, check: CheckBox) -> void:
	state.settings.sound = checked

func _on_difficulty_cycle(btn: Button) -> void:
	var order := ["easy", "standard", "hard"]
	var cur := state.settings.difficulty
	var idx := order.find(cur)
	state.settings.difficulty = order[(idx + 1) % order.size()]
	btn.text = state.settings.difficulty
	var goal := {"easy": 2, "standard": 3, "hard": 4}
	state.daily_goal = goal[state.settings.difficulty]
	persist()

func _on_settings_save() -> void:
	persist()
	_close_modal()
	_show_toast("Settings saved.")

# ---------------- history ----------------

func _on_history() -> void:
	_open_modal("History")
	var body := refs.modal_body
	_clear_modal_body()
	if state.history.size() == 0:
		var empty := Label.new()
		empty.text = "No history yet. Complete a session to begin."
		body.add_child(empty)
		return
	for i in range(state.history.size() - 1, -1, -1):
		var entry := state.history[i]
		var label := Label.new()
		label.text = "Day " + str(entry.day) + " — " + entry.text
		label.add_theme_font_size_override("font_size", 14)
		label.autowrap_mode = TextServer.AUTOWRAP_WORD
		body.add_child(label)

# ---------------- modal helpers ----------------

func _open_modal(title: String) -> void:
	refs.modal_title.text = title
	refs.modal.visible = true
	refs.modal_body.visible = true
	refs.modal_scroll.visible = false

func _close_modal() -> void:
	refs.modal.visible = false

func _clear_modal_body() -> void:
	for child in refs.modal_body.get_children():
		child.queue_free()

# ---------------- day cycle ----------------

func _on_end_day() -> void:
	if timer_phase == "focus" and timer_running:
		_show_toast("Finish your session first.")
		return
	var goal := int(state.daily_goal)
	if int(state.daily_sessions) >= goal:
		state.day = int(state.day) + 1
		state.streak = int(state.streak) + 1
		state.best_streak = max(int(state.best_streak), int(state.streak))
		_add_history("Day " + str(state.day - 1) + " complete")
		_show_toast("Day complete! Streak " + str(state.streak) + ".")
	else:
		state.streak = 0
		_add_history("Day " + str(state.day) + " missed goal")
		_show_toast("Goal missed — streak reset.")
	state.daily_sessions = 0
	persist()
	_refresh_hud()
	_check_ending()

# ---------------- endings ----------------

func _personality_path() -> String:
	var f := state.flags
	var s := state.stats
	var warm := int(f.get("warm", 0))
	var guarded := int(f.get("guarded", 0))
	var calm := int(f.get("calm", 0))
	var restless := int(f.get("restless", 0))
	var focus := int(s.focus)
	var charm := int(s.charm)
	var curiosity := int(s.curiosity)
	if warm >= 2 and (focus + charm) >= 12:
		return "Luminous"
	if restless >= 2 and curiosity >= 8:
		return "Restless"
	if calm >= 2 or (focus >= 12 and restless <= 1):
		return "Quiet"
	if curiosity >= 10:
		return "Restless"
	if warm >= 2:
		return "Luminous"
	return "Quiet"

func _ending_id() -> String:
	var path := _personality_path()
	var bond := int(state.bond)
	var curiosity := int(state.stats.curiosity)
	var focus := int(state.stats.focus)
	if path == "Luminous" and bond >= 40:
		return "Dawn Keeper"
	if path == "Restless" or curiosity >= 14:
		return "Star Listener"
	if path == "Quiet" or focus >= 16:
		return "Ember Keeper"
	return "Ember Keeper"

func _check_ending() -> void:
	if state.ending != null:
		return
	if int(state.sessions) < 22:
		return
	if state.arcs_done.size() < 3:
		return
	var ending := _ending_id()
	state.ending = ending
	persist()
	_show_ending(ending)

func _show_ending(ending: String) -> void:
	_open_modal("Ending: " + ending)
	var body := refs.modal_body
	_clear_modal_body()
	var text := ""
	if ending == "Dawn Keeper":
		text = "Tavi unfolds her wings into a small dawn. She keeps the lamp lit for you, and the room glows with warmth. Hopeful and bright."
	elif ending == "Star Listener":
		text = "Tavi drifts toward the window, listening to the stars. She is free, but the desk is quieter without her. Bittersweet."
	else:
		text = "Tavi settles into the lamp, small and steady. She keeps the light low, a quiet flame. Bittersweet and quiet."
	var label := Label.new()
	label.text = text
	label.autowrap_mode = TextServer.AUTOWRAP_WORD
	label.add_theme_font_size_override("font_size", 18)
	body.add_child(label)
	var path_label := Label.new()
	path_label.text = "Path: " + _personality_path() + "  |  Bond: " + str(state.bond) + "  |  Days: " + str(state.day)
	path_label.add_theme_font_size_override("font_size", 15)
	body.add_child(path_label)
	var restart := Button.new()
	restart.text = "Start Over"
	restart.custom_minimum_size = Vector2(160, 44)
	restart.pressed.connect(_on_restart)
	body.add_child(restart)

func _on_restart() -> void:
	var save_system := load("res://Assets/Scripts/save_system.gd")
	save_system.delete_save()
	get_tree().reload_current_scene()

# ---------------- toast timer ----------------

func _on_toast_timer_timeout() -> void:
	refs.toast.visible = false

# ---------------- toast timer wiring ----------------

func _ready_toast() -> void:
	refs.toast_timer.timeout.connect(_on_toast_timer_timeout)
