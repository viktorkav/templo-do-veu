extends RefCounted

const RUN_STICK_THRESHOLD := 0.75

static func install() -> void:
	bind("forward", KEY_W, JOY_BUTTON_DPAD_UP, JOY_AXIS_LEFT_Y, -1)
	bind("back", KEY_S, JOY_BUTTON_DPAD_DOWN, JOY_AXIS_LEFT_Y, 1)
	bind("left", KEY_A, JOY_BUTTON_DPAD_LEFT, JOY_AXIS_LEFT_X, -1)
	bind("right", KEY_D, JOY_BUTTON_DPAD_RIGHT, JOY_AXIS_LEFT_X, 1)
	bind("camera_left", 0, -1, JOY_AXIS_RIGHT_X, -1)
	bind("camera_right", 0, -1, JOY_AXIS_RIGHT_X, 1)
	bind("camera_up", 0, -1, JOY_AXIS_RIGHT_Y, -1)
	bind("camera_down", 0, -1, JOY_AXIS_RIGHT_Y, 1)
	bind("sprint", KEY_SHIFT, JOY_BUTTON_LEFT_STICK)
	bind("roll", KEY_SPACE, JOY_BUTTON_B)
	bind("attack", 0, JOY_BUTTON_RIGHT_SHOULDER, JOY_AXIS_TRIGGER_RIGHT)
	var click := InputEventMouseButton.new()
	click.button_index = MOUSE_BUTTON_LEFT
	InputMap.action_add_event("attack", click)
	bind("parry", KEY_F, JOY_BUTTON_Y)
	bind("guard", KEY_G, JOY_BUTTON_LEFT_SHOULDER, JOY_AXIS_TRIGGER_LEFT)
	bind("lock", KEY_Q, JOY_BUTTON_RIGHT_STICK)
	var middle := InputEventMouseButton.new()
	middle.button_index = MOUSE_BUTTON_MIDDLE
	InputMap.action_add_event("lock", middle)
	bind("potion", KEY_E, JOY_BUTTON_X)
	bind("pause_game", KEY_ESCAPE, JOY_BUTTON_START)
	bind("hide_hud", KEY_H)
	bind("continue_game", KEY_ENTER, JOY_BUTTON_A)

static func bind(action: StringName, key: int, button := -1, axis := -1, axis_direction := 1) -> void:
	InputMap.add_action(action, 0.22)
	if key:
		var keyboard := InputEventKey.new()
		keyboard.physical_keycode = key
		InputMap.action_add_event(action, keyboard)
	if button >= 0:
		var gamepad := InputEventJoypadButton.new()
		gamepad.button_index = button
		gamepad.device = -1
		InputMap.action_add_event(action, gamepad)
	if axis >= 0:
		var gamepad_axis := InputEventJoypadMotion.new()
		gamepad_axis.axis = axis
		gamepad_axis.axis_value = axis_direction
		gamepad_axis.device = -1
		InputMap.action_add_event(action, gamepad_axis)

static func read() -> Dictionary:
	var keyboard := Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_A) \
		or Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_D)
	var move := Input.get_vector("left", "right", "forward", "back")
	return {
		"move": move,
		"look": Input.get_vector("camera_left", "camera_right", "camera_up", "camera_down"),
		"sprint": Input.is_action_pressed("sprint") or (not keyboard and move.length() >= RUN_STICK_THRESHOLD),
		"roll": Input.is_action_just_pressed("roll"),
		"attack": Input.is_action_just_pressed("attack"),
		"parry": Input.is_action_just_pressed("parry"),
		"guard": Input.is_action_pressed("guard"),
		"lock": Input.is_action_just_pressed("lock"),
		"potion": Input.is_action_just_pressed("potion"),
		"pause": Input.is_action_just_pressed("pause_game"),
		"hud": Input.is_action_just_pressed("hide_hud"),
		"continue": Input.is_action_just_pressed("continue_game"),
	}
