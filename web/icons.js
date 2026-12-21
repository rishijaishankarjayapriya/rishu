"use strict";
/* Rishu line icons — original stroke SVG set replacing emoji in the UI.
   Usage: RishuIcon("chat") or RishuIcon("💬") -> inline <svg> string. */
(function () {
  const P = {
    chat: '<path d="M21 11.5a8.5 8.5 0 0 1-8.5 8.5c-1.5 0-3-.4-4.2-1.1L3 20l1.1-5.3A8.5 8.5 0 1 1 21 11.5Z"/>',
    feed: '<rect x="3" y="4" width="18" height="16" rx="3"/><path d="M7 8h7M7 12h10M7 16h6"/>',
    sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    target: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.2" fill="currentColor"/>',
    brain: '<path d="M9 3a3 3 0 0 0-3 3 3.5 3.5 0 0 0-2 6.2A3.5 3.5 0 0 0 7 19a3 3 0 0 0 5-2.3V5.3A3 3 0 0 0 9 3Z"/><path d="M15 3a3 3 0 0 1 3 3 3.5 3.5 0 0 1 2 6.2A3.5 3.5 0 0 1 17 19a3 3 0 0 1-5-2.3"/>',
    clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.5 2"/>',
    mic: '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/>',
    book: '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20V4a1 1 0 0 0-1-1H6.5A2.5 2.5 0 0 0 4 5.5v14Z"/><path d="M4 19.5A2.5 2.5 0 0 0 6.5 22H20v-5"/>',
    sparkles: '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3Z"/><path d="M19 15l.9 2.1L22 18l-2.1.9L19 21l-.9-2.1L16 18l2.1-.9L19 15Z"/>',
    bulb: '<path d="M9 18h6M10 21h4"/><path d="M12 3a6 6 0 0 1 3.5 10.9c-.7.5-1 1.2-1.1 2.1h-4.8c-.1-.9-.4-1.6-1.1-2.1A6 6 0 0 1 12 3Z"/>',
    wand: '<path d="m5 19 9.5-9.5M15 4l.7 1.8L17.5 6.5l-1.8.7L15 9l-.7-1.8L12.5 6.5l1.8-.7L15 4ZM20 10l.5 1.2L21.7 11.7l-1.2.5L20 13.4l-.5-1.2-1.2-.5 1.2-.5L20 10Z"/>',
    plug: '<path d="M9 2v6M15 2v6M6 8h12v3a6 6 0 0 1-12 0V8ZM12 17v5"/>',
    crown: '<path d="m3 18 1.5-9L10 14l2-7 2 7 5.5-5L21 18H3ZM4 21h16"/>',
    gear: '<circle cx="12" cy="12" r="3.2"/><path d="M12 2.8v3M12 18.2v3M2.8 12h3M18.2 12h3M5.5 5.5l2.1 2.1M16.4 16.4l2.1 2.1M18.5 5.5l-2.1 2.1M7.6 16.4l-2.1 2.1"/>',
    compass: '<circle cx="12" cy="12" r="9"/><path d="m15.5 8.5-2 5-5 2 2-5 5-2Z"/>',
    search: '<circle cx="11" cy="11" r="7"/><path d="m20.5 20.5-4.6-4.6"/>',
    moon: '<path d="M20 14.5A8.5 8.5 0 1 1 9.5 4a7 7 0 0 0 10.5 10.5Z"/>',
    mail: '<rect x="3" y="5" width="18" height="14" rx="3"/><path d="m3.5 7 8.5 6 8.5-6"/>',
    calendar: '<rect x="3" y="5" width="18" height="16" rx="3"/><path d="M3 10h18M8 3v4M16 3v4"/>',
    bag: '<path d="M5 8h14l-1.2 12.2a1.8 1.8 0 0 1-1.8 1.8H8a1.8 1.8 0 0 1-1.8-1.8L5 8Z"/><path d="M8.5 11V6.5a3.5 3.5 0 0 1 7 0V11"/>',
    plane: '<path d="M10.5 13.5 3 11l1.5-1.5L11 11l4.2-6.2a2.1 2.1 0 0 1 3 3L12 12l1.5 6.5L12 20l-1.5-6.5Z"/>',
    bed: '<path d="M3 18v-8M3 14h18v4M3 16h18"/><circle cx="7.5" cy="11" r="2"/><path d="M11 14v-2.5A1.5 1.5 0 0 1 12.5 10H19a2 2 0 0 1 2 2v2"/>',
    utensils: '<path d="M7 3v7M4.5 3v4a2.5 2.5 0 0 0 5 0V3M7 13v8M17 3c-1.7 1.2-2.5 3.4-2.5 6 0 2 .8 3 2.5 3v9M17 3v9"/>',
    basket: '<path d="m5 9 3.5-6M19 9l-3.5-6M3 9h18l-1.6 10.2A2 2 0 0 1 17.4 21H6.6a2 2 0 0 1-2-1.8L3 9Z"/><path d="M8.5 13v4M12 13v4M15.5 13v4"/>',
    map: '<path d="M9 4 3 6v14l6-2 6 2 6-2V4l-6 2-6-2ZM9 4v14M15 6v14"/>',
    doc: '<path d="M6 2h8l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2Z"/><path d="M14 2v5h5M8 13h8M8 17h5"/>',
    image: '<rect x="3" y="4" width="18" height="16" rx="3"/><circle cx="9" cy="10" r="2"/><path d="m4 18 5.5-5.5 3 3L17 11l3 3.5"/>',
    video: '<rect x="3" y="6" width="13" height="12" rx="3"/><path d="m16 10.5 5-3v9l-5-3"/>',
    bell: '<path d="M18 9a6 6 0 1 0-12 0c0 6-2.5 7-2.5 7h17S18 15 18 9ZM10 20a2.2 2.2 0 0 0 4 0"/>',
    wallet: '<path d="M3 7a2 2 0 0 1 2-2h13a1 1 0 0 1 1 1v2"/><path d="M3 7v10a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-8a1 1 0 0 0-1-1H5a2 2 0 0 1-2-2Z"/><circle cx="16.5" cy="14" r="1.1" fill="currentColor"/>',
    globe: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14.5 14.5 0 0 1 0 18M12 3a14.5 14.5 0 0 0 0 18"/>',
    music: '<path d="M9 18V6l10-2v11"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="16.5" cy="15" r="2.5"/>',
    camera: '<path d="M4 8h2.5l2-3h7l2 3H20a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1Z"/><circle cx="12" cy="14" r="3.5"/>',
    folder: '<path d="M3 7a2 2 0 0 1 2-2h4l2 2.5h8a2 2 0 0 1 2 2V17a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7Z"/>',
    heart: '<path d="M12 20.5S4 15.5 4 9.6A4.6 4.6 0 0 1 12 6a4.6 4.6 0 0 1 8 3.6c0 5.9-8 10.9-8 10.9Z"/>',
    coin: '<circle cx="12" cy="12" r="9"/><path d="M9.5 8.5h5M9.5 11h5M10 8.5c2.8 0 4 1.1 4 2.5S12.8 13.5 10 13.5l4.5 5"/>',
    home: '<path d="m4 11 8-7 8 7M6 9.5V20a1 1 0 0 0 1 1h10a1 1 0 0 0 1-1V9.5M10 21v-6h4v6"/>',
    phone: '<path d="M5 4h4l1.5 4.5L8 10.5a13 13 0 0 0 5.5 5.5l2-2.5L20 15v4a2 2 0 0 1-2.2 2A17.5 17.5 0 0 1 3 6.2 2 2 0 0 1 5 4Z"/>',
    ticket: '<path d="M3 8a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v2a2.5 2.5 0 0 0 0 5v1a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-1a2.5 2.5 0 0 0 0-5V8Z"/><path d="M13 6v2M13 11v2M13 16v2"/>',
    car: '<path d="M4 16 5.6 9.8A2 2 0 0 1 7.5 8.3h9a2 2 0 0 1 1.9 1.5L20 16M4 16h16M4 16v4M20 16v4"/><circle cx="7.5" cy="13.5" r=".6" fill="currentColor"/><circle cx="16.5" cy="13.5" r=".6" fill="currentColor"/>',
    card: '<rect x="3" y="5" width="18" height="14" rx="3"/><path d="M3 10h18M7 15h4"/>',
    lock: '<rect x="5" y="11" width="14" height="10" rx="2.5"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/><circle cx="12" cy="16" r="1.4" fill="currentColor"/>',
    cloud: '<path d="M7 18h10a4.5 4.5 0 0 0 .9-8.9A6 6 0 0 0 6.2 11 3.8 3.8 0 0 0 7 18Z"/>',
    pin: '<path d="M12 21s-6.5-5.3-6.5-10.5a6.5 6.5 0 0 1 13 0C18.5 15.7 12 21 12 21Z"/><circle cx="12" cy="10.5" r="2.3"/>',
    check: '<circle cx="12" cy="12" r="9"/><path d="m8.5 12.2 2.4 2.4 4.6-5"/>',
    clip: '<path d="m20 12.5-8.2 8.2a5 5 0 0 1-7-7L13 5.5a3.3 3.3 0 0 1 4.7 4.7l-8 8a1.7 1.7 0 0 1-2.4-2.4l7.2-7.2"/>',
    hand: '<path d="M8 12V5.5a1.5 1.5 0 0 1 3 0V11m0-6.5v-1a1.5 1.5 0 0 1 3 0V11m0-6a1.5 1.5 0 0 1 3 0v7m0-4a1.5 1.5 0 0 1 3 0v5a7 7 0 0 1-7 7h-1.6A7 7 0 0 1 6 15.4L4.2 11a1.6 1.6 0 0 1 2.8-1.4L8 11"/>',
    leaf: '<path d="M5 19C5 11 10 5 20 4c-.5 10-5.5 15-13 15M5 19c2-5 5.5-8.5 10-11"/>',
    dumbbell: '<path d="M7 8v8M4 10v4M17 8v8M20 10v4M7 12h10"/>',
    star: '<path d="m12 3.5 2.6 5.3 5.9.9-4.3 4.1 1 5.8-5.2-2.7-5.2 2.7 1-5.8L3.5 9.7l5.9-.9L12 3.5Z"/>',
    menu: '<path d="M4 7h16M4 12h16M4 17h16"/>',
    close: '<path d="m6 6 12 12M18 6 6 18"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    send: '<path d="M12 19V6M6 11l6-6 6 6"/>',
    gift: '<rect x="4" y="10" width="16" height="4"/><path d="M6 14v7h12v-7M12 10v11M12 10a3 3 0 1 1 3-3c0 2-3 3-3 3ZM12 10a3 3 0 1 0-3-3c0 2 3 3 3 3Z"/>',
    grid: '<rect x="4" y="4" width="7" height="7" rx="2"/><rect x="13" y="4" width="7" height="7" rx="2"/><rect x="4" y="13" width="7" height="7" rx="2"/><rect x="13" y="13" width="7" height="7" rx="2"/>'
  };
  const EMOJI = {
    "💬":"chat","📰":"feed","☀️":"sun","☀":"sun","🎯":"target","🧠":"brain","⏰":"clock","🎙️":"mic","🎙":"mic",
    "📚":"book","✨":"sparkles","💡":"bulb","🛠️":"wand","🛠":"wand","🔌":"plug","👑":"crown","⚙️":"gear","⚙":"gear",
    "🧭":"compass","🔎":"search","🌙":"moon","✉️":"mail","✉":"mail","📅":"calendar","🛍️":"bag","🛍":"bag",
    "✈️":"plane","✈":"plane","🏨":"bed","🍽️":"utensils","🍔":"utensils","🧺":"basket","🗺️":"map","📄":"doc",
    "🎨":"image","🎬":"video","🔔":"bell","👛":"wallet","🌐":"globe","🎵":"music","📸":"camera","📁":"folder",
    "💚":"heart","❤️":"heart","💰":"coin","🏠":"home","📞":"phone","🎟️":"ticket","🚗":"car","💳":"card",
    "🔐":"lock","☁️":"cloud","📍":"pin","✅":"check","📎":"clip","👋":"hand","🌱":"leaf","🏋️":"dumbbell","⭐":"star"
  };
  window.RishuIcon = function (name, cls) {
    const key = P[name] ? name : EMOJI[name] || "sparkles";
    return '<svg class="ric' + (cls ? " " + cls : "") + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" ' +
      'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">' +
      P[key] + "</svg>";
  };
  document.querySelectorAll("[data-icon]").forEach((el) => {
    el.innerHTML = window.RishuIcon(el.dataset.icon); });
})();
