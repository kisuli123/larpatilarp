package fi.larp.cosmetics.render;

/** Knife inspect animation (G key). Local only: other players cannot know you pressed it. */
public final class Inspect {
	public static final float DURATION_TICKS = 70.0F;
	private static int startAge = Integer.MIN_VALUE / 2;

	private Inspect() {
	}

	public static void start(int playerAge) {
		startAge = playerAge;
	}

	/** 0..1 while animating, -1 when idle. */
	public static float progress(float entityAge) {
		float t = (entityAge - startAge) / DURATION_TICKS;
		return (t >= 0.0F && t <= 1.0F) ? t : -1.0F;
	}
}
