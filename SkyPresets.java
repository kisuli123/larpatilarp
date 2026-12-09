package fi.larp.cosmetics.effects;

import fi.larp.cosmetics.CosmeticConfig;
import net.minecraft.client.render.state.SkyRenderState;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Personal sky presets (only you see your own sky). Colors keep vanilla day/night brightness. */
public final class SkyPresets {
	private record Preset(int sky, int sunrise, float stars) {
	}

	private static final Map<String, Preset> PRESETS = new LinkedHashMap<>();

	static {
		PRESETS.put("sunset", new Preset(0xF08A5D, 0xFF5E78, -1f));
		PRESETS.put("neon", new Preset(0xB400FF, 0x00FFD5, 0.8f));
		PRESETS.put("ice", new Preset(0x7FE7FF, 0xFFFFFF, -1f));
		PRESETS.put("blood", new Preset(0xB01020, 0xFF2030, -1f));
		PRESETS.put("galaxy", new Preset(0x2A0F5C, 0xC070FF, 1.0f));
		PRESETS.put("aurora", new Preset(0x1FD68A, 0x40FFC0, 0.9f));   // slowly pulsing green
		PRESETS.put("rainbow", new Preset(0xFF0000, 0xFFFFFF, 0.5f));  // hue cycles over time
	}

	/** "off" first, then every preset. Used by the menu button. */
	public static final List<String> IDS;

	static {
		java.util.ArrayList<String> ids = new java.util.ArrayList<>();
		ids.add("off");
		ids.addAll(PRESETS.keySet());
		IDS = List.copyOf(ids);
	}

	private SkyPresets() {
	}

	/** Called at the end of SkyRendering.updateRenderState. */
	public static void apply(SkyRenderState state) {
		Preset p = PRESETS.get(CosmeticConfig.INSTANCE.sky);
		if (p == null || state.skybox == null) {
			return;
		}
		String skybox = state.skybox.name();
		if (skybox.equals("END") || skybox.equals("NONE")) {
			return; // overworld-style skies only
		}
		int orig = state.skyColor;
		int max = Math.max((orig >> 16) & 255, Math.max((orig >> 8) & 255, orig & 255));
		float scale = Math.min(1.0F, max / 255.0F); // follows the vanilla day/night brightness
		int sky = p.sky;
		String id = CosmeticConfig.INSTANCE.sky;
		long ms = System.currentTimeMillis();
		if (id.equals("rainbow")) {
			sky = hsv((ms % 30000L) / 30000.0F);
		} else if (id.equals("aurora")) {
			scale *= 0.85F + 0.15F * (float) Math.sin(ms / 1500.0);
		}
		int r = (int) (((sky >> 16) & 255) * scale);
		int g = (int) (((sky >> 8) & 255) * scale);
		int b = (int) ((sky & 255) * scale);
		state.skyColor = 0xFF000000 | (r << 16) | (g << 8) | b;

		if ((state.sunriseAndSunsetColor >>> 24) != 0) { // keep its alpha (glow strength)
			state.sunriseAndSunsetColor = (state.sunriseAndSunsetColor & 0xFF000000) | (p.sunrise & 0xFFFFFF);
		}
		if (p.stars >= 0) {
			state.starBrightness = Math.max(state.starBrightness, p.stars);
		}
	}

	/** Hue 0..1 -> RGB (full saturation, 0.9 brightness). */
	private static int hsv(float h) {
		float x = h * 6.0F;
		int i = (int) x;
		float f = x - i;
		float v = 0.9F, q = v * (1 - f), t = v * f;
		float r, g, b;
		switch (i % 6) {
			case 0 -> { r = v; g = t; b = 0; }
			case 1 -> { r = q; g = v; b = 0; }
			case 2 -> { r = 0; g = v; b = t; }
			case 3 -> { r = 0; g = q; b = v; }
			case 4 -> { r = t; g = 0; b = v; }
			default -> { r = v; g = 0; b = q; }
		}
		return ((int) (r * 255) << 16) | ((int) (g * 255) << 8) | (int) (b * 255);
	}
}
