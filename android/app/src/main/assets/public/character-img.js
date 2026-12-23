"use strict";
/* Rishu original mascot: round cream-mint alien, big glossy eyes, blush,
   tiny gold star antenna (character.svg, internally animated: bob, blink,
   wave, star twinkle). Same artwork is the logo everywhere so users
   recognise Rishu instantly. Cached by the service worker for offline. */
window.RISHU_IMG = "character.svg";
window.RISHU_LOGO = "character.svg";
document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("[data-rishu-img],[data-rishu-logo]").forEach((el) => {
    if (!el.src.endsWith("character.svg")) el.src = window.RISHU_IMG;
  });
  document.querySelectorAll("[data-rishu-bg]").forEach((el) => {
    el.style.backgroundImage = `url(${window.RISHU_IMG})`;
  });
});
