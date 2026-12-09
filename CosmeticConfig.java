package fi.larp.cosmetics;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import net.fabricmc.loader.api.FabricLoader;

import java.nio.file.Files;
import java.nio.file.Path;

/** config/larpcosmetics.json. Everything here is "viewer side": it changes what YOU see. */
public final class CosmeticConfig {
	private static final Gson GSON = new GsonBuilder().setPrettyPrinting().create();

	/** URL of the JSON list (UUID -> cosmetics). Empty = no remote list. */
	public String listUrl = "";
	public int refreshMinutes = 5;
	/** Test helper: you always get all cosmetics on yourself (third person, F5). */
	public boolean giveSelfAll = true;

	// Menu toggles (K): show/hide each cosmetic on every player you see
	public boolean showCape = true;
	public boolean showHat = true;
	public boolean showWings = true;
	public boolean showAura = true;
	public boolean showKnife = true;
	public boolean showTrail = true;
	public boolean showRibbon = true;
	public boolean showHitFx = true;
	/** 3D rings and runes for aura, swing trail and hit effects (third person only). */
	public boolean fx3d = true;
	/** Your own selections (used while giveSelfAll is on). "none" = nothing. */
	public String selfCape = "galaxy";
	public String selfHat = "crown";
	public String selfWings = "angel";
	public String selfAura = "none";
	public String selfTrail = "none";
	public String selfRibbon = "none";
	public String selfHitFx = "none";
	public String selfKnife = "none";
	public String selfKnifeFinish = "steel";
	public boolean killEffects = true;
	/** Your own kill effect while giveSelfAll is on ("none" = off). */
	public String selfKillEffect = "lightning";
	/** Sky preset id, see SkyPresets ("off" = vanilla). */
	public String sky = "off";

	public static CosmeticConfig INSTANCE = new CosmeticConfig();

	public static void load() {
		Path path = path();
		try {
			if (Files.exists(path)) {
				CosmeticConfig loaded = GSON.fromJson(Files.readString(path), CosmeticConfig.class);
				if (loaded != null) {
					INSTANCE = loaded;
				}
			}
			if (INSTANCE.refreshMinutes < 1) {
				INSTANCE.refreshMinutes = 1;
			}
			save();
		} catch (Exception e) {
			LarpCosmetics.LOGGER.warn("Could not load config", e);
		}
	}

	public static void save() {
		try {
			Files.writeString(path(), GSON.toJson(INSTANCE));
		} catch (Exception e) {
			LarpCosmetics.LOGGER.warn("Could not save config", e);
		}
	}

	private static Path path() {
		return FabricLoader.getInstance().getConfigDir().resolve("larpcosmetics.json");
	}
}
