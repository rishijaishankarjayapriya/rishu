"use strict";
/* Rishu 3D character — original stylized companion built from Three.js geometry.
   No external model/assets. Graceful SVG fallback when WebGL/CDN unavailable. */
(function () {
  const stage = document.getElementById("stage3d");
  if (!stage) return;
  const fallback = stage.querySelector(".stage-fallback");
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const OUTFITS = {
    navy:     { blazer: 0x16294d, lapel: 0x0e1c38, shirt: 0xf7f3e8, trim: 0xe8c987, glow: 0x2dd4bf },
    teal:     { blazer: 0x0b4f4a, lapel: 0x07332f, shirt: 0xf7f3e8, trim: 0xe8c987, glow: 0x2dd4bf },
    maroon:   { blazer: 0x5b1f2e, lapel: 0x3d1220, shirt: 0xfbf4e6, trim: 0xf0d49a, glow: 0xfb7185 },
    charcoal: { blazer: 0x23262e, lapel: 0x14161c, shirt: 0xffffff, trim: 0xe8c987, glow: 0xe8c987 },
    royal:    { blazer: 0x2a1a5e, lapel: 0x1a0f42, shirt: 0xf7f3e8, trim: 0xffd97a, glow: 0xa78bfa } /* Pro */
  };
  const PLAN_OUTFIT = { free: "navy", plus: "teal", pro: "royal" };

  let state = "idle", stateUntil = 0, outfit = "navy";
  let pointerX = 0, pointerY = 0, targetPX = 0, targetPY = 0;
  const api = {
    ready: false,
    setState(next, ms) { state = next; stateUntil = ms ? performance.now() + ms : 0; stage.dataset.state = next; },
    celebrate() { api.setState("celebrate", 1600); },
    wave() { api.setState("wave", 1800); },
    setOutfit(name) { if (OUTFITS[name]) { outfit = name; if (api._applyOutfit) api._applyOutfit(OUTFITS[name]); } },
    setPlan(plan) { api.setOutfit(PLAN_OUTFIT[plan] || "navy"); },
    get state() { return state; }
  };
  window.Rishu3D = api;
  stage.dataset.state = "idle";

  window.addEventListener("pointermove", (e) => {
    targetPX = (e.clientX / window.innerWidth - 0.5) * 2;
    targetPY = (e.clientY / window.innerHeight - 0.5) * 2;
  }, { passive: true });
  stage.addEventListener("pointermove", (e) => {
    const r = stage.getBoundingClientRect();
    targetPX = ((e.clientX - r.left) / r.width - 0.5) * 2;
    targetPY = ((e.clientY - r.top) / r.height - 0.5) * 2;
  }, { passive: true });
  stage.addEventListener("click", () => api.wave());

  function fail() { stage.classList.add("no-3d"); if (fallback) fallback.hidden = false; }
  if (!window.THREE) { fail(); return; }
  const THREE = window.THREE;

  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "high-performance" });
  } catch (e) { fail(); return; }
  if (!renderer.getContext()) { fail(); return; }

  const isMobile = Math.min(window.innerWidth, window.innerHeight) < 720;
  let quality = isMobile ? 1 : 2; /* 2 high, 1 medium, 0 low — adapted by FPS */
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, quality === 2 ? 2 : 1.5));
  renderer.shadowMap.enabled = quality > 0;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.domElement.className = "stage-canvas";
  renderer.domElement.setAttribute("aria-hidden", "true");
  stage.appendChild(renderer.domElement);
  if (fallback) fallback.hidden = true;
  stage.classList.add("has-3d");

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(34, 1, 0.1, 60);
  camera.position.set(0, 1.35, 7.6);

  /* Lights — warm key, teal rim, gold fill, soft ambient */
  scene.add(new THREE.AmbientLight(0xbfd4ff, 0.55));
  const key = new THREE.DirectionalLight(0xfff1d6, 2.4);
  key.position.set(3.2, 5, 4); key.castShadow = quality > 0;
  key.shadow.mapSize.set(1024, 1024); key.shadow.radius = 6;
  scene.add(key);
  const rim = new THREE.PointLight(0x2dd4bf, 14, 18); rim.position.set(-3.4, 2.6, -2.4); scene.add(rim);
  const fill = new THREE.PointLight(0xe8c987, 7, 16); fill.position.set(3, 0.6, 3); scene.add(fill);
  const orbLight = new THREE.PointLight(0x2dd4bf, 6, 7); scene.add(orbLight);

  const mat = (color, opts) => new THREE.MeshStandardMaterial(Object.assign(
    { color, roughness: 0.55, metalness: 0.05 }, opts || {}));
  const skin = mat(0x7fe3c0, { roughness: 0.95 });            /* mint plush */
  const skinDark = mat(0x3cb894, { roughness: 0.95 });
  const creamMat = mat(0xfff6e6, { roughness: 0.9 });          /* face plate */
  const hairMat = mat(0x2a9d7c, { roughness: 0.9 });
  const blazerMat = mat(OUTFITS.navy.blazer, { roughness: 0.48, metalness: 0.08 });
  const lapelMat = mat(OUTFITS.navy.lapel, { roughness: 0.42 });
  const shirtMat = mat(OUTFITS.navy.shirt, { roughness: 0.7 });
  const trimMat = mat(OUTFITS.navy.trim, { roughness: 0.25, metalness: 0.85, emissive: 0x332200, emissiveIntensity: 0.35 });
  const whiteMat = mat(0xffffff, { roughness: 0.25 });
  const darkMat = mat(0x120d0a, { roughness: 0.3 });
  const lipMat = mat(0x8a4636, { roughness: 0.5 });
  const mouthMat = mat(0x4a1f1a, { roughness: 0.6 });

  function mesh(geo, material, x, y, z, parent) {
    const m = new THREE.Mesh(geo, material);
    m.position.set(x || 0, y || 0, z || 0);
    m.castShadow = quality > 0; m.receiveShadow = false;
    (parent || scene).add(m);
    return m;
  }
  const sphere = (r, w, h) => new THREE.SphereGeometry(r, w || 40, h || 32);

  const root = new THREE.Group(); scene.add(root);       /* whole character (jump/bob) */
  const body = new THREE.Group(); root.add(body);          /* breathing/lean */

  /* ---- Torso: tapered blazer, shirt V, lapels, pocket square, buttons ---- */
  const torso = mesh(new THREE.CylinderGeometry(0.55, 0.78, 1.35, 40), blazerMat, 0, -0.95, 0, body);
  torso.scale.set(1.18, 1, 0.78);
  const chest = mesh(sphere(0.62), blazerMat, 0, -0.35, 0, body);
  chest.scale.set(1.22, 0.72, 0.8);
  const shirt = mesh(new THREE.CylinderGeometry(0.26, 0.46, 1.05, 24), shirtMat, 0, -0.78, 0.34, body);
  shirt.scale.set(1, 1, 0.55);
  [-1, 1].forEach((s) => {
    const lapel = mesh(new THREE.BoxGeometry(0.26, 0.9, 0.09), lapelMat, s * 0.32, -0.68, 0.5, body);
    lapel.rotation.set(-0.1, s * 0.38, s * 0.34);
    const shoulder = mesh(sphere(0.27), blazerMat, s * 0.68, -0.28, 0, body);
    shoulder.scale.set(1, 0.85, 0.9);
  });
  const pocket = mesh(new THREE.BoxGeometry(0.17, 0.13, 0.04), trimMat, -0.45, -0.82, 0.52, body);
  pocket.rotation.z = 0.18;
  [-0.75, -1.12].forEach((y) => mesh(sphere(0.05, 16, 12), trimMat, 0.22, y, 0.58, body));
  const zipper = mesh(new THREE.BoxGeometry(0.045, 1.0, 0.03), trimMat, 0, -0.85, 0.62, body);
  const star = mesh(new THREE.OctahedronGeometry(0.11), trimMat, -0.3, -0.62, 0.6, body);
  star.scale.set(1, 1.35, 0.35);
  const belly = mesh(sphere(0.55), skin, 0, -1.62, 0.08, body);
  belly.scale.set(1.05, 0.75, 0.8);
  const collar = mesh(new THREE.TorusGeometry(0.3, 0.08, 14, 32), shirtMat, 0, -0.12, 0.06, body);
  collar.rotation.x = Math.PI / 2.25;

  /* ---- Arms: shoulder pivots -> upper arm, elbow -> forearm + hand ---- */
  function buildArm(side) {
    const shoulder = new THREE.Group();
    shoulder.position.set(side * 0.72, -0.3, 0); body.add(shoulder);
    const upper = mesh(new THREE.CapsuleGeometry(0.19, 0.34, 8, 20), blazerMat, 0, -0.3, 0, shoulder);
    upper.scale.z = 0.9;
    const elbow = new THREE.Group(); elbow.position.set(0, -0.58, 0); shoulder.add(elbow);
    mesh(new THREE.CapsuleGeometry(0.16, 0.3, 8, 20), skin, 0, -0.26, 0, elbow);
    const cuff = mesh(new THREE.CylinderGeometry(0.18, 0.18, 0.12, 20), shirtMat, 0, -0.08, 0, elbow);
    const hand = mesh(sphere(0.21), skin, 0, -0.55, 0.02, elbow);
    hand.scale.set(0.85, 1.15, 0.9);
    shoulder.rotation.z = side * 0.16;
    elbow.rotation.x = -0.18;
    return { shoulder, elbow, side };
  }
  const armL = buildArm(-1), armR = buildArm(1);

  [-1, 1].forEach((sd) => {
    const foot = mesh(sphere(0.24), skinDark, sd * 0.38, -1.78, 0.28, body);
    foot.scale.set(1, 0.55, 1.35);
  });

  /* ---- Neck + head ---- */
  mesh(new THREE.CylinderGeometry(0.2, 0.26, 0.4, 24), skinDark, 0, 0.05, 0.02, body);
  const headPivot = new THREE.Group(); headPivot.position.set(0, 0.18, 0); body.add(headPivot);
  const head = new THREE.Group(); head.position.y = 0.85; headPivot.add(head);
  const skull = mesh(sphere(0.95, 48, 40), skin, 0, 0, 0, head);
  skull.scale.set(1.02, 0.94, 0.92);
  const crescent = mesh(new THREE.TorusGeometry(0.13, 0.045, 10, 32, Math.PI * 1.45), trimMat, 0.12, 0.62, 0.72, head);
  crescent.rotation.z = 2.2;
  [-1, 1].forEach((s) => {
    const ear = mesh(sphere(0.3), skinDark, s * 0.98, -0.05, -0.05, head);
    ear.scale.set(0.35, 0.75, 0.65); ear.rotation.z = s * 0.5;
    const cheek = mesh(sphere(0.2), mat(0xf49bb4, { roughness: 0.95 }), s * 0.55, -0.32, 0.62, head);
    cheek.scale.set(1.15, 0.8, 0.45);
  });
  const nose = mesh(sphere(0.07), skinDark, 0, -0.22, 0.82, head);
  nose.scale.set(1.1, 0.75, 0.7);

  /* Eyes with pupils + eyelids (blink), brows (expression) */
  const eyes = [];
  [-1, 1].forEach((s) => {
    const g = new THREE.Group(); g.position.set(s * 0.34, 0.05, 0.72); head.add(g);
    const white = mesh(sphere(0.21, 28, 22), mat(0x12211c, { roughness: 0.15, metalness: 0.2 }), 0, 0, 0, g); white.scale.set(0.85, 1.2, 0.5);
    const iris = mesh(sphere(0.1, 20, 14), mat(0x0d5c46, { roughness: 0.15, emissive: 0x0d5c46, emissiveIntensity: 0.35 }), 0, -0.04, 0.07, g);
    iris.scale.z = 0.5;
    mesh(sphere(0.055, 12, 10), mat(0xffffff, { emissive: 0xffffff, emissiveIntensity: 1 }), -0.06, 0.1, 0.1, g);
    mesh(sphere(0.028, 10, 8), mat(0xbff3dd, { emissive: 0xbff3dd, emissiveIntensity: 0.9 }), 0.07, -0.12, 0.1, g);
    const lid = mesh(sphere(0.22, 24, 18), skin, 0, 0.26, 0.01, g);
    lid.scale.set(0.95, 0.25, 0.55);
    const brow = mesh(new THREE.BoxGeometry(0.26, 0.04, 0.05), hairMat, s * 0.34, 0.42, 0.78, head);
    brow.rotation.z = -s * 0.1;
    eyes.push({ g, lid, brow, side: s });
  });

  /* Mouth: lips + open cavity scaled for talking; smile arc via rotation/scale */
  const mouth = new THREE.Group(); mouth.position.set(0, -0.42, 0.8); head.add(mouth);
  const cavity = mesh(sphere(0.13, 24, 18), mouthMat, 0, 0, -0.02, mouth);
  cavity.scale.set(1.25, 0.12, 0.5);
  const lipTop = mesh(new THREE.TorusGeometry(0.14, 0.035, 10, 24, Math.PI), lipMat, 0, 0.015, 0.03, mouth);
  lipTop.rotation.z = 0; lipTop.scale.set(1.2, 0.55, 1);
  const lipBottom = mesh(new THREE.TorusGeometry(0.13, 0.04, 10, 24, Math.PI), lipMat, 0, -0.02, 0.03, mouth);
  lipBottom.rotation.z = Math.PI; lipBottom.scale.set(1.2, 0.6, 1);
  const teeth = mesh(new THREE.BoxGeometry(0.2, 0.05, 0.03), whiteMat, 0, 0.035, 0.045, mouth);
  teeth.visible = false;

  /* Antennae with glowing gold orbs — Rishu's signature */
  const antennae = [];
  [-1, 1].forEach((sd) => {
    const pivot = new THREE.Group(); pivot.position.set(sd * 0.42, 0.78, 0); head.add(pivot);
    const stem = mesh(new THREE.CapsuleGeometry(0.055, 0.55, 8, 16), skinDark, sd * 0.16, 0.32, 0, pivot);
    stem.rotation.z = -sd * 0.42;
    const orbA = mesh(sphere(0.17, 28, 22),
      mat(0xe8c987, { emissive: 0xe8c987, emissiveIntensity: 1.1, roughness: 0.25, metalness: 0.5 }),
      sd * 0.34, 0.66, 0, pivot);
    mesh(sphere(0.05, 12, 10), mat(0xfff3d6, { emissive: 0xffffff, emissiveIntensity: 0.9 }),
      sd * 0.34 - 0.05, 0.74, 0.13, pivot);
    pivot.rotation.z = sd * 0.1;
    antennae.push({ pivot, orb: orbA, side: sd });
  });

  /* Accessories: glasses / sunglasses / cap / headphones (toggleable) */
  const accessories = {};
  (function buildAccessories() {
    const glasses = new THREE.Group();
    [-1, 1].forEach((sd) => {
      const rimG = mesh(new THREE.TorusGeometry(0.26, 0.028, 10, 40), trimMat, sd * 0.34, 0.05, 0.86, glasses);
      const lens = mesh(new THREE.CircleGeometry(0.24, 36),
        mat(0x9fd8ff, { transparent: true, opacity: 0.22, roughness: 0.1, metalness: 0.4 }), sd * 0.34, 0.05, 0.85, glasses);
      const temple = mesh(new THREE.BoxGeometry(0.04, 0.04, 0.62), trimMat, sd * 0.62, 0.12, 0.5, glasses);
    });
    mesh(new THREE.BoxGeometry(0.24, 0.04, 0.04), trimMat, 0, 0.1, 0.86, glasses);
    head.add(glasses); accessories.glasses = glasses;

    const shades = new THREE.Group();
    [-1, 1].forEach((sd) => {
      const lens = mesh(sphere(0.27, 28, 20), mat(0x0a0d14, { roughness: 0.12, metalness: 0.65 }), sd * 0.34, 0.05, 0.82, shades);
      lens.scale.set(1.15, 0.95, 0.42);
      mesh(new THREE.BoxGeometry(0.04, 0.05, 0.62), darkMat, sd * 0.66, 0.14, 0.48, shades);
    });
    mesh(new THREE.BoxGeometry(0.26, 0.05, 0.05), darkMat, 0, 0.12, 0.84, shades);
    head.add(shades); accessories.sunglasses = shades;

    const cap = new THREE.Group();
    const dome = mesh(sphere(0.98, 40, 24), blazerMat, 0, 0.42, -0.06, cap);
    dome.scale.set(0.98, 0.72, 1);
    const brim = mesh(new THREE.CylinderGeometry(0.6, 0.68, 0.06, 32), lapelMat, 0, 0.52, 0.78, cap);
    brim.scale.set(1.05, 1, 0.85);
    mesh(sphere(0.1, 16, 12), trimMat, 0, 1.08, -0.06, cap);
    head.add(cap); accessories.cap = cap;

    const phones = new THREE.Group();
    const band = mesh(new THREE.TorusGeometry(0.98, 0.06, 12, 48, Math.PI), lapelMat, 0, 0.12, 0, phones);
    [-1, 1].forEach((sd) => {
      const cup = mesh(new THREE.CylinderGeometry(0.24, 0.24, 0.16, 28), blazerMat, sd * 0.98, 0.0, 0, phones);
      cup.rotation.z = Math.PI / 2;
      const ring = mesh(new THREE.TorusGeometry(0.17, 0.025, 10, 36),
        mat(0x2dd4bf, { emissive: 0x2dd4bf, emissiveIntensity: 1.2 }), sd * 1.07, 0.0, 0, phones);
      ring.rotation.y = Math.PI / 2;
    });
    head.add(phones); accessories.headphones = phones;
    Object.values(accessories).forEach((a) => { a.visible = false; });
  })();
  api.setAccessory = (name, on) => {
    if (name === "glasses" && on) accessories.sunglasses.visible = false;
    if (name === "sunglasses" && on) accessories.glasses.visible = false;
    if (accessories[name]) accessories[name].visible = !!on;
    return accessories[name] ? accessories[name].visible : false;
  };
  api.accessories = () => Object.keys(accessories).filter((k) => accessories[k].visible);

  /* ---- Floating orb companion + ring + pedestal shadow ---- */
  const orb = new THREE.Group(); scene.add(orb);
  const orbCore = mesh(sphere(0.17, 28, 22),
    mat(0x2dd4bf, { emissive: 0x2dd4bf, emissiveIntensity: 1.6, roughness: 0.2 }), 0, 0, 0, orb);
  const orbRing = mesh(new THREE.TorusGeometry(0.3, 0.022, 10, 48), trimMat, 0, 0, 0, orb);
  const orbRing2 = mesh(new THREE.TorusGeometry(0.38, 0.014, 10, 48),
    mat(0x2dd4bf, { emissive: 0x2dd4bf, emissiveIntensity: 0.8 }), 0, 0, 0, orb);
  const halo = mesh(new THREE.TorusGeometry(1.55, 0.02, 10, 90),
    mat(0xe8c987, { emissive: 0xe8c987, emissiveIntensity: 0.55, metalness: 0.7, roughness: 0.3 }), 0, 0.4, -0.7, scene);
  const ground = new THREE.Mesh(new THREE.CircleGeometry(1.7, 48),
    new THREE.ShadowMaterial({ opacity: 0.32 }));
  ground.rotation.x = -Math.PI / 2; ground.position.y = -1.95; ground.receiveShadow = true; scene.add(ground);
  const disc = mesh(new THREE.CylinderGeometry(1.35, 1.5, 0.09, 48),
    mat(0x10233f, { roughness: 0.3, metalness: 0.55, emissive: 0x0b2b33, emissiveIntensity: 0.5 }), 0, -2.0, 0, scene);
  const discRing = mesh(new THREE.TorusGeometry(1.42, 0.025, 10, 72),
    mat(0x2dd4bf, { emissive: 0x2dd4bf, emissiveIntensity: 1.1 }), 0, -1.95, 0, scene);
  discRing.rotation.x = Math.PI / 2;

  /* Particles */
  const pCount = quality === 2 ? 260 : quality === 1 ? 150 : 70;
  const pGeo = new THREE.BufferGeometry();
  const pos = new Float32Array(pCount * 3), seedArr = new Float32Array(pCount);
  for (let i = 0; i < pCount; i++) {
    const r = 1.9 + Math.random() * 2.4, a = Math.random() * Math.PI * 2;
    pos[i * 3] = Math.cos(a) * r; pos[i * 3 + 1] = -1.8 + Math.random() * 4.4; pos[i * 3 + 2] = Math.sin(a) * r - 0.6;
    seedArr[i] = Math.random() * Math.PI * 2;
  }
  pGeo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  const particles = new THREE.Points(pGeo, new THREE.PointsMaterial({
    color: 0xe8c987, size: 0.045, transparent: true, opacity: 0.75,
    blending: THREE.AdditiveBlending, depthWrite: false }));
  scene.add(particles);

  api._applyOutfit = (o) => {
    blazerMat.color.setHex(o.blazer); lapelMat.color.setHex(o.lapel);
    shirtMat.color.setHex(o.shirt); trimMat.color.setHex(o.trim);
    rim.color.setHex(o.glow); orbLight.color.setHex(o.glow);
    orbCore.material.color.setHex(o.glow); orbCore.material.emissive.setHex(o.glow);
    discRing.material.color.setHex(o.glow); discRing.material.emissive.setHex(o.glow);
    particles.material.color.setHex(o.trim);
  };
  api.setOutfit(outfit);

  function resize() {
    const w = stage.clientWidth || 300, h = stage.clientHeight || 300;
    renderer.setSize(w, h, false);
    camera.aspect = w / h; camera.updateProjectionMatrix();
  }
  resize();
  if (window.ResizeObserver) new ResizeObserver(resize).observe(stage);
  window.addEventListener("resize", resize);

  /* Animation */
  const clock = new THREE.Clock();
  let blinkAt = 1.6, blinkPhase = 0, frames = 0, fpsTime = 0, running = true;
  const lerp = (a, b, t) => a + (b - a) * t;
  const clamp01 = (v) => Math.max(0, Math.min(1, v));

  function pose(t, dt) {
    if (stateUntil && performance.now() > stateUntil) { state = "idle"; stateUntil = 0; stage.dataset.state = "idle"; }
    pointerX = lerp(pointerX, targetPX, 0.06); pointerY = lerp(pointerY, targetPY, 0.06);
    const breathe = Math.sin(t * 1.7) * 0.02;
    let jump = 0, lean = 0, headTilt = 0, mouthOpen = 0.12, browLift = 0, browAngle = 0.1;
    let armLZ = 0.16, armRZ = -0.16, armLX = 0, armRX = 0, elbL = -0.18, elbR = -0.18, eyeScaleY = 1;

    if (state === "idle") {
      armLX = Math.sin(t * 1.7) * 0.06; armRX = -Math.sin(t * 1.7) * 0.06;
    } else if (state === "thinking") {
      headTilt = 0.16; lean = 0.05; browLift = 0.03;
      armR.shoulder.rotation.x = 0; armRZ = -0.9; elbR = -2.15; /* hand to chin */
      eyes.forEach((e) => { e.g.position.x = e.side * 0.34 + 0.04; });
    } else if (state === "talking") {
      mouthOpen = 0.35 + Math.abs(Math.sin(t * 11) * Math.sin(t * 5.3)) * 0.85;
      headTilt = Math.sin(t * 2.4) * 0.05;
      armLX = Math.sin(t * 3.1) * 0.22 - 0.25; armRX = Math.cos(t * 2.7) * 0.22 - 0.25;
      elbL = -0.7 + Math.sin(t * 3.1) * 0.25; elbR = -0.7 + Math.cos(t * 2.7) * 0.25;
      browLift = 0.02;
    } else if (state === "listening") {
      lean = 0.09; headTilt = -0.07; browLift = 0.045; eyeScaleY = 1.12;
      armRZ = -1.15; elbR = -0.5; /* hand raised near ear */
    } else if (state === "celebrate") {
      const p = Math.abs(Math.sin(t * 7));
      jump = p * 0.34; armLZ = 2.5; armRZ = -2.5;
      armLX = Math.sin(t * 14) * 0.3; armRX = -Math.sin(t * 14) * 0.3;
      mouthOpen = 0.85; browLift = 0.06; headTilt = Math.sin(t * 7) * 0.08;
    } else if (state === "wave") {
      armRZ = -2.75; elbR = -0.25 + Math.sin(t * 10) * 0.55;
      mouthOpen = 0.45; browLift = 0.04; headTilt = 0.06;
    } else if (state === "happy") {
      mouthOpen = 0.55; browLift = 0.05; jump = Math.abs(Math.sin(t * 4)) * 0.07; eyeScaleY = 0.82;
    } else if (state === "sad") {
      headTilt = 0.1; lean = 0.07; mouthOpen = 0.05; browAngle = -0.38; browLift = 0.05; eyeScaleY = 0.8;
      armLZ = 0.05; armRZ = -0.05;
    }
    if (state !== "thinking") eyes.forEach((e) => { e.g.position.x = e.side * 0.34 + pointerX * 0.045; });

    root.position.y = jump + Math.sin(t * 1.7) * 0.035;
    root.rotation.y = lerp(root.rotation.y, pointerX * 0.22, 0.05);
    body.rotation.x = lean + breathe * 0.4;
    body.scale.y = 1 + breathe;
    headPivot.rotation.y = lerp(headPivot.rotation.y, pointerX * 0.5, 0.08);
    headPivot.rotation.x = lerp(headPivot.rotation.x, pointerY * 0.28 + (state === "sad" ? 0.16 : 0), 0.08);
    headPivot.rotation.z = lerp(headPivot.rotation.z, headTilt, 0.1);

    const k = 1 - Math.pow(0.0015, dt); /* smooth, frame-rate independent */
    armL.shoulder.rotation.z = lerp(armL.shoulder.rotation.z, armLZ, k);
    armR.shoulder.rotation.z = lerp(armR.shoulder.rotation.z, armRZ, k);
    armL.shoulder.rotation.x = lerp(armL.shoulder.rotation.x, armLX, k);
    armR.shoulder.rotation.x = lerp(armR.shoulder.rotation.x, armRX, k);
    armL.elbow.rotation.x = lerp(armL.elbow.rotation.x, elbL, k);
    armR.elbow.rotation.x = lerp(armR.elbow.rotation.x, elbR, k);

    /* Blink */
    if (t > blinkAt) { blinkPhase = 1; blinkAt = t + 1.8 + Math.random() * 2.8; }
    if (blinkPhase > 0) blinkPhase = Math.max(0, blinkPhase - dt * 7);
    const blink = Math.sin(clamp01(blinkPhase) * Math.PI);
    eyes.forEach((e) => {
      e.lid.position.y = 0.26 - blink * 0.28;
      e.lid.scale.y = 0.25 + blink * 0.95;
      e.g.scale.y = eyeScaleY;
      e.brow.position.y = 0.42 + browLift;
      e.brow.rotation.z = -e.side * browAngle;
    });

    /* Mouth / lips */
    cavity.scale.y = 0.12 + mouthOpen * 0.75;
    lipBottom.position.y = -0.02 - mouthOpen * 0.075;
    lipTop.position.y = 0.015 + mouthOpen * 0.02;
    mouth.scale.x = state === "sad" ? 0.85 : 1 + (state === "happy" || state === "celebrate" ? 0.18 : 0);
    mouth.rotation.z = state === "sad" ? 0.06 : 0;
    teeth.visible = mouthOpen > 0.55;

    /* Orb, halo, particles, parallax camera */
    const orbA = t * (state === "thinking" ? 2.6 : 1.15);
    orb.position.set(Math.cos(orbA) * 1.75, 1.35 + Math.sin(t * 2.1) * 0.22, Math.sin(orbA) * 0.85 + 0.3);
    orbRing.rotation.set(t * 1.6, t * 2.2, 0);
    orbRing2.rotation.set(-t * 1.1, t * 1.4, t * 0.7);
    const pulse = 1 + Math.sin(t * 3.4) * 0.12 + (state === "listening" ? Math.sin(t * 9) * 0.16 : 0);
    orbCore.scale.setScalar(pulse);
    orbLight.position.copy(orb.position);
    antennae.forEach((a, i) => {
      a.pivot.rotation.z = a.side * 0.1 + Math.sin(t * 2.2 + i * 1.7) * 0.09
        + (state === "celebrate" ? Math.sin(t * 14 + i) * 0.16 : 0)
        + (state === "thinking" ? -a.side * 0.12 : 0);
      const glow = state === "listening" ? 1.9 : state === "thinking" ? 1.5 + Math.sin(t * 6) * 0.5 : 1.1;
      a.orb.material.emissiveIntensity = glow;
      a.orb.scale.setScalar(1 + Math.sin(t * 3 + i * 2) * 0.07);
    });
    halo.rotation.z = t * 0.14; halo.rotation.x = Math.sin(t * 0.5) * 0.16;
    halo.position.y = 0.4 + Math.sin(t * 1.3) * 0.06;
    particles.rotation.y = t * 0.045;
    const pa = pGeo.attributes.position;
    for (let i = 0; i < pCount; i += 3) pa.array[i * 3 + 1] += Math.sin(t * 1.4 + seedArr[i]) * 0.0009;
    pa.needsUpdate = true;
    camera.position.x = lerp(camera.position.x, pointerX * 0.55, 0.04);
    camera.position.y = lerp(camera.position.y, 1.35 - pointerY * 0.35, 0.04);
    camera.lookAt(0, 0.35, 0);
    discRing.rotation.z = t * 0.25;
  }

  function adaptQuality(fps) {
    if (fps >= 50 || quality === 0) return;
    quality--;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, quality === 1 ? 1.35 : 1));
    renderer.shadowMap.enabled = quality > 0;
    particles.visible = quality > 0;
    scene.traverse((o) => { if (o.material) o.material.needsUpdate = true; });
    resize();
  }

  function frame() {
    if (!running) return;
    requestAnimationFrame(frame);
    const dt = Math.min(clock.getDelta(), 0.05), t = clock.elapsedTime;
    pose(t, dt || 0.016);
    renderer.render(scene, camera);
    frames++; fpsTime += dt;
    if (fpsTime >= 2.5) { adaptQuality(frames / fpsTime); frames = 0; fpsTime = 0; }
  }

  document.addEventListener("visibilitychange", () => {
    if (document.hidden) { running = false; }
    else if (!reduced && !running) { running = true; clock.getDelta(); frame(); }
  });

  api.ready = true;
  stage.classList.add("ready");
  if (reduced) { pose(0.8, 0.016); renderer.render(scene, camera); }
  else frame();
  setTimeout(() => { if (!reduced) api.wave(); }, 500);
})();
