// === ADAPTIQ RUNTIME CONFIG ===
// This file is downloaded by every visitor. Keep it to public client settings.
//
// claudeApiKey: enables AI coach responses and question generation.
// SECURITY NOTE: anything placed here is downloadable by every visitor.
// For a real production deployment, leave this empty and route Claude calls
// through a server proxy (e.g. a Firebase Cloud Function) that holds the key.
window.ADAPTIQ_CONFIG = {
  claudeApiKey: "",
  clerkPublishableKey: "", // Clerk publishable key (pk_...), never the secret key.
};

window.AdaptIQPaceConfig = {
  pauseThresholdMs: 3000,
};
