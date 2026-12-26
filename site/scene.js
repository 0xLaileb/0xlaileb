// The logo, both beetles and the lake share a low-resolution pixel grid.
function drawLogo() {
  const ctx = document.querySelector('#logo').getContext('2d');
  const letters = {
    B: [30, 17, 17, 30, 17, 17, 30],
    U: [17, 17, 17, 17, 17, 17, 14],
    G: [15, 16, 16, 23, 17, 17, 15],
    H: [17, 17, 17, 31, 17, 17, 17],
    N: [17, 25, 25, 21, 19, 19, 17],
    T: [31, 4, 4, 4, 4, 4, 4]
  };
  let x = 1;
  for (const letter of 'BUG HUNT') {
    if (letter === ' ') { x += 4; continue; }
    const green = x > 18;
    for (const offset of [2, 1, 0]) {
      letters[letter].forEach((bits, y) => {
        ctx.fillStyle = offset ? (green ? '#387963' : '#8874c7')
          : green ? (y < 3 ? '#d5ff91' : '#aff955') : (y < 3 ? '#ffffff' : '#e5e4ff');
        for (let i = 0; i < 5; i++) {
          if (bits & (16 >> i)) ctx.fillRect(x + i, y + offset, 1, 1);
        }
      });
    }
    x += 6;
  }
}

function drawBug(canvas, gold) {
  const ctx = canvas.getContext('2d');
  const colors = {
    '#': '#170e32', w: '#fffce7', a: '#b3ddfc', b: '#7062af',
    h: gold ? '#fff6a0' : '#e7ffad', o: gold ? '#ffcd40' : '#b0fa54',
    s: gold ? '#e67629' : '#55b361', d: gold ? '#ba412b' : '#21715b'
  };
  // Mirrored wings, antennae and shell.
  const half = [
    '    ##    ',
    '    #o#   ',
    '     #####',
    ' ### #hhoo',
    '#wwa#hoooo',
    '#waa#o##oo',
    ' #ab#o##oo',
    '  ###soooo',
    '  ##dssss#',
    ' #o#ooooo#',
    '  ##oh#oo#',
    '   #soooo#',
    '  ###ssso#',
    '  #o##ddd#',
    '   ## ####',
    '          '
  ];
  ctx.clearRect(0, 0, 20, 16);
  half.forEach((row, y) => {
    [...row].forEach((pixel, x) => {
      if (pixel === ' ') return;
      ctx.fillStyle = colors[pixel];
      ctx.fillRect(x, y, 1, 1);
      ctx.fillRect(19 - x, y, 1, 1);
    });
  });
  canvas.classList.toggle('gold', gold);
}

function drawLake() {
  const lake = document.querySelector('#lake');
  const ctx = lake.getContext('2d');
  const w = lake.width = Math.round(320 * lake.clientWidth / lake.clientHeight);
  const h = lake.height = 320;
  let seed = 1337;
  const rand = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  function rect(x, y, width, height, color) {
    ctx.fillStyle = color;
    ctx.fillRect(Math.floor(x), Math.floor(y), Math.ceil(width), Math.ceil(height));
  }
  function gradient(y, end, colors) {
    const g = ctx.createLinearGradient(0, y, 0, end);
    colors.forEach((color, i) => g.addColorStop(i / (colors.length - 1), color));
    rect(0, y, w, end - y, g);
  }
  const horizon = 231;
  gradient(0, horizon, ['#100e2e', '#211a51', '#493283', '#9350af', '#f4879c', '#ffc083']);
  for (let i = 0; i < w * .85; i++) {
    const x = rand() * w, y = rand() * 175;
    rect(x, y, 1, 1, rand() > .5 ? '#e2d5ff99' : '#a9bdff55');
    if (i % 23 === 0) {
      rect(x - 1, y, 3, 1, '#eadfff');
      rect(x, y - 2, 1, 5, '#fff3f9');
    }
  }
  const hud = document.querySelector('.hud').getBoundingClientRect();
  const scale = h / lake.clientHeight;
  const radius = Math.min(20, Math.round(w * .073));
  const moonX = Math.floor(w * .82);
  const moonY = moonX - radius > hud.right * scale ? 65 : Math.ceil(hud.bottom * scale) + radius + 11;
  const glow = ctx.createRadialGradient(moonX, moonY, 0, moonX, moonY, radius * 2.8);
  glow.addColorStop(0, '#ffdcc994');
  glow.addColorStop(1, '#ff83e000');
  rect(0, 0, w, horizon, glow);
  for (let dy = -radius; dy <= radius; dy++) {
    const dx = Math.round(Math.sqrt(radius ** 2 - dy ** 2));
    rect(moonX - dx, moonY + dy, 2 * dx, 1, dy > radius * .55 ? '#ffd4ad' : '#fff3ca');
  }
  // Wisps of cloud with a sunlit lower edge.
  for (let i = 0; i < w / 20; i++) {
    const x = rand() * w, y = 81 + rand() * 105;
    const length = 11 + rand() * 45;
    for (let n = 0; n < 7; n++) {
      const offset = rand() * length;
      rect(x + offset, y - rand() * 5, 6 + rand() * 21, 2, '#c992f133');
    }
    rect(x, y, length, 1, '#ffbaa959');
  }
  gradient(horizon, h, ['#fb94a8', '#8355b1', '#453281', '#251859', '#110f31']);
  for (let i = 0; i < w * 1.8; i++) {
    const y = rand() * 84;
    rect(rand() * w, horizon + y, rand() * 14, 1, i % 2 ? '#25145642' : '#fdb2d322');
    if (i % 6 === 0) rect(w / 2 + (rand() - .5) * (y + 22), horizon + y, rand() * 9, 1, '#ffd2aa55');
  }
  function pine(x, base, size, color) {
    rect(x - 1, base - size, 2, size, color);
    for (let y = 2; y < size - 2; y++) {
      const spread = Math.floor(y * .22 * (.6 + (y % 6) / 9));
      rect(x - spread, base - size + y, 2 * spread + 1, 1, color);
    }
  }
  // Successive ridges lower into the valley, then frame the shore.
  ['#945298', '#653e89', '#422e74', '#28205a', '#17143e', '#0d0b28'].forEach((color, layer) => {
    let drift = 0;
    for (let x = 0; x < w; x++) {
      const side = Math.abs(2 * x / w - 1);
      drift = drift * .94 + (rand() - .5) * 2;
      const ridge = Math.sin(x / 23 + 4 * layer) * 10 + Math.sin(x / 8 + layer) * 3;
      const y = Math.floor(190 + layer * 15 + ridge + drift - side ** 2 * 57);
      if (layer < 4) {
        if (y >= horizon) continue;
        rect(x, y, 1, horizon - y, color);
        if (layer >= 2 && rand() < .32) pine(x, y + 2, 3 + rand() * 9, color);
      } else {
        const bank = y + (1 - side) * (layer === 5 ? 105 : 63);
        rect(x, bank, 1, h - bank, color);
        if (rand() < .12) pine(x, bank + 5, 8 + Math.floor(rand() * side * 72), color);
      }
    }
  });
  gradient(272, h, ['#0c092200', '#0c0922eb']);
}

drawLogo();
document.querySelectorAll('footer canvas').forEach(canvas => drawBug(canvas, canvas.classList.contains('gold')));
drawLake();
window.addEventListener('resize', drawLake);