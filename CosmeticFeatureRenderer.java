package fi.larp.cosmetics.render;

import fi.larp.cosmetics.CosmeticConfig;
import fi.larp.cosmetics.CosmeticHolder;
import fi.larp.cosmetics.CosmeticManager;
import fi.larp.cosmetics.Loadout;
import fi.larp.cosmetics.effects.HitFx;
import fi.larp.cosmetics.effects.Trails;
import net.minecraft.client.model.ModelPart;
import net.minecraft.client.render.OverlayTexture;
import net.minecraft.client.render.RenderLayer;
import net.minecraft.client.render.command.OrderedRenderCommandQueue;
import net.minecraft.client.render.entity.feature.FeatureRenderer;
import net.minecraft.client.render.entity.feature.FeatureRendererContext;
import net.minecraft.client.render.entity.model.PlayerEntityModel;
import net.minecraft.client.render.entity.state.PlayerEntityRenderState;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.util.math.RotationAxis;

import java.util.UUID;

/**
 * Draws the detailed multi-part cosmetic models. All models are static; every animation
 * (cape bending, wing flapping, knife inspect) is done with the MatrixStack.
 */
public class CosmeticFeatureRenderer extends FeatureRenderer<PlayerEntityRenderState, PlayerEntityModel> {
	public CosmeticFeatureRenderer(FeatureRendererContext<PlayerEntityRenderState, PlayerEntityModel> context) {
		super(context);
	}

	@Override
	public void render(MatrixStack matrices, OrderedRenderCommandQueue queue, int light,
					   PlayerEntityRenderState state, float limbAngle, float limbDistance) {
		UUID uuid = ((CosmeticHolder) state).larp$getUuid();
		if (uuid == null) {
			return;
		}
		Loadout loadout = CosmeticManager.get(uuid);
		CosmeticConfig cfg = CosmeticConfig.INSTANCE;
		PlayerEntityModel model = this.getContextModel();

		if (loadout.hat() != null && cfg.showHat) {
			matrices.push();
			model.head.applyTransform(matrices);
			submitScaled(queue, CosmeticModels.HATS.get(loadout.hat()), matrices,
					CosmeticLayers.get("hat", loadout.hat()), light, CosmeticModels.HAT_K, false);
			matrices.pop();
		}
		if (loadout.cape() != null && cfg.showCape) {
			renderCape(matrices, queue, light, model, state, limbDistance, loadout.cape());
		}
		if (loadout.wings() != null && cfg.showWings) {
			renderWings(matrices, queue, light, model, state, loadout.wings());
		}
		if (loadout.knife() != null && cfg.showKnife) {
			renderKnife(matrices, queue, light, model, state, uuid, loadout);
		}
		if (cfg.fx3d) {
			if (loadout.aura() != null && cfg.showAura) {
				Fx3d.aura(matrices, queue, state, loadout.aura());
			}
			if (loadout.trail() != null && cfg.showTrail) {
				Float swing = Trails.swing(uuid);
				if (swing != null) {
					Fx3d.slash(matrices, queue, swing, loadout.trail());
				}
			}
			HitFx.Active hit = HitFx.active(uuid);
			if (hit != null && cfg.showHitFx) {
				float t = (state.age - hit.startAge()) / 14.0F;
				if (t >= 0.0F && t <= 1.0F) {
					Fx3d.hit(matrices, queue, t, hit.style());
				}
			}
		}
	}

	/** Cape = 8 slices stacked top to bottom; each slice bends a bit more than the one above it. */
	private void renderCape(MatrixStack matrices, OrderedRenderCommandQueue queue, int light, PlayerEntityModel model,
							PlayerEntityRenderState state, float limbDistance, String style) {
		RenderLayer layer = CosmeticLayers.get("cape", style);
		float swing = Math.min(1.0F, limbDistance);
		float idle = (float) Math.sin(state.age * 0.08F);
		matrices.push();
		model.body.applyTransform(matrices);
		matrices.translate(0.0F, 0.0F, 0.125F);
		submitScaled(queue, CosmeticModels.CAPE[8], matrices, layer, light, CosmeticModels.CAPE_K, true); // collar
		matrices.multiply(RotationAxis.POSITIVE_X.rotationDegrees(2.0F + 5.0F * swing + 0.5F * idle));
		float step = 1.2F + 4.0F * swing + 0.25F * idle;
		float slice = CosmeticModels.CAPE_SLICE_H / (CosmeticModels.CAPE_K * 16.0F); // blocks
		for (int i = 0; i < 8; i++) {
			if (i > 0) {
				matrices.multiply(RotationAxis.POSITIVE_X.rotationDegrees(step));
			}
			submitScaled(queue, CosmeticModels.CAPE[i], matrices, layer, light, CosmeticModels.CAPE_K, true);
			matrices.translate(0.0F, slice, 0.0F);
		}
		matrices.pop();
	}

