package fi.larp.cosmetics.screen;

import fi.larp.cosmetics.CosmeticConfig;
import fi.larp.cosmetics.Variants;
import fi.larp.cosmetics.effects.KillEffects;
import fi.larp.cosmetics.effects.SkyPresets;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.gui.widget.ButtonWidget;
import net.minecraft.text.Text;

import java.util.ArrayList;
import java.util.List;
import java.util.function.Supplier;

/** Menu opened with K. Left column: show/hide. Right column: pick the style. Page 0 = looks, page 1 = effects. */
public class CosmeticsScreen extends Screen {
	private final Screen parent;
	private final int page;

	public CosmeticsScreen(Screen parent) {
		this(parent, 0);
	}

	private CosmeticsScreen(Screen parent, int page) {
		super(Text.literal(page == 0 ? "LarpCosmetics" : "LarpCosmetics: effects"));
		this.parent = parent;
		this.page = page;
	}

	@Override
	protected void init() {
		CosmeticConfig c = CosmeticConfig.INSTANCE;
		int w = 150;
		int gap = 4;
		int xl = this.width / 2 - w - gap / 2;
		int xr = this.width / 2 + gap / 2;
		int step = 24;
		int y = Math.max(34, this.height / 2 - 90);

		if (page == 0) {
			button(xl, y, w, () -> onOff("Cape", c.showCape), () -> c.showCape = !c.showCape);
			button(xr, y, w, () -> style("Cape", c.selfCape), () -> c.selfCape = Variants.cycle(Variants.CAPES, c.selfCape));
			y += step;
			button(xl, y, w, () -> onOff("Hat", c.showHat), () -> c.showHat = !c.showHat);
			button(xr, y, w, () -> style("Hat", c.selfHat), () -> c.selfHat = Variants.cycle(Variants.HATS, c.selfHat));
			y += step;
			button(xl, y, w, () -> onOff("Wings", c.showWings), () -> c.showWings = !c.showWings);
			button(xr, y, w, () -> style("Wings", c.selfWings), () -> c.selfWings = Variants.cycle(Variants.WINGS, c.selfWings));
			y += step;
			button(xl, y, w, () -> onOff("Weapon", c.showKnife), () -> c.showKnife = !c.showKnife);
			button(xr, y, w, () -> style("Weapon", c.selfKnife), () -> c.selfKnife = Variants.cycle(Variants.KNIVES, c.selfKnife));
			y += step;
			button(xl, y, w, () -> Text.literal("Weapon finish: " + c.selfKnifeFinish),
					() -> c.selfKnifeFinish = nextPlain(Variants.FINISHES, c.selfKnifeFinish));
			this.addDrawableChild(ButtonWidget.builder(Text.literal("Effects & sky >"),
					b -> this.client.setScreen(new CosmeticsScreen(this.parent, 1)))
					.dimensions(xr, y, w, 20).build());
			y += step + 10;
			this.addDrawableChild(ButtonWidget.builder(Text.literal("Done"), b -> this.close())
					.dimensions(this.width / 2 - 75, y, 150, 20).build());
		} else {
			button(xl, y, w, () -> onOff("Aura", c.showAura), () -> c.showAura = !c.showAura);
			button(xr, y, w, () -> style("Aura", c.selfAura), () -> c.selfAura = Variants.cycle(Variants.AURAS, c.selfAura));
			y += step;
			button(xl, y, w, () -> onOff("Swing trail", c.showTrail), () -> c.showTrail = !c.showTrail);
			button(xr, y, w, () -> style("Swing trail", c.selfTrail), () -> c.selfTrail = Variants.cycle(Variants.TRAILS, c.selfTrail));
			y += step;
			button(xl, y, w, () -> onOff("Ribbon", c.showRibbon), () -> c.showRibbon = !c.showRibbon);
			button(xr, y, w, () -> style("Ribbon", c.selfRibbon), () -> c.selfRibbon = Variants.cycle(Variants.RIBBONS, c.selfRibbon));
			y += step;
			button(xl, y, w, () -> onOff("HitFX", c.showHitFx), () -> c.showHitFx = !c.showHitFx);
			button(xr, y, w, () -> style("HitFX", c.selfHitFx), () -> c.selfHitFx = Variants.cycle(Variants.HITFX, c.selfHitFx));
			y += step;
			List<String> effects = new ArrayList<>(KillEffects.IDS);
			effects.add("none");
			button(xl, y, w, () -> onOff("Kill effects", c.killEffects), () -> c.killEffects = !c.killEffects);
			button(xr, y, w, () -> Text.literal("My kill effect: " + c.selfKillEffect),
					() -> c.selfKillEffect = nextPlain(effects, c.selfKillEffect));
			y += step;
			button(xl, y, w, () -> onOff("3D effects", c.fx3d), () -> c.fx3d = !c.fx3d);
			button(xr, y, w, () -> Text.literal("Sky: " + c.sky), () -> c.sky = nextPlain(SkyPresets.IDS, c.sky));
			y += step + 10;
			this.addDrawableChild(ButtonWidget.builder(Text.literal("< Back"),
					b -> this.client.setScreen(new CosmeticsScreen(this.parent, 0)))
					.dimensions(xl, y, w, 20).build());
			this.addDrawableChild(ButtonWidget.builder(Text.literal("Done"), b -> this.close())
					.dimensions(xr, y, w, 20).build());
		}
	}

	private void button(int x, int y, int w, Supplier<Text> label, Runnable action) {
		this.addDrawableChild(ButtonWidget.builder(label.get(), b -> {
			action.run();
			b.setMessage(label.get());
			CosmeticConfig.save();
		}).dimensions(x, y, w, 20).build());
	}

	private static Text onOff(String name, boolean on) {
		return Text.literal(name + ": " + (on ? "ON" : "OFF"));
	}

	private static Text style(String name, String value) {
		return Text.literal(name + " style: " + value);
	}

	private static String nextPlain(List<String> options, String current) {
		int i = options.indexOf(current);
		return options.get((i + 1) % options.size());
	}

	@Override
	public void render(DrawContext context, int mouseX, int mouseY, float delta) {
		super.render(context, mouseX, mouseY, delta);
		context.drawCenteredTextWithShadow(this.textRenderer, this.title, this.width / 2, 12, 0xFFFFFFFF);
		context.drawCenteredTextWithShadow(this.textRenderer,
				Text.literal("Inspect weapon: G (rebindable)"), this.width / 2, 24, 0xFFAAAAAA);
	}

	@Override
	public void close() {
		CosmeticConfig.save();
		this.client.setScreen(parent);
	}
}
