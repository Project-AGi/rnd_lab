extends RefCounted

# Procedural scene builder for Lumen's Lamp.
# build(root) constructs the whole world + HUD from primitives and returns a refs dict.

static func build(root: Node3D) -> Dictionary:
	var refs := {}
	var world := Node3D.new()
	world.name = "World"
	root.add_child(world)

	# --- Lighting ---
	var ambient := AmbientLight3D.new()
	ambient.light_color = Color(0.55, 0.5, 0.62)
	ambient.light_energy = 0.55
	world.add_child(ambient)

	var key := DirectionalLight3D.new()
	key.rotation_degrees = Vector3(-55, 35, 0)
	key.light_color = Color(1.0, 0.82, 0.55)
	key.light_energy = 1.1
	world.add_child(key)

	var lamp_light := OmniLight3D.new()
	lamp_light.name = "LampLight"
	lamp_light.position = Vector3(0.0, 1.55, 0.0)
	lamp_light.light_color = Color(1.0, 0.72, 0.35)
	lamp_light.light_energy = 2.2
	lamp_light.omni_attenuation = 1.6
	lamp_light.shadow_enabled = true
	world.add_child(lamp_light)

	# --- Room ---
	var floor_mat := StandardMaterial3D.new()
	floor_mat.albedo_color = Color(0.42, 0.32, 0.26)
	floor_mat.roughness = 0.9
	var floor_mesh := MeshInstance3D.new()
	var floor_plane := PlaneMesh.new()
	floor_plane.size = Vector2(10.0, 10.0)
	floor_mesh.mesh = floor_plane
	floor_mesh.material_override = floor_mat
	floor_mesh.rotation_degrees = Vector3(-90, 0, 0)
	world.add_child(floor_mesh)

	var wall_mat := StandardMaterial3D.new()
	wall_mat.albedo_color = Color(0.62, 0.55, 0.66)
	wall_mat.roughness = 0.95
	for i in range(2):
		var wall := MeshInstance3D.new()
		var wp := PlaneMesh.new()
		wp.size = Vector2(10.0, 5.0)
		wall.mesh = wp
		wall.material_override = wall_mat
		if i == 0:
			wall.position = Vector3(0, 2.5, -3.2)
			wall.rotation_degrees = Vector3(0, 0, 0)
		else:
			wall.position = Vector3(-4.6, 2.5, 0)
			wall.rotation_degrees = Vector3(0, 90, 0)
		world.add_child(wall)

	# Rug
	var rug := MeshInstance3D.new()
	var rug_cyl := CylinderMesh.new()
	rug_cyl.top_radius = 1.5
	rug_cyl.bottom_radius = 1.5
	rug_cyl.height = 0.06
	rug.mesh = rug_cyl
	var rug_mat := StandardMaterial3D.new()
	rug_mat.albedo_color = Color(0.55, 0.28, 0.34)
	rug.material_override = rug_mat
	rug.position = Vector3(0, 0.03, 1.4)
	world.add_child(rug)

	# Window with night sky
	var window_frame := MeshInstance3D.new()
	var wf := BoxMesh.new()
	wf.size = Vector3(1.9, 1.5, 0.12)
	window_frame.mesh = wf
	var wf_mat := StandardMaterial3D.new()
	wf_mat.albedo_color = Color(0.32, 0.26, 0.34)
	window_frame.material_override = wf_mat
	window_frame.position = Vector3(0, 2.6, -3.12)
	world.add_child(window_frame)
	var sky := MeshInstance3D.new()
	var sky_plane := PlaneMesh.new()
	sky_plane.size = Vector2(1.6, 1.2)
	sky.mesh = sky_plane
	var sky_mat := StandardMaterial3D.new()
	sky_mat.albedo_color = Color(0.08, 0.10, 0.28)
	sky_mat.emission_color = Color(0.16, 0.20, 0.55)
	sky_mat.emission_energy_multiplier = 1.4
	sky.material_override = sky_mat
	sky.position = Vector3(0, 2.6, -3.05)
	world.add_child(sky)
	# Stars
	var star_mat := StandardMaterial3D.new()
	star_mat.albedo_color = Color(1, 1, 1)
	star_mat.emission_color = Color(1, 1, 1)
	star_mat.emission_energy_multiplier = 2.0
	var star_rng := RandomNumberGenerator.new()
	star_rng.seed = 42
	for i in range(14):
		var star := MeshInstance3D.new()
		var sp := SphereMesh.new()
		sp.radius = 0.018
		sp.height = 0.036
		star.mesh = sp
		star.material_override = star_mat
		star.position = Vector3(star_rng.randf_range(-0.7, 0.7), 2.6 + star_rng.randf_range(-0.5, 0.5), -3.0)
		world.add_child(star)

	# Shelf + plant
	var shelf := MeshInstance3D.new()
	var sh := BoxMesh.new()
	sh.size = Vector3(2.2, 0.09, 0.5)
	shelf.mesh = sh
	var sh_mat := StandardMaterial3D.new()
	sh_mat.albedo_color = Color(0.36, 0.27, 0.22)
	shelf.material_override = sh_mat
	shelf.position = Vector3(-2.4, 2.1, -2.95)
	world.add_child(shelf)
	var plant_pot := MeshInstance3D.new()
	var pp := CylinderMesh.new()
	pp.top_radius = 0.16
	pp.bottom_radius = 0.12
	pp.height = 0.28
	plant_pot.mesh = pp
	var pp_mat := StandardMaterial3D.new()
	pp_mat.albedo_color = Color(0.55, 0.32, 0.24)
	plant_pot.material_override = pp_mat
	plant_pot.position = Vector3(-2.4, 2.32, -2.95)
	world.add_child(plant_pot)
	var leaf := MeshInstance3D.new()
	var leaf_sph := SphereMesh.new()
	leaf_sph.radius = 0.22
	leaf_sph.height = 0.5
	leaf.mesh = leaf_sph
	var leaf_mat := StandardMaterial3D.new()
	leaf_mat.albedo_color = Color(0.24, 0.45, 0.28)
	leaf.material_override = leaf_mat
	leaf.position = Vector3(-2.4, 2.62, -2.95)
	world.add_child(leaf)

	# --- Desk ---
	var desk := Node3D.new()
	desk.name = "Desk"
	desk.position = Vector3(0, 0, -1.6)
	world.add_child(desk)

	var desk_mat := StandardMaterial3D.new()
	desk_mat.albedo_color = Color(0.38, 0.27, 0.20)
	desk_mat.roughness = 0.75
	var top := MeshInstance3D.new()
	var top_box := BoxMesh.new()
	top_box.size = Vector3(2.6, 0.12, 1.1)
	top.mesh = top_box
	top.material_override = desk_mat
	top.position = Vector3(0, 0.95, 0)
	desk.add_child(top)
	for sx in [-1.15, 1.15]:
		for sz in [-0.42, 0.42]:
			var leg := MeshInstance3D.new()
			var leg_box := BoxMesh.new()
			leg_box.size = Vector3(0.12, 0.9, 0.12)
			leg.mesh = leg_box
			leg.material_override = desk_mat
			leg.position = Vector3(sx, 0.45, sz)
			desk.add_child(leg)

	# Books on desk
	var book_colors := [Color(0.55, 0.30, 0.30), Color(0.28, 0.42, 0.55), Color(0.40, 0.45, 0.28)]
	for i in range(3):
		var book := MeshInstance3D.new()
		var bb := BoxMesh.new()
		bb.size = Vector3(0.42, 0.07, 0.3)
		book.mesh = bb
		var bm := StandardMaterial3D.new()
		bm.albedo_color = book_colors[i]
		book.material_override = bm
		book.position = Vector3(-0.85, 1.06 + i * 0.075, -0.18)
		book.rotation_degrees = Vector3(0, 6 * i, 0)
		desk.add_child(book)

	# Lamp (the home of Tavi)
	var lamp := Node3D.new()
	lamp.name = "Lamp"
	lamp.position = Vector3(0.55, 1.01, -0.15)
	desk.add_child(lamp)
	var lamp_metal := StandardMaterial3D.new()
	lamp_metal.albedo_color = Color(0.22, 0.20, 0.26)
	lamp_metal.metallic = 0.6
	lamp_metal.roughness = 0.4
	var lamp_base := MeshInstance3D.new()
	var lb := CylinderMesh.new()
	lb.top_radius = 0.16
	lb.bottom_radius = 0.2
	lb.height = 0.08
	lamp_base.mesh = lb
	lamp_base.material_override = lamp_metal
	lamp_base.position = Vector3(0, 0.04, 0)
	lamp.add_child(lamp_base)
	var lamp_stem := MeshInstance3D.new()
	var ls := CylinderMesh.new()
	ls.top_radius = 0.035
	ls.bottom_radius = 0.035
	ls.height = 0.55
	lamp_stem.mesh = ls
	lamp_stem.material_override = lamp_metal
	lamp_stem.position = Vector3(0, 0.34, 0)
	lamp.add_child(lamp_stem)
	var shade := MeshInstance3D.new()
	var shade_cyl := CylinderMesh.new()
	shade_cyl.top_radius = 0.10
	shade_cyl.bottom_radius = 0.26
	shade_cyl.height = 0.34
	shade.mesh = shade_cyl
	var shade_mat := StandardMaterial3D.new()
	shade_mat.albedo_color = Color(0.95, 0.62, 0.28)
	shade_mat.emission_color = Color(1.0, 0.55, 0.18)
	shade_mat.emission_energy_multiplier = 0.9
	shade_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	shade_mat.alpha = 0.85
	shade.material_override = shade_mat
	shade.position = Vector3(0, 0.72, 0)
	lamp.add_child(shade)
	var bulb := MeshInstance3D.new()
	var bulb_sph := SphereMesh.new()
	bulb_sph.radius = 0.09
	bulb.mesh = bulb_sph
	var bulb_mat := StandardMaterial3D.new()
	bulb_mat.albedo_color = Color(1, 0.9, 0.6)
	bulb_mat.emission_color = Color(1, 0.75, 0.3)
	bulb_mat.emission_energy_multiplier = 2.5
	bulb.material_override = bulb_mat
	bulb.position = Vector3(0, 0.66, 0)
	lamp.add_child(bulb)

	# Tavi (moth) — inside the lamp shade
	var avi := Node3D.new()
	avi.name = "Tavi"
	avi.position = Vector3(0.55, 1.72, -1.75)
	world.add_child(avi)
	var avi_body := MeshInstance3D.new()
	var body_sph := SphereMesh.new()
	body_sph.radius = 0.09
	avi_body.mesh = body_sph
	var body_mat := StandardMaterial3D.new()
	body_mat.albedo_color = Color(0.95, 0.78, 0.45)
	body_mat.emission_color = Color(1.0, 0.65, 0.25)
	body_mat.emission_energy_multiplier = 1.6
	avi_body.material_override = body_mat
	avi.add_child(avi_body)
	var wing_mat := StandardMaterial3D.new()
	wing_mat.albedo_color = Color(0.98, 0.72, 0.35)
	wing_mat.emission_color = Color(1.0, 0.62, 0.22)
	wing_mat.emission_energy_multiplier = 1.8
	wing_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	wing_mat.alpha = 0.85
	wing_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	var wing_left := MeshInstance3D.new()
	var wing_plane := PlaneMesh.new()
	wing_plane.size = Vector2(0.34, 0.26)
	wing_left.mesh = wing_plane
	wing_left.material_override = wing_mat
	wing_left.position = Vector3(-0.18, 0.02, 0.0)
	wing_left.rotation_degrees = Vector3(0, 0, 18)
	avi.add_child(wing_left)
	var wing_right := MeshInstance3D.new()
	wing_right.mesh = wing_plane
	wing_right.material_override = wing_mat
	wing_right.position = Vector3(0.18, 0.02, 0.0)
	wing_right.rotation_degrees = Vector3(0, 0, -18)
	avi.add_child(wing_right)
	# Antennae
	for sx in [-1, 1]:
		var ant := MeshInstance3D.new()
		var ant_cyl := CylinderMesh.new()
		ant_cyl.top_radius = 0.008
		ant_cyl.bottom_radius = 0.008
		ant_cyl.height = 0.22
		ant.mesh = ant_cyl
		var ant_mat := StandardMaterial3D.new()
		ant_mat.albedo_color = Color(0.9, 0.7, 0.4)
		ant.material_override = ant_mat
		ant.position = Vector3(0.05 * sx, 0.14, 0.0)
		ant.rotation_degrees = Vector3(0, 0, -30 * sx)
		avi.add_child(ant)
	# Antenna tips
	for sx in [-1, 1]:
		var tip := MeshInstance3D.new()
		var tip_sph := SphereMesh.new()
		tip_sph.radius = 0.025
		tip.mesh = tip_sph
		var tip_mat := StandardMaterial3D.new()
		tip_mat.albedo_color = Color(1, 0.8, 0.4)
		tip_mat.emission_color = Color(1, 0.7, 0.3)
		tip_mat.emission_energy_multiplier = 2.0
		tip.material_override = tip_mat
		tip.position = Vector3(0.14 * sx, 0.26, 0.0)
		avi.add_child(tip)

	# Accessory node (hidden until stage 2+)
	var accessory := MeshInstance3D.new()
	var acc_sph := SphereMesh.new()
	acc_sph.radius = 0.05
	accessory.mesh = acc_sph
	var acc_mat := StandardMaterial3D.new()
	acc_mat.albedo_color = Color(0.98, 0.85, 0.35)
	acc_mat.emission_color = Color(1, 0.8, 0.3)
	acc_mat.emission_energy_multiplier = 1.5
	accessory.material_override = acc_mat
	accessory.position = Vector3(0, 0.30, 0)
	accessory.visible = false
	avi.add_child(accessory)

	# --- Camera ---
	var cam := Camera3D.new()
	cam.name = "Camera"
	cam.position = Vector3(0, 2.4, 3.6)
	cam.rotation_degrees = Vector3(-14, 0, 0)
	world.add_child(cam)

	# --- HUD (CanvasLayer) ---
	var hud := CanvasLayer.new()
	hud.name = "HUD"
	root.add_child(hud)
	var hud_root := Control.new()
	hud_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	hud.add_child(hud_root)

	var top_bar := Panel.new()
	top_bar.set_anchors_preset(Control.PRESET_TOP_WIDE)
	top_bar.offset_top = 0
	top_bar.offset_bottom = 64
	var top_style := StyleBoxFlat.new()
	top_style.bg_color = Color(0.10, 0.09, 0.14, 0.92)
	top_style.border_color = Color(0.55, 0.42, 0.28)
	top_style.border_width_bottom = 2
	top_bar.add_theme_style_override("panel", top_style)
	hud_root.add_child(top_bar)

	var day_label := Label.new()
	day_label.text = "Day 1"
	day_label.position = Vector2(18, 10)
	day_label.size = Vector2(160, 44)
	day_label.add_theme_font_size_override("font_size", 24)
	day_label.add_theme_color_override("font_color", Color(1.0, 0.85, 0.55))
	top_bar.add_child(day_label)

	var streak_label := Label.new()
	streak_label.text = "Streak 0"
	streak_label.position = Vector2(190, 10)
	streak_label.size = Vector2(160, 44)
	streak_label.add_theme_font_size_override("font_size", 20)
	streak_label.add_theme_color_override("font_color", Color(0.85, 0.78, 0.95))
	top_bar.add_child(streak_label)

	var stage_label := Label.new()
	stage_label.text = "Hatchling"
	stage_label.position = Vector2(360, 10)
	stage_label.size = Vector2(200, 44)
	stage_label.add_theme_font_size_override("font_size", 20)
	stage_label.add_theme_color_override("font_color", Color(0.95, 0.72, 0.45))
	top_bar.add_child(stage_label)

	var stat_label := Label.new()
	stat_label.text = "Focus 0  Charm 0  Curiosity 0"
	stat_label.position = Vector2(580, 10)
	stat_label.size = Vector2(520, 44)
	stat_label.add_theme_font_size_override("font_size", 18)
	stat_label.add_theme_color_override("font_color", Color(0.9, 0.9, 0.95))
	top_bar.add_child(stat_label)

	# Timer panel
	var timer_panel := Panel.new()
	timer_panel.set_anchors_preset(Control.PRESET_CENTER_TOP)
	timer_panel.offset_top = 76
	timer_panel.offset_bottom = 176
	timer_panel.offset_left = -220
	timer_panel.offset_right = 220
	var timer_style := StyleBoxFlat.new()
	timer_style.bg_color = Color(0.12, 0.10, 0.18, 0.90)
	timer_style.border_color = Color(0.85, 0.60, 0.30)
	timer_style.border_width_left = 2
	timer_style.border_width_right = 2
	timer_style.border_width_top = 2
	timer_style.border_width_bottom = 2
	timer_style.corner_radius_top_left = 10
	timer_style.corner_radius_top_right = 10
	timer_style.corner_radius_bottom_left = 10
	timer_style.corner_radius_bottom_right = 10
	timer_panel.add_theme_style_override("panel", timer_style)
	hud_root.add_child(timer_panel)

	var timer_label := Label.new()
	timer_label.text = "25:00"
	timer_label.set_anchors_preset(Control.PRESET_CENTER)
	timer_label.offset_left = -130
	timer_label.offset_right = 130
	timer_label.offset_top = -34
	timer_label.offset_bottom = 6
	timer_label.add_theme_font_size_override("font_size", 46)
	timer_label.add_theme_color_override("font_color", Color(1.0, 0.88, 0.6))
	timer_panel.add_child(timer_label)
	var phase_label := Label.new()
	phase_label.text = "READY"
	phase_label.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	phase_label.offset_left = -130
	phase_label.offset_right = 130
	phase_label.offset_top = -30
	phase_label.offset_bottom = -6
	phase_label.add_theme_font_size_override("font_size", 16)
	phase_label.add_theme_color_override("font_color", Color(0.75, 0.85, 0.95))
	timer_panel.add_child(phase_label)

	# Controls row
	var controls := HBoxContainer.new()
	controls.set_anchors_preset(Control.PRESET_CENTER_TOP)
	controls.offset_top = 186
	controls.offset_bottom = 246
	controls.offset_left = -260
	controls.offset_right = 260
	controls.add_theme_constant_override("separation", 10)
	hud_root.add_child(controls)

	func mk_button(text: String, w: float) -> Button:
		var b := Button.new()
		b.text = text
		b.custom_minimum_size = Vector2(w, 52)
		b.add_theme_font_size_override("font_size", 18)
		var bs := StyleBoxFlat.new()
		bs.bg_color = Color(0.30, 0.22, 0.30)
		bs.border_color = Color(0.80, 0.58, 0.32)
		bs.border_width_left = 2
		bs.border_width_right = 2
		bs.border_width_top = 2
		bs.border_width_bottom = 2
		bs.corner_radius_top_left = 8
		bs.corner_radius_top_right = 8
		bs.corner_radius_bottom_left = 8
		bs.corner_radius_bottom_right = 8
		b.add_theme_style_override("normal", bs)
		var hov := bs.duplicate()
		hov.bg_color = Color(0.42, 0.30, 0.38)
		b.add_theme_style_override("hover", hov)
		var dis := bs.duplicate()
		dis.bg_color = Color(0.20, 0.16, 0.22)
		b.add_theme_style_override("disabled", dis)
		b.add_theme_color_override("font_color", Color(1.0, 0.9, 0.7))
		return b

	var btn_start := mk_button("Start", 130)
	var btn_pause := mk_button("Pause", 130)
	var btn_reset := mk_button("Reset", 110)
	controls.add_child(btn_start)
	controls.add_child(btn_pause)
	controls.add_child(btn_reset)

	# Train picker
	var train_panel := Panel.new()
	train_panel.set_anchors_preset(Control.PRESET_CENTER_TOP)
	train_panel.offset_top = 258
	train_panel.offset_bottom = 320
	train_panel.offset_left = -260
	train_panel.offset_right = 260
	var train_style := StyleBoxFlat.new()
	train_style.bg_color = Color(0.10, 0.09, 0.14, 0.85)
	train_style.corner_radius_top_left = 10
	train_style.corner_radius_top_right = 10
	train_style.corner_radius_bottom_left = 10
	train_style.corner_radius_bottom_right = 10
	train_panel.add_theme_style_override("panel", train_style)
	hud_root.add_child(train_panel)
	var train_label := Label.new()
	train_label.text = "Train:"
	train_label.position = Vector2(12, 14)
	train_label.size = Vector2(70, 30)
	train_label.add_theme_font_size_override("font_size", 16)
	train_label.add_theme_color_override("font_color", Color(0.9, 0.85, 0.75))
	train_panel.add_child(train_label)
	var btn_focus := mk_button("Focus", 90)
	var btn_charm := mk_button("Charm", 90)
	var btn_curiosity := mk_button("Curiosity", 110)
	btn_focus.position = Vector2(84, 12)
	btn_charm.position = Vector2(176, 12)
	btn_curiosity.position = Vector2(268, 12)
	train_panel.add_child(btn_focus)
	train_panel.add_child(btn_charm)
	train_panel.add_child(btn_curiosity)

	# Bottom bar: tasks / settings / dialogue / history
	var bottom_bar := HBoxContainer.new()
	bottom_bar.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	bottom_bar.offset_top = -64
	bottom_bar.offset_bottom = 0
	bottom_bar.add_theme_constant_override("separation", 10)
	hud_root.add_child(bottom_bar)
	var btn_tasks := mk_button("Tasks", 110)
	var btn_settings := mk_button("Settings", 120)
	var btn_dialogue := mk_button("Talk", 110)
	var btn_history := mk_button("History", 110)
	var btn_end := mk_button("End Day", 110)
	bottom_bar.add_child(btn_tasks)
	bottom_bar.add_child(btn_settings)
	bottom_bar.add_child(btn_dialogue)
	bottom_bar.add_child(btn_history)
	bottom_bar.add_child(btn_end)

	# Dialogue box
	var dialogue_box := Panel.new()
	dialogue_box.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	dialogue_box.offset_top = -260
	dialogue_box.offset_bottom = -64
	dialogue_box.offset_left = 24
	dialogue_box.offset_right = -24
	var d_style := StyleBoxFlat.new()
	d_style.bg_color = Color(0.10, 0.08, 0.14, 0.94)
	d_style.border_color = Color(0.80, 0.58, 0.30)
	d_style.border_width_left = 2
	d_style.border_width_right = 2
	d_style.border_width_top = 2
	d_style.border_width_bottom = 2
	d_style.corner_radius_top_left = 12
	d_style.corner_radius_top_right = 12
	d_style.corner_radius_bottom_left = 12
	d_style.corner_radius_bottom_right = 12
	dialogue_box.add_theme_style_override("panel", d_style)
	dialogue_box.visible = false
	hud_root.add_child(dialogue_box)
	var speaker_label := Label.new()
	speaker_label.text = "Tavi"
	speaker_label.position = Vector2(20, 12)
	speaker_label.size = Vector2(200, 30)
	speaker_label.add_theme_font_size_override("font_size", 20)
	speaker_label.add_theme_color_override("font_color", Color(1.0, 0.78, 0.45))
	dialogue_box.add_child(speaker_label)
	var dialogue_text := Label.new()
	dialogue_text.text = ""
	dialogue_text.set_anchors_preset(Control.PRESET_TOP_WIDE)
	dialogue_text.offset_top = 46
	dialogue_text.offset_bottom = 120
	dialogue_text.offset_left = 20
	dialogue_text.offset_right = -20
	dialogue_text.autowrap_mode = TextServer.AUTOWRAP_WORD
	dialogue_text.add_theme_font_size_override("font_size", 18)
	dialogue_text.add_theme_color_override("font_color", Color(0.95, 0.92, 0.85))
	dialogue_box.add_child(dialogue_text)
	var choice_container := VBoxContainer.new()
	choice_container.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	choice_container.offset_top = -130
	choice_container.offset_bottom = -10
	choice_container.offset_left = 20
	choice_container.offset_right = -20
	choice_container.add_theme_constant_override("separation", 6)
	dialogue_box.add_child(choice_container)

	# Toast / feedback label
	var toast := Label.new()
	toast.text = ""
	toast.set_anchors_preset(Control.PRESET_CENTER_TOP)
	toast.offset_top = 330
	toast.offset_bottom = 370
	toast.offset_left = -260
	toast.offset_right = 260
	toast.add_theme_font_size_override("font_size", 20)
	toast.add_theme_color_override("font_color", Color(1.0, 0.95, 0.7))
	toast.visible = false
	hud_root.add_child(toast)

	# Modal panel (tasks / settings / history / endings)
	var modal := Panel.new()
	modal.set_anchors_preset(Control.PRESET_CENTER)
	modal.offset_left = -360
	modal.offset_right = 360
	modal.offset_top = -260
	modal.offset_bottom = 260
	var m_style := StyleBoxFlat.new()
	m_style.bg_color = Color(0.09, 0.08, 0.13, 0.97)
	m_style.border_color = Color(0.80, 0.58, 0.30)
	m_style.border_width_left = 2
	m_style.border_width_right = 2
	m_style.border_width_top = 2
	m_style.border_width_bottom = 2
	m_style.corner_radius_top_left = 14
	m_style.corner_radius_top_right = 14
	m_style.corner_radius_bottom_left = 14
	m_style.corner_radius_bottom_right = 14
	modal.add_theme_style_override("panel", m_style)
	modal.visible = false
	hud_root.add_child(modal)
	var modal_title := Label.new()
	modal_title.text = ""
	modal_title.position = Vector2(20, 14)
	modal_title.size = Vector2(640, 36)
	modal_title.add_theme_font_size_override("font_size", 26)
	modal_title.add_theme_color_override("font_color", Color(1.0, 0.82, 0.5))
	modal.add_child(modal_title)
	var modal_body := VBoxContainer.new()
	modal_body.set_anchors_preset(Control.PRESET_FULL_RECT)
	modal_body.offset_top = 56
	modal_body.offset_bottom = -56
	modal_body.offset_left = 20
	modal_body.offset_right = -20
	modal_body.add_theme_constant_override("separation", 6)
	modal.add_child(modal_body)
	var modal_close := mk_button("Close", 120)
	modal_close.position = Vector2(20, 0)
	modal_close.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	modal_close.offset_top = -46
	modal_close.offset_bottom = -6
	modal.add_child(modal_close)

	# Scroll container for modal body
	var modal_scroll := ScrollContainer.new()
	modal_scroll.set_anchors_preset(Control.PRESET_FULL_RECT)
	modal_scroll.offset_top = 56
	modal_scroll.offset_bottom = -56
	modal_scroll.offset_left = 20
	modal_scroll.offset_right = -20
	modal.add_child(modal_scroll)
	modal_body.visible = false

	# Toast timer label
	var toast_timer := Timer.new()
	toast_timer.one_shot = true
	toast_timer.wait_time = 2.2
	toast_timer.autostart = false
	hud_root.add_child(toast_timer)

	refs = {
		"world": world,
		"avi": avi,
		"wing_left": wing_left,
		"wing_right": wing_right,
		"wing_mat": wing_mat,
		"body_mat": body_mat,
		"accessory": accessory,
		"lamp_light": lamp_light,
		"bulb": bulb,
		"bulb_mat": bulb_mat,
		"shade_mat": shade_mat,
		"day_label": day_label,
		"streak_label": streak_label,
		"stage_label": stage_label,
		"stat_label": stat_label,
		"timer_label": timer_label,
		"phase_label": phase_label,
		"btn_start": btn_start,
		"btn_pause": btn_pause,
		"btn_reset": btn_reset,
		"btn_focus": btn_focus,
		"btn_charm": btn_charm,
		"btn_curiosity": btn_curiosity,
		"btn_tasks": btn_tasks,
		"btn_settings": btn_settings,
		"btn_dialogue": btn_dialogue,
		"btn_history": btn_history,
		"btn_end": btn_end,
		"dialogue_box": dialogue_box,
		"speaker_label": speaker_label,
		"dialogue_text": dialogue_text,
		"choice_container": choice_container,
		"toast": toast,
		"toast_timer": toast_timer,
		"modal": modal,
		"modal_title": modal_title,
		"modal_body": modal_body,
		"modal_scroll": modal_scroll,
		"modal_close": modal_close,
	}
	return refs
