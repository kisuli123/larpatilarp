package fi.larp.cosmetics.render;

import fi.larp.cosmetics.LarpCosmetics;
import net.minecraft.client.render.RenderLayer;
import net.minecraft.client.render.RenderLayers;
import net.minecraft.util.Identifier;

import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/**
 * The ONE place that creates render layers. In 1.21.11 the layer factories live in RenderLayers.
 * If the build says the method name is wrong, fix it here (try getEntityCutoutNoCull).
 */
public final class CosmeticLayers {
	private static final Map<String, RenderLayer> CACHE = new ConcurrentHashMap<>();

	private CosmeticLayers() {
	}

	/** textures/cosmetic/<kind>_<variant>.png, e.g. cape_galaxy, knife_fade */
	public static RenderLayer get(String kind, String variant) {
		return CACHE.computeIfAbsent(kind + "_" + variant, name -> RenderLayers.entityCutoutNoCull(
				Identifier.of(LarpCosmetics.MOD_ID, "textures/cosmetic/" + name + ".png")));
	}
}
