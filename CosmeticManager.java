package fi.larp.cosmetics;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import fi.larp.cosmetics.effects.KillEffects;
import net.minecraft.client.MinecraftClient;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;

/** Keeps the UUID -> cosmetics/kill effect list, refreshed in the background. */
public final class CosmeticManager {
	private record Entry(Loadout loadout, String killEffect) {
	}

	private static volatile Map<UUID, Entry> remote = Map.of();
	private static final HttpClient HTTP = HttpClient.newBuilder()
			.connectTimeout(Duration.ofSeconds(10))
			.build();

	private CosmeticManager() {
	}

	public static void start() {
		ScheduledExecutorService pool = Executors.newSingleThreadScheduledExecutor(r -> {
			Thread t = new Thread(r, "larpcosmetics-fetch");
			t.setDaemon(true);
			return t;
		});
		pool.scheduleWithFixedDelay(CosmeticManager::refresh, 0, CosmeticConfig.INSTANCE.refreshMinutes, TimeUnit.MINUTES);
	}

	private static void refresh() {
		String url = CosmeticConfig.INSTANCE.listUrl;
		if (url == null || url.isBlank()) {
			return;
		}
		try {
			HttpRequest request = HttpRequest.newBuilder(URI.create(url))
					.timeout(Duration.ofSeconds(15))
					.GET()
					.build();
			HttpResponse<String> response = HTTP.send(request, HttpResponse.BodyHandlers.ofString());
			if (response.statusCode() != 200) {
				LarpCosmetics.LOGGER.warn("Cosmetic list returned HTTP {}", response.statusCode());
				return;
			}
			JsonObject players = JsonParser.parseString(response.body()).getAsJsonObject().getAsJsonObject("players");
			Map<UUID, Entry> parsed = new HashMap<>();
			for (Map.Entry<String, JsonElement> entry : players.entrySet()) {
				try {
					UUID uuid = UUID.fromString(entry.getKey());
					JsonElement value = entry.getValue();
					JsonArray array = new JsonArray();
					String kill = null;
					if (value.isJsonArray()) {
						array = value.getAsJsonArray(); // short form: ["cape","hat"]
					} else {
						JsonObject o = value.getAsJsonObject(); // long form
						if (o.has("cosmetics")) {
							array = o.getAsJsonArray("cosmetics");
						}
						if (o.has("killEffect")) {
							kill = o.get("killEffect").getAsString();
						}
					}
					Set<String> items = new HashSet<>();
					for (JsonElement e : array) {
						items.add(e.getAsString()); // unknown types/variants are ignored by Loadout.parse
					}
					if (kill != null && !KillEffects.IDS.contains(kill)) {
						kill = null;
					}
					parsed.put(uuid, new Entry(Loadout.parse(items), kill));
				} catch (RuntimeException ignored) {
					// bad entry in list, skip it
				}
			}
			remote = Map.copyOf(parsed);
			LarpCosmetics.LOGGER.info("Loaded cosmetics for {} players", parsed.size());
		} catch (Exception e) {
			LarpCosmetics.LOGGER.warn("Could not refresh cosmetic list: {}", e.toString());
		}
	}

	private static boolean isSelf(UUID uuid) {
		MinecraftClient client = MinecraftClient.getInstance();
		return client.player != null && client.player.getUuid().equals(uuid);
	}

	public static Loadout get(UUID uuid) {
		if (CosmeticConfig.INSTANCE.giveSelfAll && isSelf(uuid)) {
			return Loadout.fromConfig(CosmeticConfig.INSTANCE);
		}
		Entry e = remote.get(uuid);
		return e == null ? Loadout.EMPTY : e.loadout();
	}

	public static boolean isSelfPlayer(UUID uuid) {
		return isSelf(uuid);
	}

	/** Kill effect id of this player, or null. */
	public static String killEffect(UUID uuid) {
		if (CosmeticConfig.INSTANCE.giveSelfAll && isSelf(uuid)) {
			String mine = CosmeticConfig.INSTANCE.selfKillEffect;
			return KillEffects.IDS.contains(mine) ? mine : null;
		}
		Entry e = remote.get(uuid);
		return e == null ? null : e.killEffect();
	}
}
