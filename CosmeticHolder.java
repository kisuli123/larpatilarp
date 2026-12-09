package fi.larp.cosmetics;

import java.util.UUID;

/** Duck interface: mixed into PlayerEntityRenderState so the renderer knows whose cosmetics to draw. */
public interface CosmeticHolder {
	UUID larp$getUuid();

	void larp$setUuid(UUID uuid);
}
