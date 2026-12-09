package fi.larp.cosmetics.effects;

import fi.larp.cosmetics.CosmeticConfig;
import fi.larp.cosmetics.CosmeticManager;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.world.ClientWorld;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.particle.ParticleEffect;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.text.Text;
import net.minecraft.text.TranslatableTextContent;

import java.util.List;
import java.util.concurrent.ThreadLocalRandom;

/**
 * Kill effects. Works on any vanilla server: we read the death message in chat
 * ("<victim> was slain by <killer>"), look up the killer's effect in the cosmetic list
 * and spawn particles where the victim died. Every client with the mod sees it.
 */
public final class KillEffects {
	public static final List<String> IDS = List.of("lightning", "flame", "soul", "hearts", "totem");

	private KillEffects() {
	}

	public static void onGameMessage(Text message) {
		if (!CosmeticConfig.INSTANCE.killEffects) {
			return;
		}
		if (!(message.getContent() instanceof TranslatableTextContent content)) {
			return;
		}
		if (!content.getKey().startsWith("death.")) {
			return;
		}
		Object[] args = content.getArgs();
		if (args.length < 2) {
			return;
		}
		ClientWorld world = MinecraftClient.getInstance().world;
		if (world == null) {
			return;
		}
		PlayerEntity victim = findPlayer(world, argToString(args[0]));
		PlayerEntity killer = findPlayer(world, argToString(args[1]));
		if (victim == null || killer == null) {
			return; // killer was a mob, or someone out of render distance
		}
		String effect = CosmeticManager.killEffect(killer.getUuid());
		if (effect != null) {
			play(effect, world, victim.getX(), victim.getY(), victim.getZ());
		}
	}

	private static String argToString(Object arg) {
		return arg instanceof Text t ? t.getString() : String.valueOf(arg);
	}

	private static PlayerEntity findPlayer(ClientWorld world, String name) {
		for (PlayerEntity p : world.getPlayers()) {
			if (p.getName().getString().equals(name)) {
				return p;
			}
		}
		return null;
	}

	public static void play(String id, ClientWorld world, double x, double y, double z) {
		ThreadLocalRandom r = ThreadLocalRandom.current();
		switch (id) {
			case "lightning" -> {
				for (int i = 0; i < 60; i++) {
					spawn(world, ParticleTypes.ELECTRIC_SPARK, x, y + r.nextDouble(0, 6), z,
							r.nextGaussian() * 0.15, r.nextGaussian() * 0.15, r.nextGaussian() * 0.15);
				}
				for (int i = 0; i < 25; i++) {
					spawn(world, ParticleTypes.END_ROD, x, y + 0.2 + i * 0.25, z, 0, 0.02, 0);
				}
			}
			case "flame" -> {
				for (int i = 0; i < 50; i++) {
					spawn(world, ParticleTypes.FLAME, x, y + 1.0, z,
							r.nextGaussian() * 0.12, r.nextDouble(0.05, 0.25), r.nextGaussian() * 0.12);
				}
				for (int i = 0; i < 10; i++) {
					spawn(world, ParticleTypes.LAVA, x, y + 1.0, z, 0, 0, 0);
					spawn(world, ParticleTypes.SMOKE, x, y + 1.2, z,
							r.nextGaussian() * 0.05, 0.1, r.nextGaussian() * 0.05);
				}
			}
			case "soul" -> {
				for (int i = 0; i < 40; i++) {
					double a = i * 0.5;
					spawn(world, ParticleTypes.SOUL_FIRE_FLAME,
							x + Math.cos(a) * 0.5, y + i * 0.06, z + Math.sin(a) * 0.5, 0, 0.12, 0);
				}
				for (int i = 0; i < 10; i++) {
					spawn(world, ParticleTypes.SOUL, x, y + 0.5, z, r.nextGaussian() * 0.05, 0.08, r.nextGaussian() * 0.05);
				}
			}
			case "hearts" -> {
				for (int i = 0; i < 20; i++) {
					spawn(world, ParticleTypes.HEART, x + r.nextGaussian() * 0.5, y + r.nextDouble(0.5, 2.0),
							z + r.nextGaussian() * 0.5, 0, 0.05, 0);
				}
			}
			case "totem" -> {
				for (int i = 0; i < 60; i++) {
					spawn(world, ParticleTypes.TOTEM_OF_UNDYING, x, y + 1.0, z,
							r.nextGaussian() * 0.4, r.nextDouble(0.1, 0.8), r.nextGaussian() * 0.4);
				}
			}
			default -> {
			}
		}
	}

	private static void spawn(ClientWorld world, ParticleEffect type, double x, double y, double z,
							  double vx, double vy, double vz) {
		world.addParticleClient(type, x, y, z, vx, vy, vz);
	}
}