	/** Each wing = inner part (arm + secondaries) and outer part (hand + primaries) that bends at the wrist. */
	private void renderWings(MatrixStack matrices, OrderedRenderCommandQueue queue, int light, PlayerEntityModel model,
							 PlayerEntityRenderState state, String style) {
		RenderLayer layer = CosmeticLayers.get("wings", style);
		float flap = (float) Math.sin(state.age * 0.22F);
		float arm = CosmeticModels.WING_ARM / (CosmeticModels.WING_K * 16.0F); // blocks
		for (int s = 0; s < 2; s++) {
			float side = s == 0 ? 1.0F : -1.0F;                 // left wing = +X
			ModelPart inner = CosmeticModels.WINGS[s == 0 ? 0 : 2];
			ModelPart outer = CosmeticModels.WINGS[s == 0 ? 1 : 3];
			matrices.push();
			model.body.applyTransform(matrices);
			matrices.translate(side * 0.12F, 0.07F, 0.17F);
			matrices.multiply(RotationAxis.POSITIVE_Z.rotationDegrees(-side * (22.0F + 6.0F * flap)));   // raise
			matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(-side * (30.0F + 10.0F * flap)));  // sweep back
			submitScaled(queue, inner, matrices, layer, light, CosmeticModels.WING_K, false);
			matrices.translate(side * arm, 0.0F, 0.0F);          // to the wrist
			matrices.multiply(RotationAxis.POSITIVE_Z.rotationDegrees(-side * 10.0F * flap));
			matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(-side * (18.0F + 8.0F * flap)));
			submitScaled(queue, outer, matrices, layer, light, CosmeticModels.WING_K, false);
			matrices.pop();
		}
	}

	/** Weapon in the right fist. Inspect animation (G) plays for your own player only. */
	private void renderKnife(MatrixStack matrices, OrderedRenderCommandQueue queue, int light, PlayerEntityModel model,
							 PlayerEntityRenderState state, UUID uuid, Loadout loadout) {
		matrices.push();
		model.rightArm.applyTransform(matrices);
		matrices.translate(-0.0625F, 0.625F, 0.0F); // from the shoulder pivot down to the fist

		if (CosmeticManager.isSelfPlayer(uuid)) {
			float t = Inspect.progress(state.age);
			if (t >= 0.0F) {
				float eased = t * t * (3.0F - 2.0F * t);            // smoothstep
				float arc = (float) Math.sin(t * Math.PI);           // 0 -> 1 -> 0
				matrices.translate(0.0F, -0.12F * arc, -0.1F * arc); // lift the weapon a little
				matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(40.0F * (float) Math.sin(t * Math.PI * 2.0)));
				matrices.multiply(RotationAxis.POSITIVE_Z.rotationDegrees(30.0F * arc));
				matrices.multiply(RotationAxis.POSITIVE_X.rotationDegrees(720.0F * eased)); // two full flips
			}
		}
		matrices.translate(0.0F, 0.0F, -0.17F); // centre the grip in the fist

		String finish = loadout.knifeFinish() == null ? "steel" : loadout.knifeFinish();
		submitScaled(queue, CosmeticModels.KNIVES.get(loadout.knife()), matrices,
				CosmeticLayers.get("knife", loadout.knife() + "_" + finish), light, CosmeticModels.KNIFE_K, false);
		matrices.pop();
	}

	/** Models are authored at k units per pixel, so scale them down by 1/k. flip = turn 180 degrees around Y. */
	private static void submitScaled(OrderedRenderCommandQueue queue, ModelPart part, MatrixStack matrices,
									 RenderLayer layer, int light, float k, boolean flip) {
		matrices.push();
		if (flip) {
			matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(180.0F));
		}
		float s = 1.0F / k;
		matrices.scale(s, s, s);
		// Last argument = Sprite, null because we use a plain texture file, not an atlas sprite.
		queue.submitModelPart(part, matrices, layer, light, OverlayTexture.DEFAULT_UV, null);
		matrices.pop();
	}
}
