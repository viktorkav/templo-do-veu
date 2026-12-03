shader_type sky;
#include "res://render/cosmos.gdshaderinc"
void sky() {
	if (AT_CUBEMAP_PASS) {
		// Ambient and reflections take the broad shape of the band: warm from the core, cool elsewhere.
		COLOR = sky_glow(EYEDIR, 5.5);
	} else {
		COLOR = firmament(EYEDIR, 0.0);
	}
}
