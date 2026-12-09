package fi.larp.cosmetics.render;

import net.minecraft.client.model.ModelPart;
import net.minecraft.client.render.OverlayTexture;
import net.minecraft.client.render.RenderLayer;
import net.minecraft.client.render.command.OrderedRenderCommandQueue;
import net.minecraft.client.render.entity.state.PlayerEntityRenderState;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.util.math.RotationAxis;

/**
 * 3D rings, runes and slash arcs. Drawn at full brightness so they glow.
 * Space note: player model space has +Y DOWN, the neck is y=0 and the feet are at y=1.5 blocks.
 */
final class Fx3d {
	private static final int FULL_BRIGHT = 15728880;
	private static final float CHEST = 0.45F;   // blocks below the neck
	private static final float BODY_MID = 0.75F;
	private static final float FEET = 1.48F;

	private Fx3d() {
	}

	/** Aura style -> colour theme (texture suffix). */
	static String auraTheme(String style) {
		return switch (style) {
			case "stars" -> "star";
			case "ender" -> "void";
			default -> style;
		};
	}

	/** Orbiting rings, a rune circle on the ground and floating rune plates. */
	static void aura(MatrixStack m, OrderedRenderCommandQueue q, PlayerEntityRenderState state, String style) {
		String theme = auraTheme(style);
		RenderLayer ring = CosmeticLayers.get("fx_ring", theme);
		RenderLayer rune = CosmeticLayers.get("fx_rune", theme);
		float a = state.age;

		// flat ring on the ground
		m.push();
		m.translate(0.0F, FEET, 0.0F);
		rotY(m, a * 1.5F);
		put(q, CosmeticModels.FX_RING, m, ring, CosmeticModels.FX_RING_K, 1.3F);
		m.pop();

		// two tilted rings orbiting the body
		m.push();
		m.translate(0.0F, BODY_MID, 0.0F);
		rotY(m, a * 3.0F);
		m.multiply(RotationAxis.POSITIVE_Z.rotationDegrees(70.0F));
		put(q, CosmeticModels.FX_RING, m, ring, CosmeticModels.FX_RING_K, 1.0F);
		m.pop();
		m.push();
		m.translate(0.0F, BODY_MID, 0.0F);
		rotY(m, -a * 2.4F);
		m.multiply(RotationAxis.POSITIVE_X.rotationDegrees(70.0F));
		put(q, CosmeticModels.FX_RING, m, ring, CosmeticModels.FX_RING_K, 0.85F);
		m.pop();

		// runes floating around the player
		int n = CosmeticModels.FX_RUNES.length;
		for (int i = 0; i < n; i++) {
			float bob = (float) Math.sin(a * 0.1F + i) * 0.08F;
			m.push();
			m.translate(0.0F, 0.2F + 0.18F * i + bob, 0.0F);
			rotY(m, a * 2.0F + i * (360.0F / n));
			m.translate(0.0F, 0.0F, 0.95F);                     // plate faces the player
			put(q, CosmeticModels.FX_RUNES[i], m, rune, CosmeticModels.FX_RUNE_K, 1.0F);
			m.pop();
		}
	}

	/** Crescent slash in front of the player while the arm swings (progress 0..1). */
	static void slash(MatrixStack m, OrderedRenderCommandQueue q, float progress, String style) {
		if (progress <= 0.02F || progress >= 0.98F) {
			return;
		}
		RenderLayer layer = CosmeticLayers.get("fx_slash", style);
		float swell = (float) Math.sin(progress * Math.PI);
		m.push();
		m.translate(0.0F, CHEST, 0.0F);
		rotY(m, 65.0F - 130.0F * progress);                   // sweep across the front
		m.multiply(RotationAxis.POSITIVE_Z.rotationDegrees(-18.0F));
		m.scale(1.0F, 0.5F + 0.9F * swell, 1.0F);
		put(q, CosmeticModels.FX_SLASH, m, layer, CosmeticModels.FX_SLASH_K, 1.1F);
		m.pop();
	}

	/** Expanding rings and flying runes on a player that was just hit (t = 0..1 over about 14 ticks). */
	static void hit(MatrixStack m, OrderedRenderCommandQueue q, float t, String style) {
		String theme = style;
		RenderLayer ring = CosmeticLayers.get("fx_ring", theme);
		RenderLayer rune = CosmeticLayers.get("fx_rune", theme);
		float grow = 0.45F + 2.0F * t;
		float thin = 1.0F - 0.6F * t;

		m.push();
		m.translate(0.0F, 0.8F, 0.0F);
		m.push();
		rotY(m, t * 220.0F);
		m.scale(1.0F, thin, 1.0F);
		put(q, CosmeticModels.FX_RING, m, ring, CosmeticModels.FX_RING_K, grow);
		m.pop();
		m.push();
		m.multiply(RotationAxis.POSITIVE_Z.rotationDegrees(75.0F));
		rotY(m, -t * 300.0F);
		m.scale(1.0F, thin, 1.0F);
		put(q, CosmeticModels.FX_RING, m, ring, CosmeticModels.FX_RING_K, grow * 0.8F);
		m.pop();
		for (int i = 0; i < 4; i++) {
			m.push();
			rotY(m, i * 90.0F + t * 180.0F);
			m.translate(0.0F, -0.2F * t, 0.45F + 1.1F * t);
			put(q, CosmeticModels.FX_RUNES[i], m, rune, CosmeticModels.FX_RUNE_K, 1.0F - 0.5F * t);
			m.pop();
		}
		m.pop();
	}

	private static void rotY(MatrixStack m, float degrees) {
		m.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(degrees));
	}

	/** Models are authored at k units per pixel, so the scale is extra / k. */
	private static void put(OrderedRenderCommandQueue q, ModelPart part, MatrixStack m, RenderLayer layer, float k, float extra) {
		m.push();
		float s = extra / k;
		m.scale(s, s, s);
		q.submitModelPart(part, m, layer, FULL_BRIGHT, OverlayTexture.DEFAULT_UV, null);
		m.pop();
	}
}
