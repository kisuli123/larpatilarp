package fi.larp.cosmetics;

import java.util.ArrayList;
import java.util.List;

/** All selectable styles. First entry of each list is the default. */
public final class Variants {
	public static final List<String> CAPES = List.of("galaxy", "astral", "flame", "ocean", "mono");
	public static final List<String> HATS = List.of("crown", "tophat", "wizard", "halo", "horns", "elf", "catears");
	public static final List<String> WINGS = List.of("angel", "demon", "astral", "phoenix");
	public static final List<String> AURAS = List.of("flame", "soul", "stars", "ender", "enchant");
	public static final List<String> TRAILS = List.of("astral", "flame", "frost", "soul");
	public static final List<String> RIBBONS = List.of("ember", "soul", "star", "void", "frost", "leaf");
	public static final List<String> HITFX = List.of("star", "flame", "frost", "electric", "soul");
	public static final List<String> KNIVES = List.of("karambit", "butterfly", "bayonet", "katana", "plasma");
	public static final List<String> FINISHES = List.of("steel", "fade", "crimson", "gold", "astral", "frost");

	private Variants() {
	}

	/** Next value in the list; "none" is part of the cycle. */
	public static String cycle(List<String> options, String current) {
		List<String> all = new ArrayList<>();
		all.add("none");
		all.addAll(options);
		int i = all.indexOf(current);
		return all.get((i + 1) % all.size());
	}

	/** Valid id or null ("none"/unknown -> null). */
	public static String valid(List<String> options, String id) {
		return id != null && options.contains(id) ? id : null;
	}
}
