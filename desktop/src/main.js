const APP_URL = "https://wheat-bend-read-shoes.trycloudflare.com";
const DOC_URL = "https://wheat-bend-read-shoes.trycloudflare.com";

document.getElementById("app-url").textContent = `接続先: ${APP_URL}`;

document.getElementById("open-app").addEventListener("click", () => {
  window.location.href = APP_URL;
});

document.getElementById("open-doc").addEventListener("click", () => {
  window.location.href = DOC_URL;
});
