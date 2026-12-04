window.AdaptIQ_Auth = (() => {
  'use strict';

  let clerkPromise;
  let clerkInstance;

  function loadScript(src, publishableKey) {
    return new Promise((resolve, reject) => {
      const script = document.createElement('script');
      script.async = true;
      script.crossOrigin = 'anonymous';
      if (publishableKey) script.dataset.clerkPublishableKey = publishableKey;
      script.src = src;
      script.onload = resolve;
      script.onerror = () => reject(new Error('Could not load the authentication service. Check your connection and try again.'));
      document.head.appendChild(script);
    });
  }

  function loadClerk() {
    if (clerkPromise) return clerkPromise;

    clerkPromise = (async () => {
      const publishableKey = window.ADAPTIQ_CONFIG?.clerkPublishableKey?.trim();
      if (!publishableKey) {
        throw new Error('Authentication is not configured. Add the Clerk publishable key to config.js.');
      }

      const encodedDomain = publishableKey.split('_')[2];
      if (!publishableKey.startsWith('pk_') || !encodedDomain) {
        throw new Error('The Clerk publishable key in config.js is invalid.');
      }

      let clerkDomain;
      try {
        clerkDomain = atob(encodedDomain).slice(0, -1);
      } catch {
        throw new Error('The Clerk publishable key in config.js is invalid.');
      }
      if (!clerkDomain) throw new Error('The Clerk publishable key in config.js is invalid.');

      await loadScript(`https://${clerkDomain}/npm/@clerk/ui@1/dist/ui.browser.js`);
      await loadScript(`https://${clerkDomain}/npm/@clerk/clerk-js@6/dist/clerk.browser.js`, publishableKey);

      if (!window.Clerk || typeof window.Clerk.load !== 'function' || !window.__internal_ClerkUICtor) {
        throw new Error('Clerk failed to initialize. Please try again later.');
      }

      const clerk = window.Clerk;
      await clerk.load({ ui: { ClerkUI: window.__internal_ClerkUICtor } });
      clerkInstance = clerk;
      return clerk;
    })().catch(error => {
      clerkPromise = null;
      throw error;
    });

    return clerkPromise;
  }

  async function initialize(onUserChange) {
    const clerk = await loadClerk();
    if (onUserChange) {
      clerk.addListener(({ user }) => onUserChange(user || null));
      onUserChange(clerk.user || null);
    }
    return clerk;
  }

  async function openSignIn() {
    const clerk = await loadClerk();
    return clerk.openSignIn();
  }

  async function openSignUp() {
    const clerk = await loadClerk();
    return clerk.openSignUp();
  }

  async function signOut() {
    const clerk = await loadClerk();
    return clerk.signOut();
  }

  return {
    initialize,
    openSignIn,
    openSignUp,
    signOut,
    get currentUser() {
      return clerkInstance?.user || null;
    },
  };
})();
