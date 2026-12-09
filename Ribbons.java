package fi.larp.cosmetics.effects;

import fi.larp.cosmetics.CosmeticConfig;
import fi.larp.cosmetics.CosmeticManager;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.world.ClientWorld;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.particle.ParticleEffect;
import net.minecraft.particle.ParticleTypes;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/** Glowing particle ribbon that follows a moving player. */
public final class Ribbons {
	private static final Map<UUID, double[]> LAST = new HashMap<>();

	private Ribbons() {
	}

	public static void tick(MinecraftClient client) {
		ClientWorld world = client.world;
		if (world == null || client.player == null || !CosmeticConfig.INSTANCE.showRibbon) {
			return;
		}
		if (LAST.size() > 256) {
			LAST.clear();
		}
		for (PlayerEntity p : world.getPlayers()) {
			double x = p.getX(), y = p.getY(), z = p.getZ();
			double[] last = LAST.put(p.getUuid(), new double[]{x, y, z});
			if (last == null || p.isInvisible() || p.squaredDistanceTo(client.player) > 32.0 * 32.0) {
				continue;
			}
			String ribbon = CosmeticManager.get(p.getUuid()).ribbon();
			ParticleEffect type = ribbon == null ? null : switch (ribbon) {
				case "ember" -> ParticleTypes.FLAME;
				case "soul" -> ParticleTypes.SOUL_FIRE_FLAME;
				case "star" -> ParticleTypes.END_ROD;
				case "void" -> ParticleTypes.PORTAL;
				case "frost" -> ParticleTypes.SNOWFLAKE;
				case "leaf" -> ParticleTypes.HAPPY_VILLAGER;
				default -> null;
			};
			if (type == null) {
				continue;
			}
			double dx = x - last[0], dy = y - last[1], dz = z - last[2];
			double dist = Math.sqrt(dx * dx + dy * dy + dz * dz);
			if (dist < 0.03 || dist > 8.0) {
				continue; // standing still, or teleported
			}
			int n = Math.min(6, 1 + (int) (dist * 6.0));
			for (int i = 0; i < n; i++) {
				double t = i / (double) n; // spread along the path since last tick -> continuous ribbon
				world.addParticleClient(type, last[0] + dx * t, last[1] + dy * t + 0.8, last[2] + dz * t, 0.0, 0.0, 0.0);
			}
		}
	}
}
