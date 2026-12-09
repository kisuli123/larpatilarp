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
import java.util.concurrent.ThreadLocalRandom;

/** Weapon trail: a sparkling arc in the air while a player swings their arm. */
public final class Trails {
	private static final Map<UUID, Float> SWING = new HashMap<>();

	private Trails() {
	}

	/** Swing progress (0..1) of a player with a trail, or null when not swinging. */
	public static Float swing(UUID id) {
		return SWING.get(id);
	}

	public static void tick(MinecraftClient client) {
		ClientWorld world = client.world;
		if (world == null || client.player == null || !CosmeticConfig.INSTANCE.showTrail) {
			return;
		}
		ThreadLocalRandom r = ThreadLocalRandom.current();
		for (PlayerEntity p : world.getPlayers()) {
			if (p.isInvisible() || p.squaredDistanceTo(client.player) > 32.0 * 32.0) {
				continue;
			}
			String trail = CosmeticManager.get(p.getUuid()).trail();
			if (trail == null) {
				continue;
			}
			float swing = p.getHandSwingProgress(1.0F);
			if (swing <= 0.0F || swing >= 1.0F) {
				SWING.remove(p.getUuid());
				continue;
			}
			SWING.put(p.getUuid(), swing);
			ParticleEffect main = switch (trail) {
				case "astral" -> ParticleTypes.END_ROD;
				case "flame" -> ParticleTypes.FLAME;
				case "frost" -> ParticleTypes.SNOWFLAKE;
				case "soul" -> ParticleTypes.SOUL_FIRE_FLAME;
				default -> null;
			};
			if (main == null) {
				continue;
			}
			// Several points along the arc, a little behind the current swing position.
			for (int i = 0; i < 4; i++) {
				float s = Math.max(0.0F, swing - i * 0.05F);
				double angle = Math.toRadians(p.getYaw() + 70.0 - 140.0 * s);
				double radius = 1.1 + 0.5 * Math.sin(s * Math.PI);
				double x = p.getX() - Math.sin(angle) * radius;
				double z = p.getZ() + Math.cos(angle) * radius;
				double y = p.getEyeY() - 0.7 + 0.5 * Math.sin(s * Math.PI);
				world.addParticleClient(main, x, y, z,
						r.nextGaussian() * 0.01, r.nextGaussian() * 0.01, r.nextGaussian() * 0.01);
				if (trail.equals("astral") && i % 2 == 0) {
					world.addParticleClient(ParticleTypes.PORTAL, x, y, z, 0.0, 0.0, 0.0);
				}
			}
		}
	}
}
