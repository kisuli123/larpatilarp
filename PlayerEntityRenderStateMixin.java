package fi.larp.cosmetics.mixin;

import fi.larp.cosmetics.CosmeticHolder;
import net.minecraft.client.render.entity.state.PlayerEntityRenderState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;

import java.util.UUID;

@Mixin(PlayerEntityRenderState.class)
public class PlayerEntityRenderStateMixin implements CosmeticHolder {
	@Unique
	private UUID larp$uuid;

	@Override
	public UUID larp$getUuid() {
		return larp$uuid;
	}

	@Override
	public void larp$setUuid(UUID uuid) {
		this.larp$uuid = uuid;
	}
}
