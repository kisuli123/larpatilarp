package fi.larp.cosmetics;

import java.util.Collection;

/** What one player wears. null = nothing. */
public record Loadout(String cape, String hat, String wings, String aura, String trail, String ribbon, String hitfx,
					 String knife, String knifeFinish) {
	public static final Loadout EMPTY = new Loadout(null, null, null, null, null, null, null, null, null);

	/** Parses entries like "cape", "cape:flame", "knife:karambit:fade". */
	public static Loadout parse(Collection<String> entries) {
		String cape = null, hat = null, wings = null, aura = null, trail = null, ribbon = null, hitfx = null,
				knife = null, finish = null;
		for (String entry : entries) {
			String[] p = entry.split(":");
			String variant = p.length > 1 ? p[1] : null;
			switch (p[0]) {
				case "cape" -> cape = pick(Variants.CAPES, variant);
				case "hat" -> hat = pick(Variants.HATS, variant);
				case "wings" -> wings = pick(Variants.WINGS, variant);
				case "aura" -> aura = pick(Variants.AURAS, variant);
				case "trail" -> trail = pick(Variants.TRAILS, variant);
				case "ribbon" -> ribbon = pick(Variants.RIBBONS, variant);
				case "hitfx" -> hitfx = pick(Variants.HITFX, variant);
				case "knife" -> {
					knife = pick(Variants.KNIVES, variant);
					finish = pick(Variants.FINISHES, p.length > 2 ? p[2] : null);
				}
				default -> {
				}
			}
		}
		return new Loadout(cape, hat, wings, aura, trail, ribbon, hitfx, knife, finish);
	}

	private static String pick(java.util.List<String> options, String variant) {
		return options.contains(variant) ? variant : options.get(0);
	}

	/** Your own selections from the menu. */
	public static Loadout fromConfig(CosmeticConfig c) {
		return new Loadout(
				Variants.valid(Variants.CAPES, c.selfCape),
				Variants.valid(Variants.HATS, c.selfHat),
				Variants.valid(Variants.WINGS, c.selfWings),
				Variants.valid(Variants.AURAS, c.selfAura),
				Variants.valid(Variants.TRAILS, c.selfTrail),
				Variants.valid(Variants.RIBBONS, c.selfRibbon),
				Variants.valid(Variants.HITFX, c.selfHitFx),
				Variants.valid(Variants.KNIVES, c.selfKnife),
				Variants.valid(Variants.FINISHES, c.selfKnifeFinish) == null ? Variants.FINISHES.get(0)
						: c.selfKnifeFinish);
	}
}
