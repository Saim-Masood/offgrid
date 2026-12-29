// The shop counter in 3D: the bill, the red pencil, the stamp and the spike for finished bills.
//
// Used by:        desk.js calls createCounter() once, then show(), ring(), press() and file() on what it gets back.
// Start reading:  createCounter(). three.js (three.module.js) draws. frame() is one picture of the film.
// The idea:       a small theatre. desk.js is the director and says what happens, this file moves the things.
// It draws only while something moves. The AI needs every bit of this processor.
import * as THREE from "./three.module.js";

const INK = "#1b2a66",
  BILL = "#f8d0d8",
  PENCIL = "#b3122f",
  STAMP = "#59298f";
const PAPER = 6; // width of the bill on the counter
const PIXELS = 1100,
  EDGE = 62;
const calm = matchMedia("(prefers-reduced-motion: reduce)");
const ease = (t) => 1 - (1 - t) ** 3;

/** Builds the theatre once, and gives back the few things that desk.js may ask for. */
export function createCounter(canvas, onRow) {
  const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.5));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 100);
  scene.add(new THREE.HemisphereLight(0xffffff, 0xe8f3ee, 2.6));
  const lamp = new THREE.DirectionalLight(0xffffff, 1.5);
  lamp.position.set(-5, 6, 11);
  lamp.castShadow = true;
  lamp.shadow.mapSize.set(1024, 1024);
  Object.assign(lamp.shadow.camera, { left: -9, right: 9, top: 9, bottom: -9 });
  lamp.shadow.radius = 4;
  scene.add(lamp);

  // The page behind is the counter top. This plane only catches shadows.
  const top = new THREE.Mesh(new THREE.PlaneGeometry(60, 60), new THREE.ShadowMaterial({ opacity: 0.22 }));
  top.receiveShadow = true;
  scene.add(top);

  const solid = (color, metalness = 0, roughness = 0.6) =>
    new THREE.MeshStandardMaterial({ color, metalness, roughness });
  const add = (parent, geometry, material, place) => {
    const mesh = new THREE.Mesh(geometry, material);
    mesh.castShadow = true;
    place?.(mesh);
    parent.add(mesh);
    return mesh;
  };

  const spike = new THREE.Group();
  spike.scale.setScalar(0.72);
  add(spike, new THREE.CylinderGeometry(0.85, 0.95, 0.16, 40), solid(0x1d5e49), (m) => {
    m.rotation.x = Math.PI / 2;
    m.position.z = 0.08;
  });
  add(spike, new THREE.CylinderGeometry(0.012, 0.045, 2.6, 12), solid(0xc9a24b, 0.4, 0.35), (m) => {
    m.rotation.x = Math.PI / 2;
    m.position.z = 1.4;
  });
  const filed = new THREE.Group();
  spike.add(filed);
  scene.add(spike);

  const stamp = new THREE.Group();
  const turned = [
    [0, 0],
    [0.42, 0],
    [0.42, 0.14],
    [0.16, 0.3],
    [0.13, 0.75],
    [0.27, 1.05],
    [0.25, 1.3],
    [0, 1.42],
  ];
  add(
    stamp,
    new THREE.LatheGeometry(
      turned.map(([x, y]) => new THREE.Vector2(x, y)),
      28,
    ),
    solid(0x9a5b2e),
    (m) => {
      m.rotation.x = Math.PI / 2;
      m.position.z = 0.3;
    },
  );
  add(stamp, new THREE.BoxGeometry(1.7, 0.7, 0.3), solid(0x3a2417), (m) => {
    m.position.z = 0.15;
  });
  stamp.visible = false;
  scene.add(stamp);

  let paper = null; // { mesh, brush, texture, rows, height, tall }
  const view = { x: 0, y: 0, near: 1, turn: 0, tilt: 0 };
  const moves = new Set();
  let waiting = false;

  /** One picture, now. */
  function draw() {
    if (!waiting) {
      waiting = true;
      requestAnimationFrame(frame);
    }
  }
  /** One picture of the film. It asks for the next one only while something still moves. */
  function frame(now) {
    waiting = false;
    for (const move of [...moves]) {
      move.start ??= now;
      const t = calm.matches ? 1 : Math.min((now - move.start) / move.ms, 1);
      move.step(t);
      if (t === 1) {
        moves.delete(move);
        move.done();
      }
    }
    const { clientWidth: width, clientHeight: height } = canvas;
    if (!width || !height) return;
    camera.aspect = width / height;
    const tall = paper?.tall ?? 7;
    const wide = PAPER + 2.5; // the spike needs room too
    const away = (Math.max((tall + 0.7) / 2, wide / 2 / camera.aspect) / Math.tan(Math.PI / 12)) * view.near;
    camera.position.set(
      view.x + 0.75 + Math.sin(view.turn) * away,
      view.y - Math.sin(0.2 + view.tilt) * away,
      Math.cos(0.2 + view.tilt) * away,
    );
    camera.up.set(0, 1, 0);
    camera.lookAt(view.x + 0.75, view.y, 0);
    camera.updateProjectionMatrix();
    renderer.render(scene, camera);
    if (moves.size) draw();
  }
  const move = (ms, step) =>
    new Promise((done) => {
      moves.add({ ms, step, done });
      draw();
    });

  /** Curls the paper a little, so that it looks like paper. */
  function bend(mesh, tall, curl) {
    const at = mesh.geometry.attributes.position;
    for (let i = 0; i < at.count; i++) {
      const up = at.getY(i) / tall + 0.5,
        side = at.getX(i) / PAPER;
      at.setZ(
        i,
        0.03 + curl * (1.9 * up ** 3 + 0.5 * (1 - up) ** 4) + 0.05 * Math.sin(up * 5 + side * 2) ** 2,
      );
    }
    at.needsUpdate = true;
    mesh.geometry.computeVertexNormals();
  }

  /** Writes the text of a bill on the paper. */
  function print(text) {
    const rows = text.split("\n");
    const sheet = document.createElement("canvas");
    // The second longest: one very long row is squeezed, instead of making the whole bill small.
    const longest = Math.max(24, rows.map((row) => row.trimEnd().length).sort((a, b) => b - a)[1] ?? 0);
    const size = Math.min(44, (PIXELS - 2 * EDGE) / longest / 0.55);
    const height = Math.max(size * 1.75, 44);
    sheet.width = PIXELS;
    sheet.height = Math.min(4000, Math.round(EDGE * 2.6 + rows.length * height));
    const brush = sheet.getContext("2d");
    brush.fillStyle = BILL;
    brush.fillRect(0, 0, PIXELS, sheet.height);
    brush.globalCompositeOperation = "destination-out"; // torn from a bill book: small holes at the top
    for (let x = 14; x < PIXELS; x += 28) {
      brush.beginPath();
      brush.arc(x, 0, 8, 0, 7);
      brush.fill();
    }
    brush.globalCompositeOperation = "source-over";
    brush.fillStyle = INK;
    brush.font = `600 ${size}px Consolas, "Cascadia Mono", monospace`;
    brush.textBaseline = "middle";
    rows.forEach((row, i) => brush.fillText(row, EDGE, EDGE * 1.3 + (i + 0.5) * height, PIXELS - 2 * EDGE));
    return { ...lay(sheet), brush, rows, height, wide: size * 0.55 };
  }

  /** Puts a bill on the counter. */
  function lay(sheet) {
    const texture = new THREE.CanvasTexture(sheet);
    texture.colorSpace = THREE.SRGBColorSpace;
    texture.anisotropy = renderer.capabilities.getMaxAnisotropy();
    const tall = (PAPER * sheet.height) / PIXELS;
    const mesh = new THREE.Mesh(
      new THREE.PlaneGeometry(PAPER, tall, 12, 32),
      new THREE.MeshStandardMaterial({
        map: texture,
        alphaTest: 0.5,
        side: THREE.DoubleSide,
        roughness: 0.9,
      }),
    );
    mesh.castShadow = true;
    return { mesh, texture, tall, pixels: sheet.height };
  }

  // A photo that was just added, before anybody has read it.
  function photograph(picture) {
    const sheet = document.createElement("canvas"),
      brush = sheet.getContext("2d");
    sheet.width = PIXELS;
    sheet.height = Math.min(1700, Math.round((PIXELS * picture.height) / picture.width));
    brush.drawImage(picture, 0, 0, sheet.width, sheet.height);
    return { ...lay(sheet), brush, rows: [], height: 1, wide: 1 };
  }

  const middle = ([start, end]) => EDGE * 1.3 + ((start + end) / 2) * paper.height;
  const across = ([start, end]) =>
    Math.min(
      Math.max(...paper.rows.slice(start, end).map((row) => row.trimEnd().length), 4) * paper.wide,
      PIXELS - 2 * EDGE,
    );
  const last = ([start, end]) => {
    while (end > start + 1 && !paper.rows[end - 1].trim()) end--;
    return [start, Math.min(end, start + 2)];
  };

  /** Takes the bill away and frees its memory. */
  function remove() {
    if (!paper) return;
    scene.remove(paper.mesh);
    paper.mesh.geometry.dispose();
    paper.texture.dispose();
    paper.mesh.material.dispose();
    paper = null;
  }

  /** A new bill comes in. */
  async function show(text, picture) {
    moves.clear();
    stamp.visible = false;
    remove();
    paper = picture ? photograph(picture) : print(text);
    const mine = paper;
    spike.position.set(PAPER / 2 + 0.85, Math.max(-mine.tall / 2 + 1, -2.5), 0);
    scene.add(mine.mesh);
    Object.assign(view, { x: 0, y: 0, near: 1 });
    await move(750, (t) => {
      const e = ease(t);
      mine.mesh.position.set(0, (1 - e) * -7, (1 - e) * 1.5);
      mine.mesh.rotation.z = -0.02 + (1 - e) * 0.25;
      bend(mine.mesh, mine.tall, 0.12 + (1 - e) * 1.1);
    });
  }

  // A red pencil ring, drawn as a hand would draw it.
  async function ring(rows) {
    if (!paper || !rows) return;
    const mine = paper,
      part = last(rows);
    const from = { y: view.y, near: view.near };
    const half = Math.min(across(part) / 2 + 34, PIXELS / 2 - 24),
      high = ((part[1] - part[0]) * paper.height) / 2 + 8;
    const x = Math.max(EDGE + across(part) / 2, half + 20),
      y = middle(part);
    const to = (0.5 - y / mine.pixels) * mine.tall * 0.15;
    let drawn = 0;
    await move(850, (t) => {
      const e = ease(t);
      view.y = from.y + (to - from.y) * e;
      view.near = from.near + (1 - from.near) * e;
      const { brush } = mine;
      brush.strokeStyle = PENCIL;
      brush.lineWidth = 6;
      brush.lineCap = "round";
      brush.beginPath();
      for (let a = drawn; a <= t * 1.06 + 0.01; a += 0.01) {
        const angle = -2.4 + a * Math.PI * 2,
          wobble = 1 + 0.05 * a;
        brush.lineTo(x + Math.cos(angle) * half * wobble, y + Math.sin(angle) * high * wobble);
      }
      brush.stroke();
      drawn = Math.max(0, t * 1.06 - 0.01);
      mine.texture.needsUpdate = true;
    });
  }

  // Blue dots in the margin: these rows have been read. Not ticks, because a tick would say "correct".
  function dot(rows) {
    if (!paper || !rows) return;
    const y = middle([rows[0], rows[0] + 1]),
      { brush } = paper;
    brush.fillStyle = INK;
    brush.beginPath();
    brush.arc(26, y, 7, 0, 7);
    brush.fill();
    paper.texture.needsUpdate = true;
    draw();
  }

  /** The colour that the stamp leaves. */
  function imprint(rows, approved) {
    const { brush } = paper,
      y = rows ? middle(last(rows)) : paper.pixels - 120;
    brush.save();
    brush.translate(PIXELS - 215, y);
    brush.rotate(-0.09);
    brush.globalCompositeOperation = "multiply"; // like real stamp ink: the numbers below stay readable
    brush.globalAlpha = 0.5;
    brush.strokeStyle = brush.fillStyle = approved ? STAMP : INK;
    brush.lineWidth = 6;
    brush.textAlign = "center";
    brush.textBaseline = "middle";
    brush.font = "700 40px Bahnschrift, sans-serif";
    if (approved) brush.strokeRect(-150, -36, 300, 72);
    brush.fillText(approved ? "In the letter" : "Left out", 0, 3);
    brush.restore();
    paper.texture.needsUpdate = true;
    draw();
  }

  /** The stamp comes down: a person has decided. */
  async function press(rows, approved) {
    if (!paper) return;
    const mine = paper;
    if (!approved) return imprint(rows, false);
    const x = ((PIXELS - 215) / PIXELS - 0.5) * PAPER,
      y = (0.5 - (rows ? middle(last(rows)) : mine.pixels - 120) / mine.pixels) * mine.tall;
    stamp.visible = true;
    stamp.rotation.z = 0.09;
    const up = (t) => stamp.position.set(x + t * 1.5, y + t * 1.5, 0.12 + t * 4);
    await move(260, (t) => up(1 - t * t));
    if (paper === mine) imprint(rows, true);
    await move(90, () => {});
    await move(340, (t) => up(ease(t)));
    stamp.visible = false;
    draw();
  }

  // Finished with this bill: onto the spike.
  async function file() {
    if (!paper) return;
    const { mesh, tall } = paper,
      start = mesh.position.clone(),
      end = spike.position;
    await move(700, (t) => {
      const e = t * t * (3 - 2 * t);
      mesh.position.set(
        start.x + (end.x - start.x) * e,
        start.y + (end.y - start.y) * e,
        Math.sin(e * Math.PI) * 2.2 + e * 0.5,
      );
      mesh.scale.setScalar(1 - 0.78 * e);
      mesh.rotation.z = -0.02 + e * 0.5;
      bend(mesh, tall, 0.12 + e * 0.5);
    });
    remove();
    draw();
  }

  /** How many bills are on the spike already. */
  function pile(count) {
    while (filed.children.length > count) {
      const one = filed.children[filed.children.length - 1];
      one.geometry.dispose();
      one.material.dispose();
      filed.remove(one);
    }
    while (filed.children.length < count) {
      const n = filed.children.length;
      add(
        filed,
        new THREE.PlaneGeometry(1.25, 1.6),
        new THREE.MeshStandardMaterial({ color: BILL, side: THREE.DoubleSide, roughness: 0.9 }),
        (m) => {
          m.position.z = 0.24 + Math.min(n, 24) * 0.06;
          m.rotation.set(0.05 * Math.sin(n * 2), 0.07 * Math.cos(n * 3), n * 0.7);
        },
      );
    }
    draw();
  }

  let hold = null;
  canvas.addEventListener("pointerdown", (e) => {
    hold = { x: e.clientX, y: e.clientY, far: 0 };
    canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener("pointermove", (e) => {
    if (!hold) return;
    const x = e.clientX - hold.x,
      y = e.clientY - hold.y;
    hold.far = Math.max(hold.far, Math.hypot(x, y));
    view.turn = Math.max(-0.5, Math.min(0.5, -x / 600));
    view.tilt = Math.max(-0.25, Math.min(0.5, -y / 600));
    draw();
  });
  const letGo = (e) => {
    if (!hold) return;
    const { turn, tilt } = view,
      clicked = hold.far < 5 && e.type === "pointerup";
    hold = null;
    move(450, (t) => {
      view.turn = turn * (1 - ease(t));
      view.tilt = tilt * (1 - ease(t));
    });
    if (!clicked || !paper) return;
    const box = canvas.getBoundingClientRect(),
      eye = new THREE.Raycaster();
    eye.setFromCamera(
      new THREE.Vector2(
        ((e.clientX - box.left) / box.width) * 2 - 1,
        1 - ((e.clientY - box.top) / box.height) * 2,
      ),
      camera,
    );
    const [hit] = eye.intersectObject(paper.mesh);
    if (hit) onRow(Math.floor(((1 - hit.uv.y) * paper.pixels - EDGE * 1.3) / paper.height));
  };
  canvas.addEventListener("pointerup", letGo);
  canvas.addEventListener("pointercancel", letGo);
  canvas.addEventListener(
    "wheel",
    (e) => {
      e.preventDefault();
      view.near = Math.max(0.45, Math.min(1.3, view.near * (1 + e.deltaY / 1500)));
      draw();
    },
    { passive: false },
  );

  new ResizeObserver(() => {
    renderer.setSize(canvas.clientWidth, canvas.clientHeight, false);
    draw();
  }).observe(canvas);
  return { show, ring, dot, press, file, pile, imprint };
}
