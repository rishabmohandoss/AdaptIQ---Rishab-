import { describe, expect, it, vi } from "vitest";
import { createTokenManager } from "./tokenManager";

describe("AdaptIQ token manager", () => {
  it("retrieves a normal access token", async () => {
    const getToken = vi.fn().mockResolvedValue("token123");
    const manager = createTokenManager(getToken);

    const token = await manager.getAccessToken();

    expect(token).toBe("token123");
    expect(getToken).toHaveBeenCalledOnce();
  });

  it("shares one simultaneous refresh request", async () => {
    const getToken = vi.fn().mockResolvedValue("new-token");
    const manager = createTokenManager(getToken);

    const [first, second, third] = await Promise.all([
      manager.getAccessToken(true),
      manager.getAccessToken(true),
      manager.getAccessToken(true),
    ]);

    expect(first).toBe("new-token");
    expect(second).toBe("new-token");
    expect(third).toBe("new-token");

    // Only one forced refresh was requested.
    expect(getToken).toHaveBeenCalledOnce();
    expect(getToken).toHaveBeenCalledWith({
      skipCache: true,
    });
  });

  it("allows retry after a failed refresh", async () => {
    const getToken = vi.fn()
      .mockRejectedValueOnce(new Error("Network error"))
      .mockResolvedValueOnce("recovered-token");

    const manager = createTokenManager(getToken);

    await expect(
      manager.getAccessToken(true)
    ).rejects.toThrow("Network error");

    const token = await manager.getAccessToken(true);

    expect(token).toBe("recovered-token");
    expect(getToken).toHaveBeenCalledTimes(2);
  });

  it("returns null when Clerk has no token", async () => {
    const getToken = vi.fn().mockResolvedValue(null);
    const manager = createTokenManager(getToken);

    expect(await manager.getAccessToken()).toBeNull();
  });
});

it("refreshes a token without requiring a new login", async () => {
  const getToken = vi.fn()
    .mockResolvedValueOnce("original-token")
    .mockResolvedValueOnce("refreshed-token");

  const manager = createTokenManager(getToken);

  const originalToken = await manager.getAccessToken();
  const refreshedToken = await manager.getAccessToken(true);

  expect(originalToken).toBe("original-token");
  expect(refreshedToken).toBe("refreshed-token");

  expect(getToken).toHaveBeenNthCalledWith(2, {
    skipCache: true,
  });

  expect(getToken).toHaveBeenCalledTimes(2);
});