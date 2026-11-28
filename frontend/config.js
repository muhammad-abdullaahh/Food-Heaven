// Configure your deployed FoodHeaven Backend URL here before deploying frontend/
(function () {
  const PRODUCTION_API_URL = "https://your-foodheaven-backend.vercel.app";
  const isLocal = window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1";
  window.FOODHEAVEN_API_URL = isLocal ? "http://localhost:8081" : PRODUCTION_API_URL;
})();
