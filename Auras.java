package fi.larp.cosmetics.effects;

import fi.larp.cosmetics.CosmeticConfig;
import fi.larp.cosmetics.CosmeticManager;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.world.ClientWorld;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.particle.ParticleEffect;
import net.minecraft.particle.ParticleTypes;

/** Particles that orbit players with an aura. Runs every client tick, only for players within 32 blocks. */
public final class Auras {
	private Auras() {
	}

	public static void tick(MinecraftClient client) {
		ClientWorld world = client.world;
		if (world == null || client.player == null || !CosmeticConfig.INSTANCE.showAura) {
			return;
		}
		long time = world.getTime();
		for (PlayerEntity p : world.getPlayers()) {
			if (p.isInvisible() || p.squaredDistanceTo(client.player) > 32.0 * 32.0) {
				continue;
			}
			String aura = CosmeticManager.get(p.getUuid()).aura();
			if (aura == null) {
				continue;
			}
			ParticleEffect type = switch (aura) {
				case "flame" -> ParticleTypes.FLAME;
				case "soul" -> ParticleTypes.SOUL_FIRE_FLAME;
				case "stars" -> ParticleTypes.END_ROD;
				case "ender" -> ParticleTypes.PORTAL;
				case "enchant" -> ParticleTypes.ENCHANT;
				default -> null;
			};
			if (type == null) {
				continue;
			}
			for (int k = 0; k < 2; k++) {
				double angle = time * 0.2 + k * Math.PI;
				double rise = ((time * 2 + k * 20) % 40) / 40.0;      // 0..1 up the body
				double x = p.getX() + Math.cos(angle) * 0.7;
				double y = p.getY() + 0.1 + rise * 1.9;
				double z = p.getZ() + Math.sin(angle) * 0.7;
				world.addParticleClient(type, x, y, z, 0.0, 0.01, 0.0);
			}
		}
	}
}
