/* Shared Clerk session and account controls for the landing and interview pages. */
(() => {
  const appButton = document.getElementById('account-auth-btn');
  const buttons = appButton ? [appButton] : [
    'nav-signin-btn', 'hero-signin-btn', 'final-signin-btn',
  ].map(id => document.getElementById(id)).filter(Boolean);
  if (!buttons.length) return;
  const signUpButtons = [...document.querySelectorAll('[data-clerk-sign-up]')];

  const status = document.getElementById(appButton ? 'account-auth-status' : 'auth-status-note');
  const accountState = document.getElementById('account-sub');
  const practiceLink = document.getElementById('practice-link');
  const publishableKey = window.ADAPTIQ_CONFIG?.clerkPublishableKey?.trim();
  let clerk;
  let busy = false;
  let lastUserId = null;

  function setEnabled(enabled) {
    [...buttons, ...signUpButtons].forEach(button => { button.disabled = !enabled; });
  }

  function render(user) {
    const email = user?.primaryEmailAddress?.emailAddress;
    const identity = email || user?.fullName;
    const description = user ? (identity ? `Signed in as ${identity}` : 'Signed in') : 'Not signed in';
    for (const button of buttons) {
      const label = button.querySelector('span') || button;
      label.textContent = user ? 'Sign Out' : 'Sign In';
    }
    signUpButtons.forEach(button => { button.style.display = user ? 'none' : ''; });
    if (appButton) {
      document.getElementById('account-name').textContent = user?.fullName || email || (user ? 'Account' : 'Guest');
      document.getElementById('account-btn-label').textContent = user?.firstName || (user ? 'Account' : 'Profile');
      accountState.textContent = description;
      for (const id of ['account-avatar-sm', 'account-avatar-lg']) {
        const avatar = document.getElementById(id);
        avatar.textContent = (user?.firstName || email || (user ? 'A' : 'G'))[0].toUpperCase();
      }
      status.textContent = '';
    } else {
      status.textContent = description;
      practiceLink.textContent = user ? 'Open Practice Interview' : 'Practice as a Guest';
    }
    const userId = user?.id ?? null;
    if (lastUserId !== userId) {
      lastUserId = userId;
      window.AdaptIQ_Tracker?.refreshAccount();
    }
    setEnabled(!busy);
  }

  function loadScript(url, attributes = {}) {
    return new Promise((resolve, reject) => {
      const script = document.createElement('script');
      script.src = url;
      script.crossOrigin = 'anonymous';
      for (const [name, value] of Object.entries(attributes)) script.setAttribute(name, value);
      script.onload = resolve;
      script.onerror = () => reject(new Error('Could not load Clerk'));
      document.head.appendChild(script);
    });
  }

  async function loadClerk() {
    if (!/^pk_(?:test|live)_[A-Za-z0-9+/=]+$/.test(publishableKey || '')) {
      throw new Error('Clerk publishable key is missing or invalid');
    }
    const decoded = atob(publishableKey.split('_')[2]);
    if (!/^[a-z0-9.-]+\.[a-z0-9-]+\$$/i.test(decoded)) {
      throw new Error('Invalid Clerk Frontend API hostname');
    }
    const cdn = `https://${decoded.slice(0, -1)}/npm/@clerk`;
    await loadScript(`${cdn}/ui@1/dist/ui.browser.js`);
    await loadScript(`${cdn}/clerk-js@6/dist/clerk.browser.js`, {
      'data-clerk-publishable-key': publishableKey,
    });
    clerk = window.Clerk;
    await clerk.load({ ui: { ClerkUI: window.__internal_ClerkUICtor } });
    window.AdaptIQ_Auth = clerk;
    clerk.addListener(({ user }) => render(user));
    render(clerk.user);
  }

  async function handleAccountAction(event) {
    if (busy) return;
    if (!clerk.user) {
      const practiceUrl = new URL('app.html', window.location.href).href;
      try {
        if (signUpButtons.includes(event.currentTarget)) {
          clerk.openSignUp({ forceRedirectUrl: practiceUrl, signInForceRedirectUrl: practiceUrl });
        } else {
          clerk.openSignIn({ forceRedirectUrl: practiceUrl, signUpForceRedirectUrl: practiceUrl });
        }
      } catch (error) {
        console.warn('[Auth] Clerk sign-in failed:', error);
        status.textContent = 'Sign-in could not open. Please try again.';
      }
      return;
    }
    busy = true;
    setEnabled(false);
    status.textContent = 'Signing out…';
    try {
      await clerk.signOut();
      busy = false;
      render(clerk.user);
    } catch (error) {
      console.warn('[Auth] Clerk sign-out failed:', error);
      busy = false;
      setEnabled(true);
      status.textContent = 'Sign-out failed. Please try again.';
    }
  }

  setEnabled(false);
  status.textContent = 'Checking sign-in…';
  window.AdaptIQAuthReady = loadClerk().then(() => {
    [...buttons, ...signUpButtons].forEach(button => button.addEventListener('click', handleAccountAction));
  }).catch(error => {
    console.warn('[Auth] Clerk unavailable:', error);
    if (accountState) accountState.textContent = 'Sign-in unavailable';
    status.textContent = 'Sign-in is unavailable. You can still practice as a guest.';
  });
})();
