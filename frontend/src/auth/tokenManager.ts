export type TokenGetter = (
  options?: { skipCache?: boolean }
) => Promise<string | null>;

export function createTokenManager(
  getToken: TokenGetter
) {
  let pendingRefresh: Promise<string | null> | null = null;

  async function getAccessToken(
    forceRefresh = false
  ): Promise<string | null> {
    if (!forceRefresh) {
      return getToken();
    }

    if (!pendingRefresh) {
      const request = Promise.resolve().then(
        () => getToken({ skipCache: true })
      );

      pendingRefresh = request;

      void request.then(
        () => {
          if (pendingRefresh === request) {
            pendingRefresh = null;
          }
        },
        () => {
          if (pendingRefresh === request) {
            pendingRefresh = null;
          }
        }
      );
    }

    return pendingRefresh;
  }

  return { getAccessToken };
}
