package fi.larp.cosmetics;

import fi.larp.cosmetics.effects.Auras;
import fi.larp.cosmetics.effects.HitFx;
import fi.larp.cosmetics.effects.KillEffects;
import fi.larp.cosmetics.effects.Ribbons;
import fi.larp.cosmetics.effects.Trails;
import fi.larp.cosmetics.render.Inspect;
import fi.larp.cosmetics.render.CosmeticFeatureRenderer;
import fi.larp.cosmetics.screen.CosmeticsScreen;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.fabricmc.fabric.api.client.message.v1.ClientReceiveMessageEvents;
import net.fabricmc.fabric.api.client.rendering.v1.LivingEntityFeatureRendererRegistrationCallback;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.client.render.entity.PlayerEntityRenderer;
import net.minecraft.client.util.InputUtil;
import net.minecraft.util.Identifier;
import org.lwjgl.glfw.GLFW;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class LarpCosmetics implements ClientModInitializer {
	public static final String MOD_ID = "larpcosmetics";
	public static final Logger LOGGER = LoggerFactory.getLogger(MOD_ID);

	private static KeyBinding openMenu;
	private static KeyBinding inspectKey;

	@Override
	public void onInitializeClient() {
		CosmeticConfig.load();
		CosmeticManager.start();

		// cosmetics on players
		LivingEntityFeatureRendererRegistrationCallback.EVENT.register((entityType, entityRenderer, registrationHelper, context) -> {
			if (entityRenderer instanceof PlayerEntityRenderer<?> playerRenderer) {
				registrationHelper.register(new CosmeticFeatureRenderer(playerRenderer));
			}
		});

		// menu key (K, rebindable in Controls)
		KeyBinding.Category category = KeyBinding.Category.create(Identifier.of(MOD_ID, "main"));
		openMenu = KeyBindingHelper.registerKeyBinding(
				new KeyBinding("key.larpcosmetics.menu", InputUtil.Type.KEYSYM, GLFW.GLFW_KEY_K, category));
		inspectKey = KeyBindingHelper.registerKeyBinding(
				new KeyBinding("key.larpcosmetics.inspect", InputUtil.Type.KEYSYM, GLFW.GLFW_KEY_G, category));
		ClientTickEvents.END_CLIENT_TICK.register(client -> {
			while (openMenu.wasPressed()) {
				if (client.currentScreen == null) {
					client.setScreen(new CosmeticsScreen(null));
				}
			}
			while (inspectKey.wasPressed()) {
				if (client.player != null) {
					Inspect.start(client.player.age);
				}
			}
			Auras.tick(client);
			Trails.tick(client);
			Ribbons.tick(client);
			HitFx.tick(client);
		});

		// kill effects: triggered by death messages in chat
		ClientReceiveMessageEvents.GAME.register((message, overlay) -> {
			if (overlay) {
				return;
			}
			try {
				KillEffects.onGameMessage(message);
			} catch (RuntimeException e) {
				LOGGER.debug("Kill effect failed", e);
			}
		});
	}
}
